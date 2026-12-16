"""MediaPipe ONLY: hand landmark/gesture-ready tracking using its own models.
Uses mediapipe's bundled legacy 'solutions' API if available; see README for Tasks API."""
import sys, time
sys.path.insert(0, "../../common")
from bench import Bench
import cv2, mediapipe as mp

hands = mp.solutions.hands.Hands(max_num_hands=2)
draw = mp.solutions.drawing_utils
cam = cv2.VideoCapture(0)
b = Bench("mediapipe", "hands", resolution=f"{int(cam.get(3))}x{int(cam.get(4))}")
while True:
    ok, img = cam.read()
    if not ok: break
    t = time.perf_counter()
    res = hands.process(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
    b.frame(time.perf_counter() - t)
    for lm in (res.multi_hand_landmarks or []):
        draw.draw_landmarks(img, lm, mp.solutions.hands.HAND_CONNECTIONS)
    cv2.imshow("mediapipe", img)
    if cv2.waitKey(1) & 0xFF == ord("q"): break
b.save()
