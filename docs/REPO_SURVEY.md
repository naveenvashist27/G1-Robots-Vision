# Repo survey and comparison for G1 vision integration (updated 21 Dec 2026)

How to read the evidence in this file:
- **Read** = I opened the repo's code or README (Unitree SDK, Xiaozhi, ESP-WHO, ESP-DL, all cloned under `repos/`).
- **Built** = compiled with ESP-IDF v5.5.5 for the ESP32-S3 on 21 Dec, never flashed or run (no board yet).
- **Measured (laptop)** = our own runs on the laptop CPU, from `README.md` and `benchmarks/`.
- **Vendor figure** = latency published in the repo's own model README for an ESP32-S3 at 240 MHz with octal PSRAM. We have not reproduced it. Use it as a planning number only.
- Anything else is marked unverified.

Assumption: "G1" means the Unitree G1 humanoid. Your brief never says so. Confirm with sir.

## 1. Comparison table

FPS for the ESP rows is computed as 1000 / (preprocess + model + postprocess ms) from the vendor tables, for the model alone on one frame (no camera, no display).

| Repo | What it does for us | Licence | Runs on | Speed | RAM | Works offline | Camera | Reuse for G1 |
|---|---|---|---|---|---|---|---|---|
| OpenCV | Haar face, HOG person, MobileNet-SSD (20 classes) | Apache-2.0 | laptop, Pi | Measured (laptop): SSD 29.0 FPS, Haar+HOG 22.5 FPS | 141 / 179 MB | Yes, tested offline 18 Dec | USB, Pi | Maybe: fallback only, weak quality |
| Ultralytics YOLO11n | 80 classes, person tracking IDs | **AGPL-3.0** | laptop, Pi | Measured (laptop): 13.5 FPS at 640, 17.0 at 480, 22.8 at 320 | 335 to 364 MB | Yes, tested offline 18 Dec | USB, Pi | Yes for objects and tracking. Check AGPL if we ship a product. |
| MediaPipe | face box, hand landmarks, 7 named gestures | Apache-2.0 | laptop, Pi | Measured (laptop): face 29.7 FPS (3.4 ms), face + gesture 28.7 FPS | 157 to 207 MB | Yes, tested offline 18 Dec | USB, Pi | Yes: best face and gesture on the laptop |
| Depth Anything V2 Small | relative depth map (not metres) | Apache-2.0 (Small only; larger models are CC-BY-NC) | laptop | Measured (laptop): 3.4 to 3.8 FPS at 252 px | 387 MB | Yes, tested offline 18 Dec | USB | No for Pi or ESP32: too slow. Maybe on the laptop. |
| Our combined node (`experiments/combined`) | YOLO + MediaPipe + zones, emits `g1.vision.v1` JSON | ours | laptop | Measured (laptop): about 5 to 11 FPS, depends on people in frame | 217 to 309 MB | Yes, tested offline 18 and 19 Dec | USB | Yes: the main node |
| Picamera2 | Pi camera capture only, no detection | BSD-2-Clause | Pi only | Not measured (needs a Pi) | n/a | n/a | Pi camera | Maybe: needed if we pick a Pi camera |
| ESP-WHO | camera apps on top of ESP-DL: face recognition, face / pedestrian / cat / dog detect | MIT | ESP32-S3, P4 | Built, not run. Vendor figure below. | Not measured | Examples need no Wi-Fi (not tested) | Board camera (S3-EYE, Korvo-2, P4 EV) | Maybe: good for a small camera board |
| ESP-DL | models and runtime: face, pedestrian, hand, YOLO11n | MIT | ESP32-S3, S31, P4 | Built, not run. Vendor figures below. | YOLO11n: 8 MB flash and 8 MB PSRAM (vendor). Others not listed. | Yes, runs on the chip | Static image in the examples we built | Maybe: only light models are usable on the S3 |
| Xiaozhi (xiaozhi-esp32) | ESP32 voice assistant; the camera is sent as JPEG to a cloud model | MIT | ESP32-C3, S3, P4 (about 29 board folders have a camera) | Read, not run | Not measured | **No**: voice and image understanding need a server | OV2640 etc. via esp_camera | Maybe: copy the MCP tool idea. Not for offline vision. |
| Unitree SDK (`unitree_sdk2_python`) | sends commands to the robot (walk, arms, voice, LEDs) over DDS | BSD-3-Clause | robot network | n/a, no vision code | n/a | Local network only | **None for the G1** in this repo (camera examples are Go2 and B2 only) | Maybe: last step only, vision JSON to a robot action |

### Vendor latency on ESP32-S3 (from each model's README, not reproduced by us)

| Model | Input | Total ms per frame | FPS | Note |
|---|---|---|---|---|
| Face, two-stage (MSR + MNP) | 120x160 then 48x48 | about 43 for one face | about 23 | The `human_face_detect` default. Cost grows per extra face. |
| Face, ESPDET pico 224 | 224x224 | 137 | 7.3 | |
| Face, ESPDET pico 416 | 416x416 | 445 | 2.2 | mAP 0.598 vs 0.504 at 224 |
| Pedestrian (`pedestrian_detect`) | 224x224 | 125 | 8.0 | What Test B builds |
| Hand detect + gesture classify | 224x224 then 128x128 | 203 | 4.9 | Detect alone 7.8 FPS, classify alone 13.5 FPS |
| YOLO11n 320 | 320x320 | 992 | 1.0 | Same model on the P4 is about 3.1 FPS |
| YOLO11n 640 | 640x640 | 4006 | 0.25 | Not usable live on the S3 |

