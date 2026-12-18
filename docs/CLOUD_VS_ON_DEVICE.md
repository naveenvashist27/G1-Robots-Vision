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

## 6. Open items
- Measure the same programs on the Pi 4 (needs the board); the laptop numbers are an upper bound.
- Optional: measure a real cloud call (upload + response time) from this network, once an API account is available. Until then the cloud latency here is a literature figure, not our measurement.
- Check whether YOLO11n at 320 px is fast enough on the Pi 4, or whether an NCNN export is needed (not tested yet).
- Prices above must be re-checked on the vendor pages before they go into a budget.

## Sources
[Google Cloud Vision pricing](https://cloud.google.com/vision/pricing?hl=hi) | [Amazon Rekognition pricing](https://aws.amazon.com/rekognition/pricing/) | [Rekognition 2021 price change](https://aws.amazon.com/about-aws/whats-new/2021/11/amazon-rekognition-pricing-apis) | [Gemini vision pricing thread](https://discuss.ai.google.dev/t/gemini-vision-api-pricing/68980) | [Vision Systems: edge or cloud](https://www.vision-systems.com/cameras-accessories/article/14286900/vision-processing-at-the-edge-or-in-the-cloud-blerp) | [Roboflow: edge vs cloud inference](https://blog.roboflow.com/edge-vs-cloud-inference/) | [arXiv 2603.18284 (offloading study)](https://arxiv.org/html/2603.18284v1) | [FogROS2](https://arxiv.org/pdf/2205.09778)
