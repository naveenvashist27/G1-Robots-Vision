# Vision Test Guide (what we run, what to do, what to record)

Run every command from the project folder in PowerShell. Stand about 1.5 m from the laptop, face the camera, good light.
After each test, write the result in the "Record" table at the bottom (and add a row to the step tracker).

## What each program is

| Program | Models | What it shows | Used for |
|---|---|---|---|
| Combined vision (`combined`) | YOLO11n + MediaPipe | person boxes with ID, face box, hand gesture name, LEFT/CENTER/RIGHT zone level, EVENT text. Also writes JSON. | Main G1 vision node. Output goes to the voice/AI side. This is the offline demo. |
| YOLO (`ultralytics`) | YOLO11n | boxes + labels + track IDs + zones | Object detection and tracking benchmark |
| MediaPipe (`mediapipe`) | MediaPipe | face box / hand landmarks + gesture | Face and gesture benchmark |
| OpenCV (`opencv`) | Haar, HOG, MobileNet-SSD | classic detection | Baseline / fallback |
| Depth Anything (`depth-anything-v2`) | Depth Anything V2 Small | camera (left) + coloured depth map (right): bright/orange = close, dark/purple = far | Obstacle and scene depth. Not a heat camera. Too slow for Pi. |

## Test 1: Integrated offline test (the demo video)
Command: `.\run_offline_test.ps1`  (turns off network when asked; runs 25 s)
Window "g1 vision" opens on top. Do these in order, about 4 s each:

| Step | What you do | What you should see | Expected JSON/event |
|---|---|---|---|
| 1 | Walk into view | green box "person 1", face box | `person_appeared` |
| 2 | Stay still, face camera | face box, CENTER zone NEAR/CLOSE (box area) | persons=1 faces=1 |
| 3 | Thumbs up | text "Right: Thumb_Up" | `gesture:Thumb_Up` |
| 4 | Open palm | "Open_Palm" | `gesture:Open_Palm` |
| 5 | Victory (V sign) | "Victory" | `gesture:Victory` |
| 6 | Move to the left, then right | person ID stays 1; LEFT/RIGHT zone label changes | same id, zone changes |
| 7 | Hold a phone or bottle | object label on box | `objects` list |
| 8 | Leave the frame | boxes disappear | `person_left` |

Pass if: script says OFFLINE before and "Online during run: False" after; about 11 FPS; events appear; no crashes.
Last result (18 Dec): 292 frames, 11.7 FPS, 56 ms, person + face every frame, no gesture recognised.

## Test 2: Person tracking and IDs
`.\run.ps1 ultralytics yolo11n.pt 30 640 person`
One person walks across: ID should stay the same. Two people cross: IDs stay different. At the end it prints unique IDs. Pass: unique IDs == number of people (extra IDs = ID switches). Close other apps first (a busy laptop caused the 5-ID run).

## Test 3: Object detection
`.\run.ps1 ultralytics yolo11n.pt 30 640 all`
Show phone, bottle, chair, cup, laptop. Record which are named correctly and how often.

## Test 4: Face and gesture (MediaPipe)
`.\run.ps1 mediapipe 30 both`
Face straight, side face, half covered; gestures Thumb_Up, Victory, Open_Palm, Closed_Fist, Pointing_Up, Thumb_Down, ILoveYou. Record detected yes/no. Repeat in dim light (still open).

## Test 5: Depth
`.\run.ps1 depth-anything-v2 30 252`
Move your hand towards and away from the camera. The hand should turn bright orange when close and purple when far; the "centre closeness" number rises as something gets closer. Last result: 3.4 FPS.

## Test 6: Standing distance (optional, low value)
Distance from box size was not usable, so skip unless asked.

## Record (fill after each run)

