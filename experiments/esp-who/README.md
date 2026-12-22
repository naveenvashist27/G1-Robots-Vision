# ESP-WHO / ESP-DL experiment plan (needs ESP32-S3 board with camera; needs ESP-IDF)
Repos: `repos/esp-who` (apps) and `repos/esp-dl` (inference library). Both are C on ESP-IDF, not Python.
Supported boards in the repo: ESP32-S3-EYE, ESP32-S3-Korvo-2 (ESP32-P4 also). A generic ESP32-S3 + OV2640/OV5640 needs a custom BSP pin map.

## Plan (in order)
1. Install ESP-IDF (version pinned in `repos/esp-who/README.md`), `idf.py set-target esp32s3`.
2. `repos/esp-who/examples/object_detect` with `human_face_detect`, then `pedestrian_detect`. Flash, monitor, record FPS/latency from the serial log.
3. `repos/esp-dl/examples/hand_detect` / `hand_gesture_recognition` and `yolo11_detect` (check it fits S3 PSRAM).
4. Send results to the Pi over UART or MQTT as the same JSON shape as `experiments/combined/vision.py` (persons/faces only).
5. Record per run: model, input size, FPS, latency ms, free heap/PSRAM, current draw if measurable.

## Questions the report must answer
- Can the S3 do person detection at useful FPS, or should it only stream JPEG to the Pi (MJPEG over Wi-Fi)?
- Face detect on S3 (ESP-WHO) vs MediaPipe on Pi 4: speed, accuracy, power.

## Status 21 Dec 2026
- Steps 1 to 3 of the plan are done up to the build: ESP-IDF v5.5.5 installed and the examples `human_face_recognition`, `object_detect` (pedestrian), `hand_gesture_recognition` and `yolo11_detect` all build for esp32s3. NOT flashed, so step 2 and 3 results (FPS, latency, heap) are still to do.
- Note: the plan says ESP-IDF "pinned in the README". Plain v5.5 does not work for the camera example; use v5.5.5 and pin component versions. See `docs/ESP32_SETUP.md`.
- Note: the ESP-DL `hand_gesture_recognition` and `yolo11_detect` examples run on one bundled picture, not a live camera.
