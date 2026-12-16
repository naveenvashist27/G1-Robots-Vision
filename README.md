# G1 Vision - isolated repo comparison

Rule: **one repo = one venv = one folder.** Nothing is shared except `common/bench.py` (psutil only, measures FPS/CPU/RAM/latency).

| Repo | Source clone (read-only reference) | Experiment | Venv | Runs on |
|---|---|---|---|---|
| OpenCV | repos/opencv | experiments/opencv | C:\g1-venvs\opencv | laptop, Pi |
| Ultralytics YOLO | repos/ultralytics | experiments/ultralytics | C:\g1-venvs\ultralytics | laptop, Pi |
| MediaPipe | repos/mediapipe | experiments/mediapipe | C:\g1-venvs\mediapipe | laptop, Pi |
| Depth Anything V2 | repos/depth-anything-v2 | experiments/depth-anything-v2 | later (needs torch + weights) | laptop |
| Picamera2 | repos/picamera2 | experiments/picamera2 | - | Raspberry Pi only |
| ESP-WHO | repos/esp-who | experiments/esp-who | - | ESP32-S3 (ESP-IDF) |
| ESP-DL | repos/esp-dl | experiments/esp-dl | - | ESP32-S3 (ESP-IDF) |

## Run
    .\setup.ps1 opencv     # once
    .\run.ps1 opencv       # press q to quit; results appended to benchmarks/results.csv
    .\setup.ps1 ultralytics ; .\run.ps1 ultralytics yolo11n.pt
    .\setup.ps1 mediapipe  ; .\run.ps1 mediapipe

`repos/*` are shallow clones for reading source; the demos use the pip releases in each venv.
Each `installed.txt` records exact versions for the report.