| Date | Test | Result / FPS | Notes (what worked, what failed) |
|---|---|---|---|
| 18 Dec | 1 Offline integrated | 11.7 FPS, 56 ms | Offline confirmed. Person+face OK. Gestures not shown (window was hidden behind VS Code, now fixed). |
| 18 Dec | 5 Depth | 3.4 FPS @252, 5.6 FPS @196 | Works, too slow for Pi |
| 18 Dec | Integrated, 2 people, online (`run.ps1 combined --imgsz 480`) | 11.1 FPS, 77 ms avg / 104 p95, 760% CPU, 230 MB, 1929 frames | 2 people in 801 frames, main IDs 1 and 3 (831 / 773 frames). Gestures matched to the right person (Thumb_Up, Open_Palm, Pointing_Up, Victory, Closed_Fist). Objects: bottle, phone, remote, laptop. Weak: 7 IDs for 2 people (26 person_appeared events, so some are re-entries), no face in 36% of frames, phone sometimes "remote", holding is an overlap guess. File: benchmarks/integrated_run.jsonl |
| 18 Dec | YOLO OFFLINE (`run_offline_test.ps1 ultralytics yolo11n.pt 40 480 all`) | 15.4 FPS, 42 ms avg / 58 p95, 658% CPU, 220 MB, 620 frames | Network confirmed unreachable at end. No hang, no network errors in log; same speed as online (480 px online: 17 FPS, 41 ms). 4 track IDs (1: 619 frames, 3: 511, 8: 124, 13: 31); people count not noted, so ID switches unknown. Object labels not logged, only seen on screen. Log: benchmarks/offline_ultralytics_20261218_130904.txt |
| 18 Dec | MediaPipe OFFLINE (`run_offline_test.ps1 mediapipe 45 both`) | 27.8 FPS (camera-limited), 23.7 ms avg / 35.4 p95, 91% CPU, 167 MB, 1251 frames | Network confirmed unreachable at end, no errors; same as online (28.7 FPS, 24.5 ms). Faces: 0 in 13 frames, 1 in 647, 2 in 570, 3 in 21. Hands: 0/1/2 in 451/362/438 frames. Gestures counted: Thumb_Up 154, Open_Palm 152, Closed_Fist 211, Thumb_Down 96, Victory 88, Pointing_Up 79; ILoveYou 0 (not confirmed whether shown). Counts are detections, not verified correct. Log: benchmarks/offline_mediapipe_20261218_132410.txt |
| 18 Dec | MediaPipe face, dim-light run (`run.ps1 mediapipe 30 face`) | 29.4 FPS, 3.2 ms avg / 3.9 p95, 30% CPU, 160 MB, 884 frames | Face found in 884 of 884 frames (0 misses). Lighting level and whether side-face/half-covered poses were done are NOT confirmed by the user, so treat as unverified dim-light result. Haar in dim light (17 Dec): bad to moderate. |
| 18 Dec | OpenCV classic OFFLINE (`run_offline_test.ps1 opencv 640 480 40 classic`) | 22.3 FPS, 35.8 ms avg / 42.7 p95, 529% CPU, 168 MB, 892 frames | Network confirmed unreachable at end; same speed as online (22.5 FPS, 34.8 ms). Haar face seen in 481/892 frames (54%), nothing detected in 411 frames; HOG person seen in only 7 frames. 41/4/1 frames had 2/3/4 boxes (likely false hits if one person). Poses done: front, side, half-covered, full body. Much weaker than MediaPipe (face missed in 1%). Log: benchmarks/offline_opencv_20261218_133900.txt |
| 18 Dec | OpenCV SSD OFFLINE (`run_offline_test.ps1 opencv 640 480 40 ssd`) | 29.0 FPS (camera-limited), 22.2 ms avg / 27.6 p95, 562% CPU, 138 MB, 1160 frames | Network confirmed unreachable at end; same as online (29.0 FPS, 22.4 ms). person seen in 1160/1160 frames, bottle 858 (74%, higher than the ~25% expected from a 10 s hold, cause unknown), chair 82 (7%), no phone label (no such class, as expected). Boxes per frame 1/2/3/4 = 285/759/114/2. Second-person segment not visible in counts. Log: benchmarks/offline_opencv_20261218_134127.txt |
| 18 Dec | Depth Anything V2 Small OFFLINE x2 (`run_offline_test.ps1 depth-anything-v2 30 252`) | run 1: 3.8 FPS, 251 ms avg / 315 p95, 577% CPU, 442 MB (114 frames); run 2: 3.0 FPS, 314 / 427 ms, 543% CPU, 358 MB (91 frames) | Network confirmed unreachable at end of both. Speed same range as online (3.4 FPS, 275 ms); run 2 slower, probably a busier laptop. Near=bright/far=dark colour check NOT yet confirmed by the user. Logs: benchmarks/offline_depth-anything-v2_20261218_135010.txt and _142128.txt |
| 18 Dec | Combined node OFFLINE, 2 people (`run_offline_test.ps1 combined --imgsz 480 --seconds 60 --show --out ..\..\benchmarks\offline_combined_2p.jsonl`) | 8.7 FPS, 100 ms avg / 162 p95, 720% CPU, 309 MB, 525 frames | Network confirmed unreachable at end. Only 2 track IDs for 2 people (id1 frames 2-486, id3 frames 3-525), no switches (online 2-person run had 7 IDs). 2 persons in 395 frames, 1 in 129. Gestures seen: Thumb_Up 33, Victory 42, Pointing_Up 26, Thumb_Down 6; Open_Palm and Closed_Fist never appeared (both did in the online run). 43 of 107 gesture detections (all Victory and some Pointing_Up) were not linked to any person (hand outside every person box); person 3 got only 2 gestures. Objects: bottle 795 detections (more than 1 per frame) but only 5 linked to a person; chair 161, 41 linked. Slower than online 2-person run (11.1 FPS, 77 ms); about 7 FPS in the first 20 s, about 10 FPS later; cause not isolated. Wall time 96 s for a 60 s run; startup online is about 8 s, so about 30 s offline startup is unexplained (startup timer added to vision.py to check next run). Files: benchmarks/offline_combined_2p.jsonl, benchmarks/offline_combined_20261218_161210.txt |
| 18 Dec | Combined node: gesture-to-person fix (hand outside every box now goes to the nearest person within 0.6 box heights) | replay of recorded data, no new camera run | On benchmarks/offline_combined_2p.jsonl linked gestures rose from 64 to 103 of 107 (person 3 gained 21, person 1 gained 18, mostly Victory and Pointing_Up). Online 2-person file unchanged (317/317 already linked). Replay shows more links, not that they are correct; needs a live 2-person check. |
| 19 Dec | Phase 1.1: combined node online vs offline, 2 people, same command (`--imgsz 480 --seconds 60 --show`) | Online: 6.65 FPS, 141.0 ms avg / 179.6 p95, 727% CPU, 243 MB, 399 frames. Offline: 6.45 FPS, 141.3 / 193.9 ms, 691% CPU, 219 MB, 388 frames | **Network does not change speed** (3% FPS, 0.3 ms). **Offline start-up was 35.5 s vs 6.6 to 10.5 s online (two online checks).** Cause confirmed: Ultralytics runs `is_online()` at import (2 DNS lookups); with the network off each fails after 12.1 s and 12.0 s (probe), which is 24.1 s of the extra 28.9 s. Setting `YOLO_OFFLINE=1` skips them (read in `ultralytics/utils/__init__.py` 8.4.245; the effect of the variable itself is not yet timed). Offline 2-person run: 340 frames with 2 people, IDs 1 (362 frames), 3 (374), 16 (9 frames). Today's speed (about 6.5 FPS) is much lower than 18 Dec online (11.1 FPS, 77 ms) in BOTH modes, so the slowdown is the laptop (plan: Balanced, plugged in, browsers open), not offline. Cause not isolated; Best-performance re-run pending. Online Run A start-up line was not captured. Files: benchmarks/offline_combined_20261219_124718.txt, benchmarks/offline_combined_phase1.jsonl |
| 19 Dec | Phase 1.2: Depth Anything V2 (vits, 252 px) colour check, online | `.\run.ps1 depth-anything-v2 30 252` | 3.76 FPS, 249.5 ms avg (p95 284.0), 580% CPU, 387 MB, 113 frames. Colours as expected: close hand was bright orange/yellow, far wall dark purple, wall darker than the person. Centre-closeness number: answer not given yet (message cut off), so not recorded. Same 3-4 FPS as 18 Dec. Offline run not done. |
| 19 Dec | Phase 1.4: combined node live 2-person check of the gesture-to-person fix, online (`--imgsz 480 --seconds 40 --show`) | `.\run.ps1 combined --imgsz 480 --seconds 40 --show` | 8.0 FPS, 110.8 ms avg (p95 149.2), 663% CPU, 220 MB, 321 frames. Pasted stream starts at frame 72. Every gesture in it carries a person_id (none left unassigned). Two weak spots seen in the data: (1) a hand sitting where the two person boxes overlap flips between id 4 and id 9 from one frame to the next (frames 166-185, hand near x=365); (2) when one person's box drops for a few frames, their hand is credited to the other person (about frames 176-182 and 201-209). Also an id 7 box that stays at the same spot (x 207-220, y 17-19 to 319, 252-255) and a face box at the top edge, probably a wall object and not a person (not checked). Not yet confirmed against who actually did each gesture. |
| 19 Dec | Phase 2: offline demo run for the video, combined node, Wi-Fi off (`run_offline_test.ps1 combined --imgsz 480 --seconds 60 --show`) | `.\run_offline_test.ps1 combined --imgsz 480 --seconds 60 --show` | 5.17 FPS, 130.4 ms avg (p95 191.0), 562% CPU, 217 MB, 311 frames. You report it ran offline and detected 2 people and gestures; the log holds person ids 1 and 6 and Open_Palm. The log does not contain the 'Online at the end' line (console only), and the video file location is not recorded yet. Slower than the 8.0 FPS online run an hour earlier; screen recording load is a likely cause, not isolated. Log: `benchmarks/offline_combined_20261219_154631.txt`. |
| 21 Dec | Repo reading: Unitree SDK (`unitree_sdk2_python`, read only, nothing run) | n/a | No G1 camera API: camera examples exist only for Go2 and B2 (`VideoClient`). G1 clients: locomotion, arm, audio (TTS, volume, LED). No depth or RealSense code. DDS publish example exists, so a UDP-to-DDS bridge looks possible (not tested). Which G1 variant we have is unverified. |
| 21 Dec | Repo reading: Xiaozhi (`78/xiaozhi-esp32`, read only, nothing run) | n/a | MIT. Voice assistant, WebSocket or MQTT+UDP, MCP tools on the device. Camera is a cloud call: JPEG sent to an "explain" URL via tool `self.camera.take_photo`. No on-chip detection. About 29 board folders have camera code. Offline use of the whole stack unverified. |
| 21 Dec | ESP-IDF install (`eim install -i v5.5.5 -t esp32s3`) | installed, `idf.py --version` = v5.5.5 | Needed 3 fixes: re-unpack two half-extracted compilers, use v5.5.5 not v5.5.0 (no S3 camera support), pin component versions. Details in docs/ESP32_SETUP.md. |
| 21 Dec | ESP-WHO `human_face_recognition` BUILD, ESP32-S3-EYE | build OK, 4,316,800 bytes, 40% of app partition free | Built only, NOT flashed (no board). No FPS or RAM yet. |
| 21 Dec | ESP-WHO `object_detect` + `pedestrian_detect` BUILD, ESP32-S3-EYE | build OK, 2,831,664 bytes, 65% free | Built only, NOT flashed. Vendor figure for the model: about 8 FPS (not ours). |
| 21 Dec | ESP-DL `hand_gesture_recognition` BUILD, esp32s3 | build OK, 2,403,968 bytes, 66% free | Built only, NOT flashed. Static bundled image, not a live camera. |
| 21 Dec | ESP-DL `yolo11_detect` BUILD, esp32s3 | build OK, 3,987,696 bytes, 51% free | Built only, NOT flashed. Static bundled image. Vendor figure for YOLO11n on S3: about 1 FPS at 320, 0.25 FPS at 640 (not ours). |

