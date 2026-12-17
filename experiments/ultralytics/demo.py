"""Ultralytics ONLY: YOLO detection + built-in tracker (model.track), with obstacle zones.
usage: demo.py [model] [seconds] [imgsz] [person|all] [distance_m]
  e.g. demo.py yolo11n.pt 30 640 all     -> every COCO object (bottle, bike, chair...)
       demo.py yolo11n.pt 30 320 person  -> person only, faster

On screen:
  - each box shows its tracker id and pixel height (h=NNNpx)
  - the frame is split into LEFT / CENTER / RIGHT zones. A zone is NEAR when a box centred in it
    covers >8% of the frame, CLOSE when >25%. This is a coarse obstacle signal, NOT metres.
At the end it prints a tracking summary (unique ids, frames per id) and zone statistics.
Tracking test: note how many people were in the frame; ID switches ~ unique ids - people."""
import sys, time
sys.path.insert(0, "../../common")
from bench import Bench, DistLog
from ultralytics import YOLO

name = sys.argv[1] if len(sys.argv) > 1 else "yolo11n.pt"
LIMIT = float(sys.argv[2]) if len(sys.argv) > 2 else None   # stop after N seconds
IMGSZ = int(sys.argv[3]) if len(sys.argv) > 3 else 640      # model input size
MODE = sys.argv[4] if len(sys.argv) > 4 else "person"       # person | all
DIST = sys.argv[5] if len(sys.argv) > 5 else None           # optional: log box height at this distance (m)
dist = DistLog("yolo", DIST) if DIST else None
adist = DistLog("yolo-area_pct", DIST) if DIST else None   # box area as % of frame (h_* columns hold percent)
classes = [0] if MODE == "person" else None                 # None = all 80 classes

NEAR_FRAC, CLOSE_FRAC = 0.08, 0.25                          # box area / frame area
ZONES = ["LEFT", "CENTER", "RIGHT"]
LEVELS = ["CLEAR", "NEAR", "CLOSE"]
COLORS = [(0, 200, 0), (0, 200, 255), (0, 0, 255)]          # BGR: green, amber, red

start = time.perf_counter()
model = YOLO(name)
# "-v2": latency = YOLO's own preprocess+inference+postprocess time (r.speed), NOT the whole loop.
# Older rows without "-v2" timed camera read + drawing too, so do not compare their latency.
b = Bench("ultralytics", f"{name}[{MODE}]-v2", resolution=str(IMGSZ))
ids_seen = {}                              # track id -> number of frames it appeared in
zone_frames = [[0, 0, 0] for _ in ZONES]   # per zone: frames CLEAR / NEAR / CLOSE
nframes = 0
print("q to quit")
for r in model.track(source=0, stream=True, classes=classes, imgsz=IMGSZ, persist=True, show=False, verbose=False):
    b.frame(sum(r.speed.values()) / 1000)   # seconds; FPS still comes from wall-clock in Bench
    import cv2
    img = r.plot()
    H, W = img.shape[:2]
    state = [0, 0, 0]
    hs, areas = [], []
    ids = r.boxes.id.int().tolist() if r.boxes.id is not None else []
    for tid in ids: ids_seen[tid] = ids_seen.get(tid, 0) + 1
    for x1, y1, x2, y2 in r.boxes.xyxy.int().tolist():
        hs.append(y2 - y1)                                  # pixel height, for distance tests
        cv2.putText(img, f"h={y2 - y1}px", (x1 + 4, max(y1, 0) + 24), 0, .6, (0, 255, 255), 2)  # top of box, clear of zone labels
        frac = (x2 - x1) * (y2 - y1) / (W * H)
        areas.append(round(100 * frac, 1))
        level = 2 if frac > CLOSE_FRAC else 1 if frac > NEAR_FRAC else 0
        zone = min(2, max(0, int((x1 + x2) / 2 / (W / 3))))
        state[zone] = max(state[zone], level)
    nframes += 1
    for z in range(3): zone_frames[z][state[z]] += 1
    if dist: dist.add(hs); adist.add(areas)
    for z in (1, 2): cv2.line(img, (W * z // 3, 0), (W * z // 3, H), (200, 200, 200), 1)
    for z in range(3):
        cv2.putText(img, f"{ZONES[z]}: {LEVELS[state[z]]}", (W * z // 3 + 8, H - 12), 0, .6, COLORS[state[z]], 2)
    cv2.imshow("yolo", img)
    if cv2.waitKey(1) & 0xFF == ord("q"): break
    if LIMIT and time.perf_counter() - start > LIMIT: break
b.save()
if dist: dist.save(); adist.save()
print(f"\nTRACKING: {len(ids_seen)} unique id(s) over {nframes} frames. frames per id: {dict(sorted(ids_seen.items()))}")
print("  if N people were in view the whole time, ID switches ~ unique ids - N")
for z in range(3):
    c = zone_frames[z]
    print(f"ZONE {ZONES[z]:6}: CLEAR {100 * c[0] // max(nframes, 1)}%  NEAR {100 * c[1] // max(nframes, 1)}%  CLOSE {100 * c[2] // max(nframes, 1)}%")
