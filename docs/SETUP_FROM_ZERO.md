# G1 Vision: setup from zero (Windows laptop)

Goal: a new Windows laptop with a webcam runs the G1 vision demo, including with Wi-Fi off.
Disk space (installed size of the venvs on the build machine, measured 23 Dec): main demo only (`combined` + `ultralytics`) about 2.5 GB; all six venvs about 5.1 GB; plus about 0.5 GB for the SmolVLM model and 0.1 GB for the depth model. The download is smaller than the installed size. Time: not measured on a clean machine; expect most of it to be downloads.

Status: written 23 Dec 2026 from the project's own scripts and from the machine it was built on (Windows 11, Python 3.13.1).
**Not yet followed on a clean machine.** Steps marked (check) are the likeliest to need a fix the first time. The download links were checked on 23 Dec (HTTP 200, file sizes match the files on the build machine).

## 0. What you need

| Item | Notes |
|---|---|
| Windows 10/11, 8 GB RAM or more | The build machine ran every tool on CPU only (no GPU). |
| Webcam | Opened as camera 0. Close Teams, Zoom and the Camera app first, or the demo cannot open it. |
| Python 3.13 (64-bit) | Tick "Add python.exe to PATH" in the installer. Check with `python --version`. |
| Git | Needed to clone the project and two source folders. |
| PowerShell | Every command below is PowerShell, run from the project folder. |