## Step tracker (one step at a time: set up, test online, test offline, record, then move on)

Needed for the final recommendation to sir. A step is only "done" when all four boxes are filled.

| Step | Set up | Tested online | Tested offline | Recorded |
|---|---|---|---|---|
| OpenCV (Haar, HOG, MobileNet-SSD) | yes | yes | yes, classic and SSD, 18 Dec (same speed as online) | yes |
| Ultralytics YOLO + tracking + zones | yes | yes | yes, 18 Dec (15.4 FPS, same as online) | yes |
| MediaPipe face + gesture | yes | yes | yes, 18 Dec (27.8 FPS, same as online) | yes (dim-light run done, lighting unconfirmed) |
| Depth Anything V2 Small | yes | yes (3.4 FPS) | yes, 18 Dec x2 (3.0 to 3.8 FPS) | yes (near/far colour check unconfirmed)|
| Combined vision node (JSON) | yes | yes (1 and 2 people) | yes: 1 person 18 Dec, and 2 people 18 Dec (2 IDs, no switches; gesture-to-person linking weak) | yes |
| Picamera2 on Pi | script written | needs Pi | needs Pi | no |
| ESP-WHO / ESP-DL on ESP32-S3 | yes, ESP-IDF v5.5.5 installed, 4 examples build (21 Dec) | needs board | needs board | builds recorded, runs need a board |
| Unitree SDK, Xiaozhi (reading only) | cloned, read | not applicable | not applicable | yes, see 21 Dec rows |

OpenCV, YOLO, MediaPipe and the combined node are proven offline (network confirmed unreachable at the end of each run, speed same as online). Depth Anything is proven offline too (speed only). Combined node re-run offline with 2 people is done. Still to do: confirm the Depth Anything near/far colours; find out why the combined node offline run took about 30 s longer to start.

21 Dec: ESP-WHO and ESP-DL now build for the ESP32-S3 (four examples) but nothing has been flashed, so no ESP32 FPS, RAM or latency exists. Flash and measure as soon as a board arrives (steps in docs/ESP32_SETUP.md).
