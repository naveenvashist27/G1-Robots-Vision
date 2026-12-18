"""MediaPipe ONLY (Tasks API): hand gesture recognition + face detection.
  gesture : GestureRecognizer (Thumb_Up, Victory, Open_Palm, Closed_Fist, Pointing_Up, Thumb_Down, ILoveYou)
  face    : FaceDetector (BlazeFace short-range)
  both    : runs both on every frame

usage: demo.py [seconds] [gesture|face|both] [distance_m]
  e.g. demo.py 30 gesture
       demo.py 15 face 1.5   -> also logs face-box height at 1.5 m to benchmarks/distance.csv"""
import os, sys, time
sys.path.insert(0, "../../common")
from bench import Bench, DistLog
import cv2, mediapipe as mp
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision

LIMIT = float(sys.argv[1]) if len(sys.argv) > 1 else None
MODE = sys.argv[2] if len(sys.argv) > 2 else "gesture"
DIST = sys.argv[3] if len(sys.argv) > 3 else None
dist = DistLog("mediapipe-face", DIST) if DIST and MODE != "gesture" else None
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models")
VID = vision.RunningMode.VIDEO

gest = face = None
if MODE in ("gesture", "both"):
    gest = vision.GestureRecognizer.create_from_options(vision.GestureRecognizerOptions(
        base_options=mpt.BaseOptions(model_asset_path=os.path.join(D, "gesture_recognizer.task")),
        running_mode=VID, num_hands=2))
if MODE in ("face", "both"):
    face = vision.FaceDetector.create_from_options(vision.FaceDetectorOptions(
        base_options=mpt.BaseOptions(model_asset_path=os.path.join(D, "blaze_face_short_range.tflite")),
        running_mode=VID))

cam = cv2.VideoCapture(0)
w, h = int(cam.get(3)), int(cam.get(4))
b = Bench("mediapipe", f"mediapipe-{MODE}", resolution=f"{w}x{h}")
start = time.perf_counter()
import collections
frames = 0; face_hist = collections.Counter(); gest_count = collections.Counter(); hand_hist = collections.Counter()
print(f"mode={MODE}  q to quit")
while True:
    ok, img = cam.read()
    if not ok: break
    ts = int((time.perf_counter() - start) * 1000)
    t = time.perf_counter()
    m = mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
    g = gest.recognize_for_video(m, ts) if gest else None
    f = face.detect_for_video(m, ts) if face else None
    b.frame(time.perf_counter() - t)
    frames += 1
    if f: face_hist[len(f.detections)] += 1
    if g:
        hand_hist[len(g.hand_landmarks)] += 1
        for gs in g.gestures:
            if gs and gs[0].category_name != 'None': gest_count[gs[0].category_name] += 1
    if g:
        for hand, gestures in zip(g.hand_landmarks, g.gestures):
            for p in hand: cv2.circle(img, (int(p.x * w), int(p.y * h)), 3, (0, 255, 0), -1)
            label = f"{gestures[0].category_name} {gestures[0].score:.2f}" if gestures else "?"
            cv2.putText(img, label, (int(hand[0].x * w) - 40, int(hand[0].y * h) + 30), 0, .8, (0, 255, 255), 2)
    if f:
        if dist: dist.add([d.bounding_box.height for d in f.detections])
        for d in f.detections:
            bb = d.bounding_box
            cv2.rectangle(img, (bb.origin_x, bb.origin_y), (bb.origin_x + bb.width, bb.origin_y + bb.height), (0, 255, 0), 2)
            cv2.putText(img, f"face {d.categories[0].score:.2f} h={bb.height}px", (bb.origin_x, max(15, bb.origin_y - 5)), 0, .6, (0, 255, 0), 2)
    cv2.imshow("mediapipe", img)
    if cv2.waitKey(1) & 0xFF == ord("q"): break
    if LIMIT and time.perf_counter() - start > LIMIT: break
b.save()
if dist: dist.save()
cam.release(); cv2.destroyAllWindows()
print(f"\nSUMMARY over {frames} frames")
if face: print("  faces per frame (count: frames):", dict(sorted(face_hist.items())))
if gest: print("  hands per frame (count: frames):", dict(sorted(hand_hist.items())), " gesture frames:", dict(gest_count))
