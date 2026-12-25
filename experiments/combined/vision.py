"""G1 combined vision node: ONE program, fully offline, emits one JSON object per frame.
Detects people/objects (YOLO11n + tracker), faces and hand gestures (MediaPipe), and a coarse
LEFT/CENTER/RIGHT obstacle level. The voice/AI side reads the JSON (stdout, file, or UDP).

usage: vision.py [--seconds N] [--imgsz 320] [--every 1] [--out stdout|FILE.jsonl]
                 [--udp HOST:PORT] [--show] [--no-gesture] [--camera 0|URL]
                 [--model FILE] [--scene-window 1.0]
  Default YOLO file: ../ultralytics/yolo11n.onnx at --imgsz 320 (export it with export_bench.py),
  otherwise yolo11n.pt.
  e.g. vision.py --seconds 20 --show
       vision.py --out vision.jsonl --udp 127.0.0.1:5005      (headless, what the Pi will run)

JSON per frame (schema "g1.vision.v1"):
{ "t": 12.34, "frame": 370, "fps": 14.2, "latency_ms": 61.0,
  "persons": [{"id": 1, "box": [x1,y1,x2,y2], "area_pct": 12.3, "zone": "CENTER", "conf": 0.88, "gestures": ["Thumb_Up"], "holding": ["bottle"]}],
  "objects": [{"label": "bottle", "box": [...], "conf": 0.61, "zone": "LEFT"}],
  "faces":   [{"box": [x,y,w,h], "conf": 0.93}],
  "gestures":[{"hand": "Right", "name": "Thumb_Up", "conf": 0.9}],
  "zones":   {"LEFT": "CLEAR", "CENTER": "NEAR", "RIGHT": "CLEAR"},
  "scene":   {"people": 1, "nearest": {"id": 1, "zone": "CENTER", "range": "near"}, "objects": {"bottle": 1},
              "gestures": ["Thumb_Up"], "text": "1 person in the centre, near. Also: a bottle on the left. Gesture: thumb up."},
  "events":  ["person_appeared", "gesture:Thumb_Up", "scene_changed"] }
"events" only lists changes since the previous frame, so the AI side can react without diffing.
"scene" is smoothed over --scene-window seconds (see scene.py); "scene_changed" fires when its text changes.
Zone levels are box-area based (NEAR >8% of frame, CLOSE >25%), not metres.
Nothing here uses the network. Disconnect Wi-Fi and it behaves identically."""
import argparse, json, os, socket, sys, time
_T0 = time.perf_counter()   # to report how long imports + model loading took
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "common"))
from bench import Bench
from scene import Scene
import cv2, mediapipe as mp
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision
from ultralytics import YOLO

ap = argparse.ArgumentParser()
ap.add_argument("--seconds", type=float); ap.add_argument("--imgsz", type=int, default=320)
ap.add_argument("--every", type=int, default=1, help="run face/gesture every N frames")
ap.add_argument("--out", default="stdout"); ap.add_argument("--udp")
ap.add_argument("--show", action="store_true"); ap.add_argument("--no-gesture", action="store_true")
ap.add_argument("--camera", default="0", help="webcam index, or a stream URL (rtsp://..., http://...) e.g. the one VLC plays"); ap.add_argument("--hands", type=int, default=8, help="max hands tracked (2 per person)")
ap.add_argument("--model", help="YOLO file; default yolo11n.onnx at --imgsz 320, else yolo11n.pt")
ap.add_argument("--scene-window", type=float, default=1.0, help="seconds the scene summary is smoothed over")
a = ap.parse_args()

MP = os.path.join(HERE, "..", "mediapipe", "models")
UL = os.path.join(HERE, "..", "ultralytics")
# Default model: the ONNX export (about 2x faster on CPU, same detections, 22 Dec test), but it was exported
# at a fixed 320 px input, so any other --imgsz falls back to the .pt file. --model overrides both.
ONNX_W, PT_W = os.path.join(UL, "yolo11n.onnx"), os.path.join(UL, "yolo11n.pt")
if a.model: YOLO_W = a.model
elif a.imgsz == 320 and os.path.exists(ONNX_W): YOLO_W = ONNX_W
else: YOLO_W = PT_W if os.path.exists(PT_W) else "yolo11n.pt"
yolo = YOLO(YOLO_W, task="detect")
YOLO_TAG = os.path.basename(YOLO_W).replace("yolo11n", "").lstrip(".") or "pt"   # "onnx" or "pt", for the benchmark row
scene = Scene(a.scene_window)
face = vision.FaceDetector.create_from_options(vision.FaceDetectorOptions(
    base_options=mpt.BaseOptions(model_asset_path=os.path.join(MP, "blaze_face_short_range.tflite")),
    running_mode=vision.RunningMode.VIDEO))