If PowerShell blocks `.ps1` scripts ("running scripts is disabled"), run once: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`. (check)

## 1. Get the project

```powershell
git clone https://github.com/naveenvashist27/G1-Robots-Vision g1-robots-vision
cd g1-robots-vision
```

The `repos/` folder is git-ignored, so it is NOT in the clone. Two tools read from it. Add them (shallow, small):

```powershell
mkdir repos
git clone --depth 1 https://github.com/DepthAnything/Depth-Anything-V2.git repos\depth-anything-v2
git clone --depth 1 https://github.com/ultralytics/ultralytics.git repos\ultralytics
```

- `repos\depth-anything-v2` is imported by the depth demo (model code).
- `repos\ultralytics` only supplies the test picture `bus.jpg` for the model-format speed test (section 4).

## 2. Create the isolated environments

One folder = one venv, in `C:\g1-venvs\<name>`. Nothing is shared between them.

```powershell
.\setup.ps1 combined
.\setup.ps1 ultralytics
.\setup.ps1 mediapipe
.\setup.ps1 opencv
.\setup.ps1 depth-anything-v2     # optional, large (PyTorch)
.\setup.ps1 vlm                   # optional, large (PyTorch + transformers)
```

The minimum for the main demo is `combined` and `ultralytics` (ultralytics is only needed to make the ONNX file, step 4).
Each setup run writes `experiments\<name>\installed.txt` with the exact versions installed.

## 3. Download the model files

These are git-ignored, so each new machine must download them. Run from the project folder.

```powershell
# MediaPipe: face and gesture (used by combined and mediapipe)
$mp = "experiments\mediapipe\models"; mkdir $mp -Force | Out-Null
Invoke-WebRequest "https://storage.googleapis.com/mediapipe-models/face_detector/blaze_face_short_range/float16/1/blaze_face_short_range.tflite" -OutFile "$mp\blaze_face_short_range.tflite"
Invoke-WebRequest "https://storage.googleapis.com/mediapipe-models/gesture_recognizer/gesture_recognizer/float16/1/gesture_recognizer.task" -OutFile "$mp\gesture_recognizer.task"
```
Expected sizes: 229,746 bytes and 8,373,440 bytes.

```powershell
# OpenCV MobileNet-SSD (only for: run.ps1 opencv ... ssd)
$oc = "experiments\opencv\models"; mkdir $oc -Force | Out-Null
Invoke-WebRequest "https://raw.githubusercontent.com/chuanqi305/MobileNet-SSD/master/deploy.prototxt" -OutFile "$oc\MobileNetSSD_deploy.prototxt"
Invoke-WebRequest "https://github.com/chuanqi305/MobileNet-SSD/raw/master/mobilenet_iter_73000.caffemodel" -OutFile "$oc\MobileNetSSD_deploy.caffemodel"
```
Expected sizes: 44,667 and 23,306,119 bytes. The names on disk must be `MobileNetSSD_deploy.*` (the demo looks for those).

```powershell
# Depth Anything V2 Small (only for: run.ps1 depth-anything-v2 ...)
$da = "experiments\depth-anything-v2\models"; mkdir $da -Force | Out-Null
Invoke-WebRequest "https://huggingface.co/depth-anything/Depth-Anything-V2-Small/resolve/main/depth_anything_v2_vits.pth" -OutFile "$da\depth_anything_v2_vits.pth"
```
Expected size: 99,218,434 bytes.

Downloaded automatically, nothing to do:
- `yolo11n.pt` (Ultralytics downloads it on the first YOLO run).
- SmolVLM-256M (Hugging Face downloads it on the first `vlm` run, about 77 s including load, then it is cached).

## 4. Make the fast YOLO file (ONNX)

The combined node uses `yolo11n.onnx` at 320 px by default (about 1.4x faster than `.pt` on the build laptop). Create it once:

```powershell
cd experiments\ultralytics
C:\g1-venvs\ultralytics\Scripts\python.exe export_bench.py onnx 320 200
cd ..\..
```

This also prints an ONNX speed test on `bus.jpg`. If `yolo11n.onnx` is missing, the combined node falls back to `yolo11n.pt` and is slower. If you change the size, delete the old `.onnx` first (an existing export is reused).

## 5. Run it

```powershell
.\run.ps1 combined --seconds 60 --show
```

You should see a window "g1 vision": green person boxes with an ID, a face box, hand gesture text (for example "Thumb_Up"), LEFT/CENTER/RIGHT zone and distance level, and a sentence such as "1 person in the centre, close." One JSON line per frame is also printed. Press **q** in the window to stop. A speed row is appended to `benchmarks\results.csv`.

Reference speed on the build laptop (CPU only, 320 px, ONNX, 1 person): about 11.7 FPS, 70 ms per frame, 450 MB RAM. Expect different numbers on other hardware, and a slow run on a busy laptop. Re-run with other apps closed before trusting a number.

## 6. Run it with Wi-Fi off (the offline proof)

```powershell
.\run_offline_test.ps1 combined --seconds 30 --show
```

The script prints when to switch off Wi-Fi/Ethernet/hotspot/VPN (30 s countdown), checks that the internet is really unreachable (it refuses to run otherwise), runs the demo, and at the end prints "Online at the end: False" (must be False for a valid test). The console log is saved in `benchmarks\`.

Before the first offline run on a machine, run the demo once online so every model file and package is already on disk.

## 7. Other tools (one at a time)

| Command | What it shows |
|---|---|
| `.\run.ps1 ultralytics yolo11n.onnx 30 320 all` | Objects with boxes, labels, track IDs |
| `.\run.ps1 mediapipe 30 both` | Face and hand gestures |
| `.\run.ps1 opencv 640 480 30 ssd` | OpenCV MobileNet-SSD baseline |
| `.\run.ps1 depth-anything-v2 30 252` | Depth map (bright = close). About 3 FPS on the laptop |
| `cd experiments\vlm; C:\g1-venvs\vlm\Scripts\python.exe demo.py` | SmolVLM describes a photo (SPACE = capture, q = quit) |

More commands and when to use each: `COMMANDS.md`. Test results: `TEST_GUIDE.md`.

## 8. Known problems and fixes (all seen on the build machine)

| Problem | Cause and fix |
|---|---|
| Offline run takes about 30 s longer to start | Ultralytics checks for internet on import and each lookup times out (about 12 s each). The cause was confirmed on 19 Dec. Setting `YOLO_OFFLINE=1` is expected to skip the check, but its effect has not been timed. Speed after start-up is the same offline. |
| Camera window does not open or is black | Another app is using the webcam. Close it. The window may also open behind VS Code (fixed so it comes to the front). |
| Speed drops to 3 to 8 FPS, or one frame takes seconds | Laptop busy or on a power-saving plan. Close browsers, plug in, use Best performance, run again. |
| `export_bench.py tflite` fails | Ultralytics TFLite export is Linux and macOS only. Skip it on Windows. |
| `setup.ps1 <name>` says "No requirements.txt" | That folder is Pi or ESP only (picamera2, esp-who, esp-dl). See its README or `docs\ESP32_SETUP.md`. |
| Depth demo: "No module named depth_anything_v2" | `repos\depth-anything-v2` is missing. Do the clone in section 1. |
| SmolVLM first run is slow | It downloads the model once. Later runs load from cache in 2 to 6 s. For Wi-Fi off use `demo.py --offline`. |
| Gesture text flickers on and off | Normal: confidence changes frame to frame. The AI/voice side should debounce it. |

## 9. Not covered here

- Raspberry Pi: `experiments\picamera2\README.md` (script written, not run on a Pi).
- ESP32-S3: `docs\ESP32_SETUP.md` (four examples build, nothing flashed yet).
- All numbers in this repository are laptop numbers until Pi and ESP32 hardware is available.
