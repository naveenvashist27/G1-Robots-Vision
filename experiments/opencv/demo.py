"""OpenCV ONLY: live feed + OpenCV's own detectors.
  classic : Haar face + HOG person (no neural net)
  ssd     : MobileNet-SSD via cv2.dnn (20 object classes: bottle, chair, person, bike...)
Every box shows its pixel height (h=NNNpx) so it can be used for distance tests.

usage: demo.py [width height [seconds [classic|ssd [distance_m]]]]
  e.g. demo.py 640 480 30 ssd"""
import os, sys, time, cv2
sys.path.insert(0, "../../common")
from bench import Bench, DistLog

W = int(sys.argv[1]) if len(sys.argv) > 2 else 640
H = int(sys.argv[2]) if len(sys.argv) > 2 else 480
LIMIT = float(sys.argv[3]) if len(sys.argv) > 3 else None
MODE = sys.argv[4] if len(sys.argv) > 4 else "classic"
DIST = sys.argv[5] if len(sys.argv) > 5 else None  # optional: log box height at this distance (m)
dist = DistLog(f"opencv-{MODE}", DIST) if DIST else None
heights = []
import collections
frames = 0; seen = collections.Counter(); per_frame = collections.Counter()   # label -> frames seen; detections per frame
CONF = 0.4  # SSD confidence threshold

CLASSES = ["background", "aeroplane", "bicycle", "bird", "boat", "bottle", "bus", "car", "cat", "chair",
           "cow", "diningtable", "dog", "horse", "motorbike", "person", "pottedplant", "sheep", "sofa",
           "train", "tvmonitor"]

def box(img, x1, y1, x2, y2, label, color):
    heights.append(y2 - y1); found.add(label.split()[0])
    cv2.rectangle(img, (x1, y1), (x2, y2), color, 2)
    cv2.putText(img, f"{label} h={y2 - y1}px", (x1, max(15, y1 - 5)), 0, .6, color, 2)

cam = cv2.VideoCapture(0)
cam.set(cv2.CAP_PROP_FRAME_WIDTH, W); cam.set(cv2.CAP_PROP_FRAME_HEIGHT, H)
w, h = int(cam.get(3)), int(cam.get(4))

if MODE == "ssd":
    d = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models")
    net = cv2.dnn.readNetFromCaffe(os.path.join(d, "MobileNetSSD_deploy.prototxt"),
                                   os.path.join(d, "MobileNetSSD_deploy.caffemodel"))
    model_name = "mobilenet-ssd"
else:
    face = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    hog = cv2.HOGDescriptor(); hog.setSVMDetector(cv2.HOGDescriptor_getDefaultPeopleDetector())
    model_name = "haar-face+hog-person"

b = Bench("opencv", model_name, resolution=f"{w}x{h}")
start = time.perf_counter()
print(f"mode={MODE}  q to quit")
while True:
    ok, img = cam.read()
    if not ok: break
    heights.clear(); found = set(); t = time.perf_counter()
    if MODE == "ssd":
        blob = cv2.dnn.blobFromImage(cv2.resize(img, (300, 300)), 0.007843, (300, 300), 127.5)
        net.setInput(blob)
        out = net.forward()
        for i in range(out.shape[2]):
            conf = float(out[0, 0, i, 2])
            if conf < CONF: continue
            c = int(out[0, 0, i, 1])
            x1, y1, x2, y2 = (out[0, 0, i, 3:7] * [w, h, w, h]).astype(int)
            box(img, x1, y1, x2, y2, f"{CLASSES[c]} {conf:.2f}", (0, 200, 255))
    else:
        g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        for x, y, fw, fh in face.detectMultiScale(g, 1.1, 5):
            box(img, x, y, x + fw, y + fh, "face", (0, 255, 0))
        s = w / 320
        for x, y, pw, ph in hog.detectMultiScale(cv2.resize(img, (320, 240)), winStride=(8, 8))[0]:
            box(img, int(x * s), int(y * s), int((x + pw) * s), int((y + ph) * s), "person", (255, 0, 0))
    b.frame(time.perf_counter() - t)
    frames += 1; per_frame[len(heights)] += 1
    for lbl in found: seen[lbl] += 1
    if dist: dist.add(heights)
    cv2.imshow("opencv", img)
    if cv2.waitKey(1) & 0xFF == ord("q"): break
    if LIMIT and time.perf_counter() - start > LIMIT: break
b.save()
if dist: dist.save()
cam.release(); cv2.destroyAllWindows()
print(f"\nSUMMARY over {frames} frames")
print("  detections per frame (count: frames):", dict(sorted(per_frame.items())))
print("  frames each label was seen:", dict(seen.most_common()))