gest = None if a.no_gesture else vision.GestureRecognizer.create_from_options(vision.GestureRecognizerOptions(
    base_options=mpt.BaseOptions(model_asset_path=os.path.join(MP, "gesture_recognizer.task")),
    running_mode=vision.RunningMode.VIDEO, num_hands=a.hands))

sink = sys.stdout if a.out == "stdout" else open(a.out, "a", encoding="utf-8")
udp = None
if a.udp:
    host, port = a.udp.rsplit(":", 1); udp = (socket.socket(socket.AF_INET, socket.SOCK_DGRAM), (host, int(port)))

NEAR, CLOSE = 0.08, 0.25
ZN, LV = ["LEFT", "CENTER", "RIGHT"], ["CLEAR", "NEAR", "CLOSE"]
def zone_of(x1, x2, W): return ZN[min(2, max(0, int((x1 + x2) / 2 / (W / 3))))]

_T_MODELS = time.perf_counter()
if a.camera.isdigit():
    cam = cv2.VideoCapture(int(a.camera))
else:   # network camera: force RTSP over TCP (no smeared frames on Wi-Fi) and always hand over the NEWEST frame,
    # otherwise OpenCV queues frames whenever we run slower than the camera and the lag grows to seconds
    import threading
    os.environ.setdefault("OPENCV_FFMPEG_CAPTURE_OPTIONS", "rtsp_transport;tcp")
    class LatestFrame:
        def __init__(self, url):
            self.c = cv2.VideoCapture(url, cv2.CAP_FFMPEG); self.ok, self.img = self.c.read()
            self.fresh, self.cv = self.ok, threading.Condition()
            if self.ok: threading.Thread(target=self._pull, daemon=True).start()
        def _pull(self):
            while self.ok:
                ok, img = self.c.read()
                with self.cv:
                    if ok: self.img, self.fresh = img, True   # older unread frame is dropped on purpose
                    else: self.ok = False                       # stream ended or dropped
                    self.cv.notify()
        def read(self):
            with self.cv:
                self.cv.wait_for(lambda: self.fresh or not self.ok, timeout=5)
                if not self.fresh: return False, None
                self.fresh = False; return True, self.img
        def release(self): self.ok = False; self.c.release()
    cam = LatestFrame(a.camera)
    if not cam.ok: sys.exit(f"could not open stream {a.camera} (check it plays in VLC; check user/password/path)")
if a.show:   # open the window on top, otherwise Windows can hide it behind the editor/terminal
    cv2.namedWindow("g1 vision", cv2.WINDOW_NORMAL); cv2.setWindowProperty("g1 vision", cv2.WND_PROP_TOPMOST, 1)
