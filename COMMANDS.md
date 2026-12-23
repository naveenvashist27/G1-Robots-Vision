# G1 Vision: commands cheat sheet

Open PowerShell in the project folder (`g1-robots-vision`). Press **q** in the video window to stop. Results are appended to `benchmarks/results.csv`.
Stand about 1.5 m from the laptop, face the camera, good light.

## 1. Main demo (show this first)

| Run this | When |
|---|---|
| `.\run.ps1 combined --seconds 60 --show` | **Main demo.** People, faces, gestures, objects, zones and the scene sentence in the video window, plus one JSON line per frame. ONNX model by default. |
| `.\run_offline_test.ps1 combined --seconds 30 --show` | **Offline proof.** Says when to turn Wi-Fi off, refuses to run if still online. Use this when the boss asks "does it work without internet?" |
| `.\run.ps1 combined --seconds 60 --show --out ..\..\benchmarks\demo.jsonl --udp 127.0.0.1:5005` | Same demo, also saves the JSON to a file and sends it by UDP (what Karan and Tarun would receive). |
| `.\run.ps1 combined --seconds 30 --show --model ..\ultralytics\yolo11n.pt` | Same demo with the old `.pt` model, for an ONNX vs `.pt` speed comparison. |

## 2. One tool at a time

| Run this | When |
|---|---|
| `.\run.ps1 ultralytics yolo11n.onnx 30 320 all` | Object detection with boxes, labels and tracking IDs, ONNX model (the fast one). |
| `.\run.ps1 ultralytics yolo11n.pt 30 320 all` | Same with the PyTorch model, to compare speed. |
| `.\run.ps1 ultralytics yolo11n.onnx 30 320 person` | People only: person tracking and obstacle zones (LEFT / CENTER / RIGHT). |
| `.\run.ps1 mediapipe 30 both` | Face and hand gestures together. |
| `.\run.ps1 mediapipe 30 face` | Face only (fastest). |
| `.\run.ps1 opencv 640 480 30 ssd` | OpenCV baseline: MobileNet-SSD, 20 object classes. |
| `.\run.ps1 opencv 640 480 30 classic` | OpenCV baseline: Haar face and HOG person. |
| `.\run.ps1 depth-anything-v2 30 252` | Depth map: bright = close, dark = far. Slow (3 to 4 FPS). |
| `.\run.ps1 depth-anything-v2 20 252 1` (then `... 20 252 2`, `... 20 252 3`) | "Can depth give distance?" Stand 1, 2, 3 m away (last number = metres). Logs the centre closeness to `benchmarks/distance.csv`. |

## 3. Speed comparison (needs no camera)

| Run this | When |
|---|---|
| `cd experiments\ultralytics; C:\g1-venvs\ultralytics\Scripts\python.exe export_bench.py pt 320 200; C:\g1-venvs\ultralytics\Scripts\python.exe export_bench.py onnx 320 200; C:\g1-venvs\ultralytics\Scripts\python.exe export_bench.py ncnn 320 200; cd ..\..` | Boss asks "which model format is fastest?" Prints FPS and latency for `.pt`, ONNX and NCNN. |

## 4. Scene understanding

| Run this | When |
|---|---|
| `cd experiments\combined; C:\g1-venvs\combined\Scripts\python.exe scene.py ..\..\benchmarks\scene_test.jsonl; cd ..\..` | Replay a recorded run and see how the scene sentence changed over time. No camera needed. |
| `cd experiments\vlm; C:\g1-venvs\vlm\Scripts\python.exe demo.py; cd ..\..` | Small AI model (SmolVLM) describing a picture. Press **SPACE** to capture, **q** to quit. Takes 2 to 5 s per answer. Shows why the rule-based sentence is used for the demo. |
| `cd experiments\vlm; C:\g1-venvs\vlm\Scripts\python.exe demo.py --offline; cd ..\..` | Same, with Hugging Face network access blocked. For the Wi-Fi-off proof, switch Wi-Fi off first and check that the output says `offline=True`. |

## 5. Setup on a new machine (once)

Full step-by-step page (clones, model download links, ONNX file, known problems): [docs/SETUP_FROM_ZERO.md](docs/SETUP_FROM_ZERO.md). The table below is the short version.

| Run this | When |
|---|---|
| `.\setup.ps1 combined; .\setup.ps1 ultralytics; .\setup.ps1 mediapipe; .\setup.ps1 opencv; .\setup.ps1 depth-anything-v2; .\setup.ps1 vlm` | New laptop. Creates one isolated venv per tool in `C:\g1-venvs\`. |
| Download the model files listed in `README.md` ("MobileNet-SSD, MediaPipe, YOLO model files are git-ignored") | New laptop, after setup. The ONNX file is made with `export_bench.py onnx 320 200` (section 3). |

## 6. Where the results are

| File | What is in it |
|---|---|
| `benchmarks/results.csv` | FPS, latency, CPU, RAM for every run |
| `benchmarks/vlm.csv` | SmolVLM answers and timings |
| `benchmarks/*.jsonl` | Recorded JSON lines (replayable with `scene.py`) |
| `TEST_GUIDE.md` | All test results, one row per run |
| `docs/EDGE_MODELS.md` | Small-model shortlist and ONNX / NCNN speed test |
| `docs/CLOUD_VS_ON_DEVICE.md` | Cloud vs on-device, and scene understanding comparison |

## Notes
- All numbers are **laptop** numbers. Nothing is measured on a Pi or ESP32 yet (no hardware).
- `run_offline_test.ps1` is for tools that open a camera. The vision-language model is run by hand with Wi-Fi off (section 4).
- If a run is slow or stalls, close other apps and run it again: the laptop's speed changes with what else is running.