For comparison, the laptop runs YOLO11n at 640 at 13.5 FPS. The S3 is roughly 50 times slower on the same model at the same size, and 20 times slower at 320 vs 320.

## 2. What the numbers mean

- **Face and person on the ESP32-S3:** about 8 FPS for pedestrian detection and up to 23 FPS for a single face. That is enough for "someone is in front of the robot" and "a face is present".
- **Objects, tracking and gestures:** not realistic on the S3. YOLO11n is about 1 FPS even at 320. The gesture path is about 5 FPS and has fewer gestures than MediaPipe (ESP-DL: 10 classes, MediaPipe: 7).
- **ESP32-P4** is about 3 times faster than the S3 on the same models (vendor figures), but ESP-WHO and ESP-DL only list it with its own boards.
- **Split design that fits the numbers:** a small ESP32 board does face or person presence and wakes the system. The laptop or a Pi runs YOLO and MediaPipe for objects, tracking and gestures. All of it works offline.
- **Xiaozhi is the opposite design:** its camera sends photos to a cloud model. Use it as the "cloud" side of the cloud vs on-device comparison, and for the MCP tool idea.
- **Unitree** does not change the vision choice. It only matters for how a result becomes a robot action.

## 3. Findings per repo

### Unitree (`unitree_sdk2_python`), read 21 Dec
- Python wrapper over DDS (CycloneDDS). Publish and subscribe with `ChannelPublisher` and `ChannelSubscriber`.
- G1 clients: locomotion (`LocoClient`, including `WaveHand`), arm actions, audio (`AudioClient`: text-to-speech `TtsMaker`, volume, `LedControl`).
- No camera API for the G1. Camera and video clients exist only for Go2, B2 and B2W (`VideoClient`, service "videohub", JPEG frames). No RealSense, depth or lidar code beyond a Go2 lidar switch.
- G1 uses the `unitree_hg` message set. Go2, B2 and others use `unitree_go`.
- Unverified: which G1 variant we have, whether it has a depth camera, and how its camera is reached.
- Idea, not tested: a bridge from our UDP JSON to DDS, so `person_appeared` can trigger a greeting or an LED colour.

### Xiaozhi (`78/xiaozhi-esp32`), read 21 Dec
- MIT. Voice assistant firmware with wake word, Opus audio over WebSocket or MQTT+UDP, and an MCP server on the device.
- The camera (`Esp32Camera`) captures a frame, encodes JPEG and uploads it with a question to an "explain" URL. The device does no detection.
- The AI calls the camera through the MCP tool `self.camera.take_photo`. About 29 boards in `main/boards/` have camera code, for example `bread-compact-wifi-s3cam` (OV2640), `dfrobot/df-s3-ai-cam`, `chd-esp32s3-eye`.
- Default server is xiaozhi.me. Community self-hosted servers are listed in its README (Python, Java, Go). I did not read them.
- Idea, not tested: expose `g1.vision.v1` as a similar MCP tool, for example "who is in front of the robot".
- Unverified: whether the whole stack can run with no internet on a local server.

### ESP-WHO and ESP-DL, built 21 Dec
- Both build with ESP-IDF v5.5.5 for the ESP32-S3. Details and pins in [ESP32_SETUP.md](ESP32_SETUP.md).
- ESP-WHO master is newer than its own published components, so examples only build after pinning versions from their shipped lock files.
- ESP-WHO examples use the live camera. The ESP-DL examples we built (`hand_gesture_recognition`, `yolo11_detect`) run on one bundled picture, not a camera.
- Not flashed. No FPS or RAM measured on the chip yet.
- The ESP32-S3-EYE may be end-of-life per one index. Check before buying.

### Not changed from the first pass (still unverified)
- [LeRobot G1 integration](https://huggingface.co/docs/lerobot/en/unitree_g1): streams the G1 head camera over ZMQ to a workstation. Reference only; this is the lead for how to get G1 camera frames.
- [nkasmanoff/pi-card](https://github.com/nkasmanoff/pi-card): Raspberry Pi 5 assistant with mic, speaker, camera and a local vision-language model. Reference only.
- [Picovoice local voice agent recipe](https://picovoice.ai/cookbook/llm-voice-ai-agent-assistant/): local wake word, speech to text, LLM and text to speech on Pi 4 and 5. For Karan.

## 4. Recommendation so far

1. **Main vision node:** our combined node on a laptop-class computer (YOLO11n + MediaPipe, offline). It has the only measured results.
2. **Small camera board, if we need one:** ESP-WHO or ESP-DL on an ESP32-S3 for face or person presence only, not for objects or gestures. Try this first once a board is here, because both examples already build.
3. **Voice-to-AI link:** copy Xiaozhi's MCP tool idea so the AI can ask the vision node for the current scene.
4. **Robot actions:** Unitree SDK, only after the robot and variant are confirmed.
5. **Pi 4:** still unmeasured. YOLO and MediaPipe numbers on it are needed before we can say whether it can replace the laptop.

## 5. Open questions for the team lead
1. Is our robot the Unitree G1, and which variant (EDU or not)?
2. Does it have its own depth or head camera we can read, or must we add a camera?
3. Should vision run on the robot's computer, a Pi, or an ESP32?
4. Which ESP32-S3 board is arriving?

## 6. Gaps against the brief (what this table cannot answer yet)
- No Pi or ESP32 measurements (need hardware).
- No INR cost per option.
- No demo video of the ESP32 or Pi experiments.
- Vendor numbers above are not ours and must be replaced by measured ones.
