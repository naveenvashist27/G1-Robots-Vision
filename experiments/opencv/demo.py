"""OpenCV ONLY: live feed + its built-in classical detectors (Haar face, HOG person).
No deep-learning model from any other repo is used here."""
import sys, time, cv2
sys.path.insert(0, "../../common")
from bench import Bench

# usage: demo.py [width height [seconds]]   e.g. demo.py 320 240 20
W = int(sys.argv[1]) if len(sys.argv) > 2 else 640
H = int(sys.argv[2]) if len(sys.argv) > 2 else 480
LIMIT = float(sys.argv[3]) if len(sys.argv) > 3 else None
cam = cv2.VideoCapture(0)
cam.set(cv2.CAP_PROP_FRAME_WIDTH, W); cam.set(cv2.CAP_PROP_FRAME_HEIGHT, H)
start = time.perf_counter()
face = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
hog = cv2.HOGDescriptor(); hog.setSVMDetector(cv2.HOGDescriptor_getDefaultPeopleDetector())
w, h = int(cam.get(3)), int(cam.get(4))
b = Bench("opencv", "haar-face+hog-person", resolution=f"{w}x{h}")
print("q to quit")
while True:
    ok, img = cam.read()
    if not ok: break
    t = time.perf_counter()
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    for x, y, fw, fh in face.detectMultiScale(g, 1.1, 5):
        cv2.rectangle(img, (x, y), (x+fw, y+fh), (0, 255, 0), 2); cv2.putText(img, "face", (x, y-5), 0, .6, (0, 255, 0), 2)
    for x, y, pw, ph in hog.detectMultiScale(cv2.resize(img, (320, 240)), winStride=(8, 8))[0]:
        s = w / 320
        cv2.rectangle(img, (int(x*s), int(y*s)), (int((x+pw)*s), int((y+ph)*s)), (255, 0, 0), 2)
    b.frame(time.perf_counter() - t)
    cv2.imshow("opencv", img)
    if cv2.waitKey(1) & 0xFF == ord("q"): break
    if LIMIT and time.perf_counter() - start > LIMIT: break
b.save(); cam.release(); cv2.destroyAllWindows()