b = Bench("combined", f"yolo11n.{YOLO_TAG}+mediapipe+scene[{a.imgsz}]", resolution=str(a.imgsz))
t0 = time.perf_counter(); n = 0
prev_persons, prev_gest = set(), set()
face_res, gest_res = [], []
sys.stderr.write(f"startup: imports+models {_T_MODELS - _T0:.1f} s, camera open {time.perf_counter() - _T_MODELS:.1f} s\nrunning; Ctrl+C or q to stop\n")
try:
    while True:
        ok, img = cam.read()
        if not ok: break
        ts = time.perf_counter(); H, W = img.shape[:2]
        r = yolo.track(img, imgsz=a.imgsz, persist=True, verbose=False)[0]
        if n % a.every == 0:
            m = mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
            stamp = int((ts - t0) * 1000)
            face_res = face.detect_for_video(m, stamp).detections
            if gest: gest_res = gest.recognize_for_video(m, stamp)
        persons, objects, zones = [], [], [0, 0, 0]
        ids = r.boxes.id.int().tolist() if r.boxes.id is not None else [None] * len(r.boxes)
        for (x1, y1, x2, y2), c, k, tid in zip(r.boxes.xyxy.int().tolist(), r.boxes.conf.tolist(), r.boxes.cls.int().tolist(), ids):
            frac = (x2 - x1) * (y2 - y1) / (W * H); z = zone_of(x1, x2, W)
            lvl = 2 if frac > CLOSE else 1 if frac > NEAR else 0
            zones[ZN.index(z)] = max(zones[ZN.index(z)], lvl)
            if k == 0: persons.append(dict(id=tid, box=[x1, y1, x2, y2], area_pct=round(100 * frac, 1), zone=z, conf=round(c, 2)))
            else: objects.append(dict(label=yolo.names[k], box=[x1, y1, x2, y2], conf=round(c, 2), zone=z))
        faces = [dict(box=[d.bounding_box.origin_x, d.bounding_box.origin_y, d.bounding_box.width, d.bounding_box.height],
                      conf=round(d.categories[0].score, 2)) for d in face_res]
        gestures = []
        if gest and gest_res:
            for hd, gs, lm in zip(gest_res.handedness, gest_res.gestures, gest_res.hand_landmarks):
                if gs and gs[0].category_name != "None":
                    hx, hy = int(sum(q.x for q in lm) / len(lm) * W), int(sum(q.y for q in lm) / len(lm) * H)
                    gestures.append(dict(hand=hd[0].category_name, name=gs[0].category_name, conf=round(gs[0].score, 2), at=[hx, hy]))
        def owner(x, y):   # smallest person box containing the point
            c = [p for p in persons if p["box"][0] <= x <= p["box"][2] and p["box"][1] <= y <= p["box"][3]]
            return min(c, key=lambda p: (p["box"][2] - p["box"][0]) * (p["box"][3] - p["box"][1])) if c else None
        def nearest(x, y, reach=0.6):   # hand outside every box (e.g. raised above the head): closest person box
            best, bd = None, None
            for p in persons:
                x1, y1, x2, y2 = p["box"]
                d = ((max(x1 - x, 0, x - x2)) ** 2 + (max(y1 - y, 0, y - y2)) ** 2) ** .5   # distance from point to the box
                if d <= reach * (y2 - y1) and (bd is None or d < bd): best, bd = p, d
            return best
        for p_ in persons: p_["gestures"] = []; p_["holding"] = []
        for g in gestures:
            o = owner(*g["at"]) or nearest(*g["at"]); g["person_id"] = o["id"] if o else None
            if o: o["gestures"].append(g["name"])
        for ob in objects:   # an object whose centre is inside a person box is "with" that person
            o = owner((ob["box"][0] + ob["box"][2]) // 2, (ob["box"][1] + ob["box"][3]) // 2)
            ob["person_id"] = o["id"] if o else None
            if o: o["holding"].append(ob["label"])
        cur_p = {p["id"] for p in persons}; cur_g = {g["name"] for g in gestures}
        events = (["person_appeared"] if cur_p and not prev_persons else []) + (["person_left"] if prev_persons and not cur_p else []) \
                 + [f"gesture:{g}" for g in cur_g - prev_gest]
        prev_persons, prev_gest = cur_p, cur_g
        sc, sc_changed = scene.update(persons, objects, gestures, ts - t0)
        if sc_changed: events.append("scene_changed")
        dt = time.perf_counter() - ts; b.frame(dt); n += 1
        msg = json.dumps(dict(schema="g1.vision.v1", t=round(ts - t0, 2), frame=n, fps=round(n / (time.perf_counter() - t0), 1),
                              latency_ms=round(dt * 1000, 1), persons=persons, objects=objects, faces=faces, gestures=gestures,
                              zones=dict(zip(ZN, [LV[i] for i in zones])), scene=sc, events=events), separators=(",", ":"))
        sink.write(msg + "\n"); sink.flush()
        if udp: udp[0].sendto(msg.encode(), udp[1])
        if a.show:
            vis = r.plot()
            for f in faces:
                x, y, w, h = f["box"]; cv2.rectangle(vis, (x, y), (x + w, y + h), (0, 255, 0), 2)
            for g in gestures:
                cv2.circle(vis, tuple(g["at"]), 6, (0, 255, 255), -1)
                cv2.putText(vis, f"P{g['person_id']} {g['name']}", (g["at"][0] - 40, g["at"][1] - 12), 0, .7, (0, 255, 255), 2)
            for i, p_ in enumerate(persons):
                cv2.putText(vis, f"P{p_['id']}: {','.join(p_['gestures']) or '-'} | {','.join(p_['holding']) or '-'} | {p_['area_pct']}%", (10, 25 + 24 * i), 0, .6, (0, 255, 255), 2)
            for z in (1, 2): cv2.line(vis, (W * z // 3, 0), (W * z // 3, H), (200, 200, 200), 1)
            for z in range(3):
                col = [(0, 200, 0), (0, 200, 255), (0, 0, 255)][zones[z]]
                cv2.putText(vis, f"{ZN[z]}: {LV[zones[z]]}", (W * z // 3 + 8, H - 12), 0, .6, col, 2)
            cv2.putText(vis, f"persons={len(persons)} faces={len(faces)} fps={n / (time.perf_counter() - t0):.1f}", (10, H - 40), 0, .6, (255, 255, 255), 2)
            if events: cv2.putText(vis, "EVENT: " + ", ".join(events), (10, H - 70), 0, .7, (255, 0, 255), 2)
            words, line, y = sc["text"].split(), "", H - 100   # scene sentence, wrapped, above the event line
            rows = []
            for w_ in words:
                if len(line) + len(w_) > 55: rows.append(line); line = ""
                line += w_ + " "
            rows.append(line)
            for i, row in enumerate(reversed(rows)):
                cv2.putText(vis, row, (10, y - 24 * i), 0, .6, (0, 0, 0), 4); cv2.putText(vis, row, (10, y - 24 * i), 0, .6, (255, 255, 255), 2)
            cv2.imshow("g1 vision", vis)
            if cv2.waitKey(1) & 0xFF == ord("q"): break
        if a.seconds and time.perf_counter() - t0 > a.seconds: break
except KeyboardInterrupt:
    pass
b.save()
