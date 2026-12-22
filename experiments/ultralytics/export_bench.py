"""Ultralytics ONLY: does the export format change YOLO11n speed on CPU?
usage: export_bench.py [formats] [imgsz] [runs]
  e.g. export_bench.py pt,onnx,ncnn,tflite 320 200

Exports yolo11n.pt to each format (once; an existing export is reused, so delete it to
re-export at another imgsz) and runs the
same still image (repos/ultralytics/ultralytics/assets/bus.jpg) `runs` times, after 10 warm-up runs.
No camera, so only the model is measured: latency = YOLO's own pre+inference+post time (r.speed),
the same measure as the "-v2" rows of demo.py. One row per format goes to benchmarks/results.csv
with model "yolo11n.<fmt>[export]". RAM is the whole process after the run, so a format loaded
later also carries what earlier formats left in memory: run one format per call for a clean RAM
figure. File size and the detections on bus.jpg are printed so accuracy loss (int8) is visible.

Formats: pt (PyTorch, baseline), onnx (onnxruntime), ncnn (the usual Pi/ARM choice),
tflite (int8, needs TensorFlow; large install). The first export of a format may install its
packages into this venv only."""
import os, sys, time, gc
sys.path.insert(0, "../../common")
from bench import Bench
from ultralytics import YOLO

FMTS = (sys.argv[1] if len(sys.argv) > 1 else "pt,onnx,ncnn").split(",")
IMGSZ = int(sys.argv[2]) if len(sys.argv) > 2 else 320
RUNS = int(sys.argv[3]) if len(sys.argv) > 3 else 200
IMG = "../../repos/ultralytics/ultralytics/assets/bus.jpg"

def size_mb(path):
    if os.path.isdir(path):
        return sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(path) for f in fs) / 1e6
    return os.path.getsize(path) / 1e6

CACHED = {"pt": "yolo11n.pt", "onnx": "yolo11n.onnx", "ncnn": "yolo11n_ncnn_model",
          "tflite": "yolo11n_saved_model/yolo11n_int8.tflite"}

def export(fmt):
    if os.path.exists(CACHED.get(fmt, "")):     # reuse: exporting loads torch and inflates RAM
        return CACHED[fmt]
    kw = dict(format=fmt, imgsz=IMGSZ)
    if fmt == "tflite": kw.update(int8=True, data="coco8.yaml")   # int8 needs a few calibration images
    t = time.perf_counter()
    path = YOLO("yolo11n.pt").export(**kw)
    print(f"export {fmt}: {time.perf_counter() - t:.0f} s -> {path}")
    return path

for fmt in FMTS:
    try:
        path = export(fmt)
    except Exception as e:                       # record the failure and move on to the next format
        print(f"EXPORT FAILED {fmt}: {type(e).__name__}: {e}")
        continue
    model = YOLO(path, task="detect")
    for _ in range(10): model.predict(IMG, imgsz=IMGSZ, verbose=False)   # warm-up
    b = Bench("ultralytics", f"yolo11n.{fmt}[export]", resolution=str(IMGSZ))
    for _ in range(RUNS):
        r = model.predict(IMG, imgsz=IMGSZ, verbose=False)[0]
        b.frame(sum(r.speed.values()) / 1000)
    names = sorted(f"{r.names[int(c)]} {float(p):.2f}" for c, p in zip(r.boxes.cls, r.boxes.conf))
    print(f"{fmt}: file {size_mb(path):.1f} MB, {len(names)} detections on bus.jpg: {names}")
    b.save()
    del model; gc.collect()
