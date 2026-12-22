# Small vision models for edge devices (22 Dec 2026)

Author: Vision (Naveen Vashist). Scope: models small enough for a Raspberry Pi 4 (8 GB, CPU only) or an ESP32-S3, for the G1 vision node.

How to read the evidence:
- **Measured (laptop)** = our own run on the laptop CPU (AMD Ryzen, x86). It does not predict Pi speed.
- **Published** = figure from the model's own README or model card, linked below. Not reproduced by us.
- **Vendor (ESP)** = Espressif's own latency for the ESP32-S3, copied from `docs/REPO_SURVEY.md`.
- Nothing has been measured on a Pi or an ESP32 yet (no hardware).

## 1. Shortlist

| Model | Task | Size | Licence | Fits Pi 4 | Fits ESP32-S3 | Speed | Status for G1 |
|---|---|---|---|---|---|---|---|
| YOLO11n | 80 COCO objects, tracking | 2.6M params, 6.5 GFLOPs, 5.6 MB `.pt`, 10.6 MB ONNX. COCO mAP 39.5 | **AGPL-3.0** | Yes, at 320 px. Use ONNX or NCNN, not `.pt` | Only as a slow demo | Measured (laptop, 320): `.pt` 22.7 FPS, ONNX 35.3 FPS (see section 2). Vendor (ESP-S3, 320): about 1 FPS | **Main object and person model.** Check AGPL before shipping a product |
| YOLOv8n | 80 COCO objects | 3.2M params, 8.7 GFLOPs. COCO mAP 37.3 | AGPL-3.0 | Yes | No | Published: slower and less accurate than YOLO11n on Ultralytics' own CPU ONNX table (80.4 vs 56.1 ms at 640) | No: YOLO11n is better on both counts |
| NanoDet-Plus-m 320 | 80 COCO objects | 1.17M params, 0.9 GFLOPs, 1.2 MB int8. COCO mAP 27.0 | Apache-2.0 | Yes, and lighter than YOLO11n | Not tested by anyone we found | Published: 12 ms on 4x Cortex-A76 (a phone chip, faster than the Pi 4's A72) | **Alternative if AGPL is a problem.** Lower accuracy. Not tried yet |
| MobileNet-SSD (Caffe) | 20 VOC classes (no phone) | 23.3 MB | MIT | Yes | No | Measured (laptop): 29.0 FPS (camera-limited), 22 ms | Fallback only, too few classes |
| MediaPipe BlazeFace short-range | face box | 0.23 MB | Apache-2.0 | Yes, about one core | No (use ESP-WHO face instead) | Measured (laptop): 29.7 FPS (camera-limited), 3.4 ms | **Face model on the Pi** |
| MediaPipe gesture recogniser | hand landmarks + 7 gestures | 8.4 MB | Apache-2.0 | Yes | No (use ESP-DL hand gesture instead) | Measured (laptop): 28.4 FPS, 23 ms | **Gesture model on the Pi** |
| ESP-WHO / ESP-DL face (MSR + MNP) | face box | built into the firmware | MIT | n/a | Yes | Vendor (ESP-S3): about 23 FPS for one face | **Face on an ESP32 camera board.** Built, not flashed |
| ESP-DL pedestrian | person box | built in | MIT | n/a | Yes | Vendor (ESP-S3): about 8 FPS at 224 | **Person on an ESP32 camera board.** Built, not flashed |
| ESP-DL hand detect + gesture | hand + gesture | built in | MIT | n/a | Yes | Vendor (ESP-S3): about 4.9 FPS | Possible, slow. Built, not flashed |
| Depth Anything V2 Small | relative depth map | 24.8M params, 99 MB | Apache-2.0 (Small only) | No, too slow | No | Measured (laptop): 3.4 to 3.8 FPS at 252 px | Laptop only. The centre value fell with distance for one person at 1, 2, 3 m (30, 21, 11), but it is relative and depends on the scene (22 Dec, one trial), so keep a distance sensor on the robot |
| SmolVLM-256M-Instruct | describes a picture in words (scene understanding) | 256M params. About 0.8 GB RAM (published) | Apache-2.0 | Maybe for occasional questions, not every frame (not measured on a Pi) | No | Measured (laptop, bus.jpg): 2 to 5 s per answer, about 1.1 GB peak RAM; 25 to 28 s with image tiling | Only "on request" ("what do you see?"). Answers partly right on the test image (counted 2 of 4 people, missed that people are close) |

## 2. Does the file format change speed? (measured 22 Dec, laptop)

Test: `experiments/ultralytics/export_bench.py`. YOLO11n at 320 px, the same still image (`bus.jpg`, 810x1080) 200 times after 10 warm-up runs. No camera, so only the model is measured. Latency is YOLO's own preprocess + inference + postprocess time. Three runs per format, alternating, medians shown.

| Format | FPS (median of 3) | Latency avg / p95 ms | File | Detections on bus.jpg |
|---|---|---|---|---|
| PyTorch `.pt` (what we used so far) | 22.7 | 36.4 / 52.4 | 5.6 MB | bus, 4 people |
| ONNX (onnxruntime 1.32, CPU) | **35.3** | **19.7 / 25.8** | 10.6 MB | bus, 4 people, same as `.pt` |
| NCNN | 23.4 | 33.8 / 44.2 | 10.6 MB (folder) | bus, 4 people, same as `.pt` |
| TFLite int8 (LiteRT) | export failed | - | - | - |

Notes
- ONNX is about 1.8 times faster than `.pt` on this laptop, with the same detections. That is the easy win for the combined node.
- NCNN is about the same as `.pt` here. NCNN is tuned for ARM chips (the Pi), so this laptop number says nothing about the Pi. Ultralytics recommends NCNN for the Pi. Test it there.
- TFLite int8 cannot be exported on Windows: Ultralytics 8.4.240 says "LiteRT export only supported on Linux x86 and macOS". Retry on the Pi or a Linux machine.
- One single NCNN run gave 76.6 ms (p95 203). The three repeats were 30 to 38 ms, so that run is treated as an outlier (laptop busy).
- RAM is not compared. The same format read anywhere from 82 to 300 MB between runs, because Windows reports the working set, which the system trims. Do not quote these RAM numbers.
- Rows are in `benchmarks/results.csv` with model names ending `[export]`.
- Manual re-check (Naveen, one run each): `.pt` 31.0 FPS / 26.4 ms, ONNX 43.3 FPS / 16.1 ms, NCNN 29.0 FPS / 26.7 ms. Same order.

Live webcam check (22 Dec, `demo.py`, 320 px, all classes, 30 s, one run each):

| Format | Live FPS | Latency avg / p95 ms | Frames |
|---|---|---|---|
| `.pt` | 18.1 | 30.2 / 47.7 | 546 |
| ONNX | **27.5** | **15.1 / 20.9** | 831 |

Live, ONNX handles about 52% more frames at half the time per frame, close to the camera's 30 FPS cap. Tracking works with the ONNX file.

## 3. Recommendation (laptop data, nothing measured on Pi or ESP32 yet)

- **Pi 4 vision node:** YOLO11n at 320 px exported to ONNX or NCNN (whichever is faster on the Pi), plus MediaPipe face and gesture. Same models as today, only the file format changes.
- **If AGPL is not acceptable:** NanoDet-Plus-m (Apache-2.0) instead of YOLO11n, accepting lower accuracy (mAP 27 vs 39.5). Not tried yet.
- **ESP32-S3 camera board:** ESP-WHO face and ESP-DL pedestrian only. YOLO11n at about 1 FPS (vendor) is too slow for live use.
- **Depth:** not on the robot's small boards. Use an ultrasonic or time-of-flight sensor for distance.
- **Scene description:** see Phase 4 (rule-based sentence vs SmolVLM vs cloud), to be filled in.

## 4. Next tests (need hardware)
- Pi 4: `export_bench.py pt,onnx,ncnn 320 200`, and the TFLite int8 export (works on Linux).
- Pi 4: the combined node with the ONNX model.
- ESP32-S3: flash face and pedestrian, compare with the vendor figures above.

## Sources
- YOLO11n and YOLOv8n params, FLOPs, mAP, CPU ONNX latency: [Ultralytics YOLO11 vs YOLOv8](https://docs.ultralytics.com/compare/yolo11-vs-yolov8)
- NCNN on Raspberry Pi: [Ultralytics Raspberry Pi object detection](https://www.ultralytics.com/blog/raspberry-pi-object-detection)
- NanoDet-Plus: [RangiLyu/nanodet README](https://cdn.jsdelivr.net/gh/rangilyu/nanodet@main/README.md), [releases](https://www.github.com/RangiLyu/nanodet/releases)
- SmolVLM-256M: [model card](https://huggingface.co/HuggingFaceTB/SmolVLM-256M-Instruct), [SmolVLM paper (RAM figure)](https://arxiv.org/pdf/2504.05299)
- ESP vendor figures: see `docs/REPO_SURVEY.md`
