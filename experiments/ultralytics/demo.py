"""Ultralytics ONLY: YOLO detection + built-in tracker (model.track).
usage: demo.py [model] [seconds] [imgsz] [person|all] [distance_m]
  e.g. demo.py yolo11n.pt 30 640 all     -> every COCO object (bottle, bike, chair...)
       demo.py yolo11n.pt 30 320 person  -> person only, faster"""
import sys, time
sys.path.insert(0, "../../common")
from bench import Bench, DistLog
from ultralytics import YOLO

name = sys.argv[1] if len(sys.argv) > 1 else "yolo11n.pt"
LIMIT = float(sys.argv[2]) if len(sys.argv) > 2 else None   # stop after N seconds
IMGSZ = int(sys.argv[3]) if len(sys.argv) > 3 else 640      # model input size
MODE = sys.argv[4] if len(sys.argv) > 4 else "person"       # person | all
DIST = sys.argv[5] if len(sys.argv) > 5 else None             # optional: log box height at this distance (m)
dist = DistLog("yolo", DIST) if DIST else None
classes = [0] if MODE == "person" else None                 # None = all 80 classes

start = time.perf_counter()
model = YOLO(name)
# "-v2": latency = YOLO's own preprocess+inference+postprocess time (r.speed), NOT the whole loop.
# Older rows without "-v2" timed camera read + drawing too, so do not compare their latency.
b = Bench("ultralytics", f"{name}[{MODE}]-v2", resolution=str(IMGSZ))
print("q to quit")
for r in model.track(source=0, stream=True, classes=classes, imgsz=IMGSZ, persist=True, show=False, verbose=False):
    b.frame(sum(r.speed.values()) / 1000)   # seconds; FPS still comes from wall-clock in Bench
    import cv2
    img = r.plot()
    hs = []
    for x1, y1, x2, y2 in r.boxes.xyxy.int().tolist():  # pixel height, for distance tests
        hs.append(y2 - y1)
        cv2.putText(img, f"h={y2 - y1}px", (x1 + 4, y2 - 8), 0, .6, (0, 255, 255), 2)
    if dist: dist.add(hs)
    cv2.imshow("yolo", img)
    if cv2.waitKey(1) & 0xFF == ord("q"): break
    if LIMIT and time.perf_counter() - start > LIMIT: break
b.save()
if dist: dist.save()
