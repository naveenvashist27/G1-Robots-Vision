# Picamera2 experiment (needs Raspberry Pi 4 + camera)
Run: `python3 demo.py 30 640x480 none|face|yolo` on the Pi. Each run appends a row to `benchmarks/results.csv`.
Test matrix to fill in: camera-only / +MediaPipe face / +YOLO11n(320, pt vs ncnn) at 640x480, plus `vision.py` from `experiments/combined`.
Cameras to compare: Pi Camera Module 3 (CSI), a generic USB webcam, same resolution and light. Record temperature (`vcgencmd measure_temp`) and throttling (`vcgencmd get_throttled`) after each run.
YOLO on Pi: `yolo export model=yolo11n.pt format=ncnn imgsz=320`, then `YOLO_MODEL=yolo11n_ncnn_model python3 demo.py 30 640x480 yolo`.
