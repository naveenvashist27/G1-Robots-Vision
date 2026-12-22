# Cloud vs On-Device Vision for G1 (draft v1, 18 Dec 2026)

Author: Vision (Naveen Vashist). Our own numbers are laptop CPU measurements, all repeated with the network confirmed off. We did NOT measure any cloud service ourselves (no API account was used). Cloud latency and price figures come from the web sources listed at the end and are marked as such.

## 1. The three designs

| | On-device (offline) | Cloud | Hybrid (recommended) |
|---|---|---|---|
| Where detection runs | On the robot (Pi 4 / ESP32-S3) | Frames sent to a cloud API | Always-on detection on the robot; cloud only for occasional heavy questions |
| Needs internet | No | Yes, for every frame | No for core features; yes only for the extras |
| Per-frame cost | None | Billed per image | None for core; small for occasional cloud calls |
| Privacy | Video stays on the robot | Images leave the robot | Only chosen snapshots leave, and only when allowed |

## 2. What we measured (on-device, laptop CPU, offline runs on 18 Dec)

| Tool | What it does | FPS | Latency per frame | Offline result |
|---|---|---|---|---|
| MediaPipe face + gesture | faces, hand gestures | 27.8 (camera-limited) | 23.7 ms | same as online |
| OpenCV MobileNet-SSD | 20 object classes | 29.0 (camera-limited) | 22.2 ms | same as online |
| YOLO11n + tracking @480 | 80 classes, person IDs, zones | 15.4 | 42.1 ms | same as online |
| Combined node (YOLO + MediaPipe, JSON) @320 | people, IDs, faces, gestures, zones | 11.7 | 56.4 ms | ran with Wi-Fi off, 292 frames |
| Depth Anything V2 Small @252 | relative depth map | 3.0 to 3.8 | 251 to 314 ms | same as online |

Key point: the detection results and the speed were the same with the network off, because every model is a local file and nothing calls the network (network confirmed unreachable at the end of each run). The Pi 4 will be slower than this laptop; that is not measured yet.

## 3. What the cloud offers (from vendor pages and articles, not measured by us)

