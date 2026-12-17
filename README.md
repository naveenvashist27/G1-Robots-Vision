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

### Demo options
    .\run.ps1 opencv 640 480 30 classic|ssd [distance_m]      # classic = Haar face + HOG person, ssd = MobileNet-SSD (20 classes)
    .\run.ps1 ultralytics yolo11n.pt 30 640 person|all [distance_m]   # model, seconds, input size, classes
    .\run.ps1 mediapipe 30 gesture|face|both [distance_m]
MobileNet-SSD, MediaPipe `.task`/`.tflite` and YOLO `.pt` model files are git-ignored and must be downloaded (see each demo.py).
Passing `distance_m` also writes the box-height summary to `benchmarks/distance.csv`.

## Results - 17 Dec 2026 (laptop CPU, AMD64, 640x480 webcam)
| Tool | Task | FPS | Detection ms (avg / p95) | CPU % | RAM MB |
|---|---|---|---|---|---|
| OpenCV Haar+HOG | face + person | 22.5 | 34.8 / 43.2 | 505 | 179 |
| OpenCV MobileNet-SSD | 20 classes | 29.0 | 22.4 / 29.9 | 613 | 141 |
| YOLO11n @ 640 | 80 classes + tracking | 13.5 | 54.4 / 63.8 | 708 | 364 |
| YOLO11n @ 480 | same | 17.0 | 41.4 / 55.8 | 712 | 335 |
| YOLO11n @ 320 | same | 22.8 | 26.4 / 30.1 | 733 | 361 |
| MediaPipe face | face | 29.7 | 3.4 / 4.0 | 36 | 157 |
| MediaPipe gesture | 2 hands | 28.4 | 23.2 / 33.4 | 99 | 198 |
| MediaPipe both | face + gesture | 28.7 | 24.5 / 34.6 | 100 | 207 |

Measurement notes
- The webcam delivers about 30 FPS, so values near 29 are camera-limited, not the tool's maximum.
- YOLO latency is only the `-v2` rows (model time from `r.speed`, excludes camera read, tracker and drawing). Older YOLO rows timed the whole loop and are not comparable. About 18 ms per frame goes on non-model work.
- YOLO 640 varied between runs (10-14 FPS); the table shows a typical good run. CPU % over 100 means several cores: OpenCV and YOLO use 5-7, MediaPipe about 1. A Pi 4 has 4 slower cores, so this is expected to hurt OpenCV and YOLO most (not yet measured on a Pi).
- OpenCV classic dropped to about 16 FPS in one dim-light run with the same 35 ms detection time, probably the webcam lowering its own frame rate in low light.

Detection quality (observed by eye, one person, one camera)
| Condition | OpenCV Haar | MediaPipe face |
|---|---|---|
| Good light, full face | detected | detected |
| Good light, half covered | detected, moderate | detected, good |
| Good light, side face | not detected | detected |
| Dim light | bad to moderate | not tested |

- Hand gestures (MediaPipe): all tested gestures named correctly.
- Objects: YOLO11n found person, chair, plant, cell phone (once as "remote"); the bottle only some of the time, especially when held against the body. MobileNet-SSD cannot detect a phone (not one of its 20 classes).
- Distance from box height: NOT validated. Heights did not fall with distance (webcam only sees the upper body, boxes were clipped at the frame edge, and the MediaPipe face height stayed about 105 px from 0.5 m to 3 m). Do not use `distance.csv` yet.
- Correction to the Day 1 note: Haar does detect half-covered faces in good light; the earlier failure was poor lighting.

`repos/*` are shallow clones for reading source; the demos use the pip releases in each venv.
Each `installed.txt` records exact versions for the report.
