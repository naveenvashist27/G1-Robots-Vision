# G1 Vision - isolated repo comparison

Rule: **one repo = one venv = one folder.** Nothing is shared except `common/bench.py` (psutil only, measures FPS/CPU/RAM/latency).

| Repo | Source clone (read-only reference) | Experiment | Venv | Runs on |
|---|---|---|---|---|
| OpenCV | repos/opencv | experiments/opencv | C:\g1-venvs\opencv | laptop, Pi |
| Ultralytics YOLO | repos/ultralytics | experiments/ultralytics | C:\g1-venvs\ultralytics | laptop, Pi |
| MediaPipe | repos/mediapipe | experiments/mediapipe | C:\g1-venvs\mediapipe | laptop, Pi |
| Depth Anything V2 | repos/depth-anything-v2 | experiments/depth-anything-v2 | later (needs torch + weights) | laptop |
| Picamera2 | repos/picamera2 | experiments/picamera2 | - | Raspberry Pi only |
| ESP-WHO | repos/esp-who | experiments/esp-who | - | ESP32-S3 (ESP-IDF v5.5.5), builds, not flashed |
| ESP-DL | repos/esp-dl | experiments/esp-dl | - | ESP32-S3 (ESP-IDF v5.5.5), builds, not flashed |

New machine? Follow [docs/SETUP_FROM_ZERO.md](docs/SETUP_FROM_ZERO.md) first (installs, model downloads, ONNX file, offline run).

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
| Dim light | bad to moderate | detected in 884 of 884 frames (18 Dec; room brightness not recorded) |

- Hand gestures (MediaPipe): all tested gestures named correctly.
- Objects: YOLO11n found person, chair, plant, cell phone (once as "remote"); the bottle only some of the time, especially when held against the body. MobileNet-SSD cannot detect a phone (not one of its 20 classes).
- Distance from box height: NOT validated. Heights did not fall with distance (webcam only sees the upper body, boxes were clipped at the frame edge, and the MediaPipe face height stayed about 105 px from 0.5 m to 3 m). Do not use `distance.csv` yet.
- Correction to the Day 1 note: Haar does detect half-covered faces in good light; the earlier failure was poor lighting.

### Tracking and obstacle zones (YOLO11n, person mode, 640 px)
- One person: 1 track ID for the whole run.
- Two people: 2 IDs in two runs (396 and 109 frames, no switches). One other run gave 5 IDs, so the tracker can lose and reissue IDs. These are single trials, not statistics.
- Obstacle zones: the frame is split into LEFT / CENTER / RIGHT. A zone is NEAR when a box centred in it covers more than 8% of the frame and CLOSE above 25%. This is a coarse signal, not metres, and it only suits large obstacles (a bottle never reaches 8%).
- Distance from box size is not usable yet. A seated person gave 26% area at 2 m and 47% at 1.5 m (close to the expected 1/d^2), but a standing person gave 27% at 2.5 m. Area and height depend on posture and on the box being clipped by the frame. The standing runs at 3.6 and 4.2 m will not be done: the lab has no room for them. Box size stays unvalidated.

### Depth Anything V2 Small (live demo works, see the 18 Dec and 22 Dec notes below)
- Setup: `.\setup.ps1 depth-anything-v2`, then download `depth_anything_v2_vits.pth` (99 MB, from the Depth-Anything-V2-Small page on Hugging Face) into `experiments/depth-anything-v2/models/`. The code is imported from `repos/depth-anything-v2` (git-ignored), so clone that repo first.
- Licence: only the Small model is Apache-2.0. Base, Large and Giant are CC-BY-NC.
- First speed test (CPU, synthetic 640x480 image, no camera): input 518 = 1902 ms, 392 = 815 ms, 252 = 258 ms, 196 = 154 ms (about 0.5 to 6.5 FPS). Too heavy for a Pi 4, not measured there.

### Recommendation so far (laptop data only, nothing measured on Pi or ESP32 yet)
- Face and gestures: MediaPipe (3.4 ms per frame, about one core, handles side and covered faces).
- Objects and person tracking: YOLO11n at 320 to 480 px. OpenCV MobileNet-SSD is a faster fallback with only 20 classes.
- Distance and obstacles: use a dedicated sensor (ultrasonic or time-of-flight) for "how far"; use vision for "what and who".
- Everything above runs fully offline.

### Added 18 Dec (code written; see PLAN_2026-12-18.md)
- `experiments/depth-anything-v2/demo.py`: live relative-depth view (`.\run.ps1 depth-anything-v2 30 252`). Loads and infers; live FPS run still to record.
- `experiments/combined/vision.py`: one offline program (YOLO11n tracking + MediaPipe face/gesture + zones) emitting one `g1.vision.v1` JSON line per frame to stdout, a file or UDP. First test, laptop, 320 px, all models: about 11 FPS, 80 ms, 407 MB. Setup: `.\setup.ps1 combined`, run: `.\run.ps1 combined --seconds 20 --show`.
- `experiments/picamera2/demo.py` (Pi, falls back to webcam) and `experiments/esp-who/README.md` (ESP-WHO/ESP-DL plan): written, not run on hardware.

