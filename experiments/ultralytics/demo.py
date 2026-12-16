"""Ultralytics ONLY: YOLO detection + built-in tracker (model.track). Pass model name as arg."""
import sys, time
sys.path.insert(0, "../../common")
from bench import Bench
from ultralytics import YOLO

name = sys.argv[1] if len(sys.argv) > 1 else "yolo11n.pt"
model = YOLO(name)
b = Bench("ultralytics", name, resolution="640")
t = time.perf_counter()
for r in model.track(source=0, stream=True, classes=[0], persist=True, show=False):  # classes=[0] -> person only
    b.frame(time.perf_counter() - t); t = time.perf_counter()
    import cv2; cv2.imshow("yolo", r.plot())
    if cv2.waitKey(1) & 0xFF == ord("q"): break
b.save()