**Price per image** (check the live pages before budgeting; all in USD):
- Google Cloud Vision: first 1,000 units per feature per month free; then about 2.25 per 1,000 for Object Localization and about 1.50 per 1,000 for Face Detection ([source](https://cloud.google.com/vision/pricing?hl=hi)). Figures came from localized copies of the pricing page, not one dated English page.
- Amazon Rekognition: 1,000 free images per month for 12 months from account creation ([source](https://aws.amazon.com/rekognition/pricing/)). A 2021 announcement listed about 0.001 per image for DetectLabels/DetectFaces ([source](https://aws.amazon.com/about-aws/whats-new/2021/11/amazon-rekognition-pricing-apis)); that is historical and may have changed.
- Gemini API (image understanding, general-purpose vision-language model): billed in tokens, roughly 0.001 per image on one listing, but the sources conflict ([source](https://discuss.ai.google.dev/t/gemini-vision-api-pricing/68980)). It is slower than a detection API but can answer free-form questions about a scene.

**Cost example (my arithmetic, not a quote):** if G1 sent 1 frame per second for 8 hours a day, that is 28,800 images a day, about 864,000 a month. At the Google object-localization rate that is roughly USD 1,900 a month (863,000 billable images x 2.25 / 1000) for ONE feature on ONE robot. At about 0.001 per image it would still be about USD 860 a month. On-device costs nothing per frame.

**Latency:** a vendor article puts a typical cloud inference round trip at 100 to 300 ms and calls it fine for asynchronous work but impractical for real-time robotics ([Vision Systems article](https://www.vision-systems.com/cameras-accessories/article/14286900/vision-processing-at-the-edge-or-in-the-cloud-blerp), vendor claim). A 2026 robotics study reports that even tens of milliseconds of added delay can cut manipulation accuracy by over 10%, and that compressing the video to save bandwidth can cost nearly 20% accuracy ([arXiv 2603.18284](https://arxiv.org/html/2603.18284v1)). Our on-device frames take 22 to 56 ms in total, with no network step.

## 4. Comparison for G1

| Criterion | On-device | Cloud |
|---|---|---|
| Works with Wi-Fi off (the boss's demo requirement) | Yes, proven for all four tools | No |
| Latency | 22 to 56 ms per frame on laptop (Pi 4 not measured) | 100 to 300 ms typical round trip plus upload time |
| Running cost | Zero per frame | Per-image billing; large at video rates |
| Privacy (faces of people near the robot) | Frames never leave the robot | Frames are uploaded |
| Accuracy and breadth | Small models: YOLO11n 80 classes, MediaPipe faces and 7 gestures. Misses small or unusual objects (bottle, phone) at times | Larger models: better at rare objects and free-form scene questions |
| Compute needed on the robot | Heavy for a Pi 4 (YOLO, Depth Anything are slow on CPU) | Light (just the camera and Wi-Fi) |
| Scalability and updates | Models are updated by hand | Vendor improves models without changes on the robot |

## 5. Recommended architecture: hybrid, local first
1. **Always on, local:** person detection and tracking, face detection, gestures, obstacle zones. This is `experiments/combined/vision.py`, which already outputs `g1.vision.v1` JSON and was proven offline. It triggers the "user approaches" and "camera detects the person" steps of the G1 demo with no internet.
2. **On demand, cloud (optional):** when the user asks something like "what is this?", send ONE snapshot plus the local JSON to a vision-language model together with the voice request. Use the answer when online.
3. **Fallback when Wi-Fi is off:** the robot still detects and tracks people, faces, gestures and the nearest large object by zone, and tells the user the detailed scene question needs a connection. This is the offline behavior to show in the final demo.
4. Keep the cloud call under user control: no continuous upload of video, snapshots only for an explicit request.

## 5a. Scene understanding: three ways, measured (22 Dec)

"Scene understanding" here means telling the robot's AI and voice side what is in front of the robot. Three ways, all tested or sourced:

| | A. Rule-based sentence (`scene.py`) | B. Small local vision-language model (SmolVLM-256M) | C. Cloud vision-language model |
|---|---|---|---|
| How | Python rules on YOLO and MediaPipe output | One model reads the whole image and writes text | Same idea, much bigger model on a server |
| Speed, measured on the laptop | Part of the node: 8 to 15 sentences per second | **2 to 5 s per answer**, 4 s model load | Not measured by us (literature: round trip 100 to 300 ms plus the model's own time) |
| RAM | about 200 MB for the whole node | about 1.1 to 1.3 GB peak | none on the robot |
| Works with Wi-Fi off | Yes (tested offline 18 and 19 Dec for the node; scene field offline run pending) | Yes from the local cache (tested with Hugging Face access blocked; Wi-Fi-off run pending) | **No** |
| Can say | counts, left/centre/right, close/near/far, 80 object types, 7 gestures | anything in words: clothes, places, actions | the same, and better, plus free questions |
| Accuracy in our tests | Right on all 3 camera runs by log: empty room, one person "close", two people, chair, gestures. Missed the bottle in your hand (YOLO limit) | **Weak** (see below) | Not tested |
| Makes things up | No: it only reports detections | Yes, it can | Less often, still possible |

SmolVLM on your camera, 4 scenes (photos checked by eye, `benchmarks/vlm/`, not committed):

| Scene | What was in the picture | "Describe what is in front of the camera" | Verdict | "Is a person close?" | Verdict |
|---|---|---|---|---|---|
| 1 | Face and shoulders filling the frame, maroon shirt, a wall picture at the left | "The man is wearing a maroon color shirt." | True but misses nearly everything | "No." | **Wrong** (face fills the frame) |
| 2 | Torso in a green shirt, hand holding a dark water bottle, an office chair in front | "A man is standing behind a table." | Partly: man yes; "table" is the chair; **bottle missed** | "No." | **Wrong** (torso fills the frame) |
| 3 | Leaning back, hands behind head, black shirt, close to the camera, wall painting | "The person in front of the camera is wearing a black shirt." | True but thin | "No." | **Wrong** |
| 4 | Two people (one at a desk with laptop, bottle, phone; one close in the right foreground), chair, wall painting | "...a table with a laptop, a bottle and a few other objects." | Objects right, **both people missed** | "No." | **Wrong** (a person is in the right foreground) |

Also on `bus.jpg`: "two men" (there are 4 people), and "No" to a close person.

**Is the "No" the model or my question?** Re-tested on the same four photos with other questions (22 Dec, `scratchpad`, not saved to the CSV):

| Question | Result on the 4 photos |
|---|---|
| "Is a person in the image? Answer yes or no." | Yes, yes, yes, yes: **all correct** |
| "Is the person large in the image, filling most of it?" | Yes (scene 1, correct), No, No, No (arguable for 2 to 4): not reliable |
| "How many people are in the image?" | "two", "two", "two", "three" for 1, 1, 1, 2 real people. Matches the count only if the wall painting is counted as a person in scenes 1, 3 and 4; scene 2 is simply wrong |

So the model does see that people are present. It fails at **how many and how near**, and my first question was a spatial one it is bad at. Rephrasing fixes "is anyone there" but not counting or distance.

What this means:
- The small model reads clothes and the general setting, but it is **not reliable for "is someone close" or "how many"**, which is what the G1 demo needs. The rule-based sentence got these right.
- It is **not fast enough for every frame** (seconds, not milliseconds) and takes about 1.1 GB.
- Pi 4 (8 GB): memory fits (published figure 0.8 GB), speed is **not measured**; expect it to be several times slower than the laptop and to compete with the vision node for the 4 cores.
- It cannot run on an ESP32-S3 or a Pico 2 W (memory).

**Recommendation (from these tests, one camera, one room, 4 scenes):**
1. Scene understanding for the demo = **A, always on, offline.** It answers "who is there, where, how near, what gesture" correctly and fast.
2. Free-form questions ("what is this?", "what is he wearing?") = **C, cloud, only on request and when online**, with the local JSON sent along (section 5). Not yet measured by us.
3. **B as an offline fallback for free-form questions only**, if sir wants everything offline: it works but is weak. Needs a Pi measurement, and probably a quantised build, before it can be recommended.

## 6. Open items
- Measure the same programs on the Pi 4 (needs the board); the laptop numbers are an upper bound.
- Optional: measure a real cloud call (upload + response time) from this network, once an API account is available. Until then the cloud latency here is a literature figure, not our measurement.
- Check whether YOLO11n at 320 px is fast enough on the Pi 4, or whether an NCNN export is needed (not tested yet).
- Prices above must be re-checked on the vendor pages before they go into a budget.

## Sources
[Google Cloud Vision pricing](https://cloud.google.com/vision/pricing?hl=hi) | [Amazon Rekognition pricing](https://aws.amazon.com/rekognition/pricing/) | [Rekognition 2021 price change](https://aws.amazon.com/about-aws/whats-new/2021/11/amazon-rekognition-pricing-apis) | [Gemini vision pricing thread](https://discuss.ai.google.dev/t/gemini-vision-api-pricing/68980) | [Vision Systems: edge or cloud](https://www.vision-systems.com/cameras-accessories/article/14286900/vision-processing-at-the-edge-or-in-the-cloud-blerp) | [Roboflow: edge vs cloud inference](https://blog.roboflow.com/edge-vs-cloud-inference/) | [arXiv 2603.18284 (offloading study)](https://arxiv.org/html/2603.18284v1) | [FogROS2](https://arxiv.org/pdf/2205.09778)