### Offline test (18 Dec, `.\run_offline_test.ps1`)
- Internet confirmed unreachable before and after the run. `combined/vision.py` ran 292 frames in 25 s: 11.7 FPS, 56 ms avg / 74 ms p95, 323 MB RAM. One person, 1 track ID, face in every frame, `person_appeared` event fired. Same speed as the online run, so the vision node needs no network.
- No gesture was logged in this run (none recognised); the online run logged Thumb_Up and Open_Palm. Gesture events flicker between frames, so the AI side should debounce them.
- Depth Anything V2 Small, laptop CPU: 3.4 FPS at 252 px (275 ms), 5.6 FPS at 196 px (166 ms). Not Pi-suitable.
- The 5-ID tracking run was the 4 m run, which only reached 3.4 FPS (208 ms) because the laptop was busy; the others ran at about 12 FPS. Likely cause: the tracker loses people between sparse frames (not re-tested).
- Box-area distance table: 1 m 76%, 1.5 m 47%, 2 m 26%, 2.5 m 27%, 3 m 39%, 4 m 25%. Not monotonic, so box size is still not usable for distance.

### Not done yet (updated 22 Dec)
- Picamera2, ESP-WHO and ESP-DL runs on hardware (need a Pi 4 and an ESP32-S3).
- Re-run the 4 m tracking test on an idle laptop.
- Screen-record the offline run as a demo video.
- Setup-from-zero page and report v2 with INR cost and the final recommendation.
- Done since this list was written: Depth Anything live run, MediaPipe dim-light run, camera hardware comparison (`docs/`), cloud vs on-device document (`docs/CLOUD_VS_ON_DEVICE.md`).

`repos/*` are shallow clones for reading source; the demos use the pip releases in each venv.
Each `installed.txt` records exact versions for the report.

### Added 21 Dec: repo survey and ESP32-S3 builds
- Read (not run): Unitree SDK (no G1 camera API; only a way to send commands to the robot) and Xiaozhi (cloud photo description, not offline vision). Findings in `docs/REPO_SURVEY.md`, which now has the comparison table.
- ESP-IDF v5.5.5 installed. Four examples build for the ESP32-S3: ESP-WHO `human_face_recognition` and `object_detect` (pedestrian), ESP-DL `hand_gesture_recognition` and `yolo11_detect`. Steps, pins and the three fixes needed are in `docs/ESP32_SETUP.md`.
- Not flashed (no board), so there are no ESP32 FPS, RAM or latency numbers. The ESP rows in the survey use Espressif's published latency, clearly marked as vendor figures.
- Still waiting: answers from Karan and Tarun on the JSON transport and fields; a board for the ESP32 runs; a Pi for the Pi runs.

### Added 22 Dec: edge models, ONNX, scene understanding, small VLM (laptop only)
- **Edge model shortlist:** `docs/EDGE_MODELS.md` (11 models: size, licence, speed, each number marked published, measured by us, or vendor).
- **YOLO11n export formats** (`experiments/ultralytics/export_bench.py`, 320 px, `bus.jpg`, 200 runs, median of 3 runs): `.pt` 22.7 FPS / 36.4 ms, **ONNX 35.3 FPS / 19.7 ms**, NCNN 23.4 FPS / 33.8 ms. Live webcam (320 px, 30 s): `.pt` 18.1 FPS, ONNX 27.5 FPS. TFLite int8 export fails on Windows (retry on Pi or Linux).
- **The combined node now defaults to ONNX** (`yolo11n.onnx` when `--imgsz 320`; `--model` overrides). Clean pair: ONNX 11.74 FPS / 70.3 ms vs `.pt` 8.21 FPS / 108 ms, about 1.4x faster (runs a few minutes apart, so approximate).
- **Scene understanding, rule-based** (`experiments/combined/scene.py`): a new `scene` field in the JSON, for example `"1 person in the centre, close. Also: a bottle on the left."`, smoothed over a 1 s window (`--scene-window`), plus a `scene_changed` event. Do not speak every `scene_changed` (gestures flicker). Field details: `docs/VISION_JSON_FOR_VOICE_AND_AI.md` section 4a. Camera tests online and offline (Wi-Fi off, 11.52 FPS, 70.8 ms, 447 MB) show the same speed, so it needs no network. The gesture sentence was only verified online.
- **Small VLM, SmolVLM-256M** (`experiments/vlm/`, `.\setup.ps1 vlm`, about 1.1 GB RAM, 3 to 4 s per answer): runs fully offline (`demo.py --offline`, Wi-Fi off tested on 3 scenes). It sees that a person is there but gets counting, "is someone close" and gestures wrong (wrong 3 of 3 offline). Use it only as a weak fallback; not measured on a Pi. Comparison in `docs/CLOUD_VS_ON_DEVICE.md` section 5a.
- **Depth Anything distance test** (252 px, one person at 1, 2, 3 m): centre closeness 30, 21, 11, so it fell with distance, but it is relative, from one trial and one background, and not validated. Keep a distance sensor on the robot. Speed this day was 2.75 to 3.0 FPS.
- **Commands:** `COMMANDS.md` is a one-line-per-command cheat sheet with when to run each. Results are in `TEST_GUIDE.md`.
- Still no Pi or ESP32 numbers. Everything above is laptop data.
