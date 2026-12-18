"""Picamera2 on Raspberry Pi: live feed + latency/FPS, optionally feeding YOLO11n (ncnn/pt) or MediaPipe face.
Runs ON THE PI (libcamera). On a laptop it falls back to cv2.VideoCapture so the script can be checked early.
usage: demo.py [seconds] [WxH] [none|face|yolo]
  e.g. demo.py 30 640x480 none    -> camera-only FPS (the ceiling for everything else)
       demo.py 30 640x480 face    -> + MediaPipe face
       demo.py 30 640x480 yolo    -> + YOLO11n @320 (use ncnn export on the Pi, see README)
Setup on Pi OS (Bookworm): sudo apt install -y python3-picamera2 python3-opencv python3-psutil
  python3 -m venv --system-site-packages ~/g1 && . ~/g1/bin/activate && pip install mediapipe ultralytics"""
import sys, time, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "common"))
from bench import Bench
import cv2

LIMIT = float(sys.argv[1]) if len(sys.argv) > 1 else 30
W, H = map(int, (sys.argv[2] if len(sys.argv) > 2 else "640x480").split("x"))
TASK = sys.argv[3] if len(sys.argv) > 3 else "none"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "benchmarks", "results.csv")

try:
    from picamera2 import Picamera2
    cam = Picamera2()
    cam.configure(cam.create_video_configuration(main={"size": (W, H), "format": "RGB888"}))
    cam.start(); grab = cam.capture_array; src = "picamera2"
except ImportError:
    vc = cv2.VideoCapture(0); vc.set(3, W); vc.set(4, H)
    grab = lambda: vc.read()[1]; src = "cv2-fallback"

det = None
if TASK == "face":
    import mediapipe as mp
    from mediapipe.tasks import python as mpt
    from mediapipe.tasks.python import vision
    m = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "mediapipe", "models", "blaze_face_short_range.tflite")
    fd = vision.FaceDetector.create_from_options(vision.FaceDetectorOptions(base_options=mpt.BaseOptions(model_asset_path=m)))
    det = lambda f: len(fd.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(f, cv2.COLOR_BGR2RGB))).detections)
elif TASK == "yolo":
    from ultralytics import YOLO
    y = YOLO(os.environ.get("YOLO_MODEL", "yolo11n.pt"))
    det = lambda f: len(y(f, imgsz=320, verbose=False)[0].boxes)

b = Bench("picamera2", f"{src}+{TASK}", resolution=f"{W}x{H}", out=OUT)
t0 = time.perf_counter(); n = 0
while time.perf_counter() - t0 < LIMIT:
    t = time.perf_counter()
    f = grab()
    if det: n += det(f)
    b.frame(time.perf_counter() - t)       # capture + detection, per frame
    if os.environ.get("DISPLAY") or sys.platform == "win32":
        cv2.imshow("picamera2", f)
        if cv2.waitKey(1) & 0xFF == ord("q"): break
b.save(); print(f"source={src} detections={n}")
