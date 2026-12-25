# Imou Wi-Fi camera tests (25 Dec 2026)

Camera: Imou Wi-Fi pan/tilt indoor camera (Dahua-based), on the office Wi-Fi, read by the laptop over RTSP.
Vision node: `experiments/combined/vision.py` (YOLO11n ONNX 320 + MediaPipe face/gesture + scene), laptop CPU (AMD Ryzen).

## Setup
- Stream URL: `rtsp://admin:<camera password>@<camera IP>:554/cam/realmonitor?channel=1&subtype=1`
  - `subtype=0` main stream: 1920x1080, 25 fps
  - `subtype=1` sub stream: 640x480, 15 fps (used for all tests below)
- Opening the stream takes about 2-3 s.
- Never put the password in files or commits.

Run:
```powershell
.\run.ps1 combined --camera "rtsp://admin:<password>@<camera IP>:554/cam/realmonitor?channel=1&subtype=1" --show --seconds 20 --out ..\..\benchmarks\imou_<test>.jsonl
```

## Test 1: distance (one person facing the camera, room lights on)
Files: `benchmarks/imou_dist_{1,2,3,4}m.jsonl`

| Distance | Person detected | Confidence | Box size (% of frame) | Range label | Face detected | fps | Latency |
|---|---|---|---|---|---|---|---|
| 1 m | 100% | 0.91 | 25.3 | close / near (border) | 54% | 12.2 | 65 ms |
| 2 m | 100% once standing* | 0.86 | ~7.5 | far / near (border) | 3% | 10.4 | 61 ms |
| 3 m | 100% | 0.84 | 5.4 | far | 3% | 11.4 | 40 ms |
| 4 m | 100% | 0.82 | 4.0 | far | 0% | 13.5 | 42 ms |

\* The 2 m run started while the tester was still walking to the mark (first ~10 s), so 85% over the whole run.
Thumb-up was recognised at 2 m (18 frames).

### Findings
1. **People are detected reliably up to 4 m** on the 640x480 sub stream, with one stable track ID per run.
2. **Faces are lost beyond about 1 m.** The face model is BlazeFace *short range*, which is built for faces within about 2 m of the camera.
   Fix to try: the full-range BlazeFace model, or run face detection on the 1080p main stream.
3. **The range label is only a rough guide.** It comes from box size (NEAR > 8%, CLOSE > 25%), which gives close up to about 1 m, near about 1-2 m and far beyond 2 m.
   3 m and 4 m differ by only 1.4% of the frame, so box size cannot give metres. Use Depth Anything or a depth camera for real distance.
4. **Speed is the same as the laptop webcam** (10-13 fps, 40-65 ms per frame), so Wi-Fi did not slow processing.

### Role for the G1
Good as a fixed room camera and for test recordings (people, gestures, entry and exit events, night mode).
Not suitable as the robot's own camera: Wi-Fi delay and drop-outs, separate power, no depth.
The G1 should keep a wired camera on the Pi.

## Test 2: gestures (one person, room lights on, hand at chest height)
Files: `benchmarks/imou_gest_{1,2,3}m.jsonl` (the 1 m file holds two runs).
Sign order asked: thumb up, thumb down, open palm, fist, pointing up, victory, about 5 s each.

| Gesture | 1 m | 2 m | 3 m |
|---|---|---|---|
| Thumb up | yes (0.72) | yes (0.62) | weak, first 6 s only (0.50) |
| Thumb down | yes (0.92) | not seen | no |
| Open palm | yes (0.57) | yes (0.63) | no |
| Fist | yes (0.94) | yes (0.83) | no |
| Pointing up | yes (0.92) | weak, 3 frames (0.50) | no |
| Victory | yes (0.88) | yes (0.88) | no |
| Frames with a hand found | 28% | 78% | 2% |

Numbers in brackets are the median confidence.

