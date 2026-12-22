"""Depth Anything V2 Small ONLY: live relative-depth map from the webcam.
usage: demo.py [seconds] [input_size] [distance_m]
  e.g. demo.py 30 252   -> about 4 FPS on a laptop CPU
       demo.py 30 196   -> faster, blurrier
       demo.py 20 252 2 -> you stand 2 m from the camera: the centre closeness (x100) is logged to
                           benchmarks/distance.csv as tool "depth-centre_x100" (h_* columns hold it).
                           Repeat at 1, 2, 3 m: does the number fall as you step back? (it is min-max
                           scaled per frame, so it may not: that is what this test checks)
Shows camera (left) and colourised depth (right). Output is RELATIVE depth (bright/warm = closer),
not metres. The centre-region value is printed as a rough "how close is the thing ahead" number.
Needs: repos/depth-anything-v2 cloned, models/depth_anything_v2_vits.pth downloaded."""
import os, sys, time
sys.path.insert(0, "../../common")
sys.path.insert(0, "../../repos/depth-anything-v2")
from bench import Bench, DistLog
import cv2, numpy as np, torch
from depth_anything_v2.dpt import DepthAnythingV2

LIMIT = float(sys.argv[1]) if len(sys.argv) > 1 else None
SIZE = int(sys.argv[2]) if len(sys.argv) > 2 else 252       # must be a multiple of 14
SIZE -= SIZE % 14
DIST = sys.argv[3] if len(sys.argv) > 3 else None
dist = DistLog("depth-centre_x100", DIST) if DIST else None
ckpt = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models", "depth_anything_v2_vits.pth")

model = DepthAnythingV2(encoder="vits", features=64, out_channels=[48, 96, 192, 384])
model.load_state_dict(torch.load(ckpt, map_location="cpu"))
model.eval()

cam = cv2.VideoCapture(0)
b = Bench("depth-anything-v2", "vits", resolution=str(SIZE))
start = time.perf_counter()
print("q to quit")
while True:
    ok, img = cam.read()
    if not ok: break
    t = time.perf_counter()
    with torch.no_grad():
        d = model.infer_image(img, SIZE)          # HxW float, larger = closer
    b.frame(time.perf_counter() - t)
    d = (d - d.min()) / (d.max() - d.min() + 1e-6)
    H, W = d.shape
    centre = float(d[H // 3: 2 * H // 3, W // 3: 2 * W // 3].mean())
    vis = cv2.applyColorMap((d * 255).astype(np.uint8), cv2.COLORMAP_INFERNO)
    if dist: dist.add([round(100 * centre, 1)])
    cv2.rectangle(vis, (W // 3, H // 3), (2 * W // 3, 2 * H // 3), (255, 255, 255), 1)
    cv2.putText(vis, f"centre closeness {centre:.2f}", (10, 25), 0, .7, (255, 255, 255), 2)
    cv2.imshow("depth-anything-v2 (left: camera, right: relative depth)", np.hstack([img, vis]))
    if cv2.waitKey(1) & 0xFF == ord("q"): break
    if LIMIT and time.perf_counter() - start > LIMIT: break
b.save()
if dist: dist.save()