### Findings
1. **Gestures work up to 2 m. At 3 m they effectively stop:** a hand was found in only 2% of frames.
   The hand model scans the whole 640x480 picture, and at 3 m a hand is only about 15-20 pixels wide.
2. **Weak at 2 m:** thumb down was never seen, and pointing up was seen in only 3 frames.
3. **Hands were found less often at 1 m (28%) than at 2 m (78%).** The hand is probably near or outside the bottom edge of the picture at 1 m. Hold signs higher, or tilt the camera down.
4. **Fix to try:** crop each detected person box, enlarge it and run the hand model on the crop. We already have the boxes. Alternatively run gestures on the 1080p main stream.

## Test 3: low light (partial, 1 m only)
File: `benchmarks/imou_night_1m.jsonl`. Darkest room available during the day; it is not confirmed that the camera switched to infrared (black and white).

| | Low light, 1 m | Normal light, 1 m (Test 1) |
|---|---|---|
| Person detected | 99% (conf 0.91) | 100% (conf 0.91) |
| Face detected | 41% | 54% |
| Hand / gesture found | 55% (thumb up only; the fist at 20-25 s was not seen) | - |
| Camera / processing fps | **3.6** | 12.2 |
| Stream open time | 5.9 s | 2.2 s |

Finding: the run dropped to 3.6 fps. The likely cause is the camera lowering its frame rate in low light (longer exposure). This is not yet measured directly. Processing per frame was also slower in this run (136 ms vs 65 ms).
Detection quality stayed good. A true infrared test is still pending; repeat it after dark or with infrared forced on in the app.

## Test 4: two people (count, IDs, crossing, leaving)
File: `benchmarks/imou_multi.jsonl` (two 40 s runs in one file).

| | Run 1 | Run 2 |
|---|---|---|
| Speed | **1.7 fps** (125 ms per frame) | **2.5 fps** (106 ms per frame) |
| 2 people counted while both were in view | yes | yes |
| IDs kept while people moved and crossed | yes (IDs 1 and 2 kept through the swap at ~32 s) | ID 1 lost at ~25 s, an ID 1 box seen again at ~34 s (likely an ID mix-up) |
| Extra detection | a 3rd small box (5% of frame, centre) from 34 s, to check: background person or false detection | none |
| Person leaving | not done in this run | `person_left` event fired; "Nobody in view" from 34 s |

### Findings
1. **Counting two people works,** and the left/centre/right and near/close labels follow each person correctly.
2. **These runs were very slow (1.7-2.5 fps), not normal for this setup.** Right after the test, the camera alone delivered 15 fps with lights on.
   The likely cause is that the room was still dim from Test 3, plus processing was twice as slow (105-125 ms vs 40-65 ms). The power plan or battery saver may be the reason for that.
3. **Low fps hurts tracking:** at about 2 fps people move a long way between frames, so the tracker can mix up IDs (run 2).
   Repeat this test with lights on and the charger plugged in before drawing conclusions about tracking.

### Test 4 repeat: laptop fixed (charger on, OneDrive paused, VLC closed)
File: `benchmarks/imou_multi3.jsonl`

| | Before (runs 1-2 and multi2) | After (multi3) |
|---|---|---|
| Speed | 1.7-3.1 fps | **12.2 fps** |
| Processing per frame | 105-151 ms | **54 ms** |

- **2 people counted correctly** while both were in view (310 of 489 frames).
- **Only 2 IDs for the whole 40 s,** so there were no ID mix-ups. The far person (about 5-7% of frame) dropped out once for about 3 s at 10-13 s and came back with the same ID.
- The near person's gestures (thumb up, victory, open palm, fist, pointing up) were all picked up as events.
- Not covered in this run: swapping sides and leaving at full speed. Run 1 showed the swap working even at 1.7 fps.

**Key finding:** the slow runs were caused by the laptop, not the camera: battery power, OneDrive uploading in the background, and VLC still playing the stream.
On the robot, the Pi must run vision on mains or full power with no heavy background jobs, and only one program should read the camera stream.
