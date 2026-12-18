# G1 Camera Hardware Comparison (draft v1, 18 Dec 2026)

Scope: cameras for Raspberry Pi 4 (8 GB) and ESP32-S3. Author: Vision (Naveen Vashist).
Status: specs and prices are from web sources (links below, checked 18 Dec 2026). Nothing in this file was measured on a Pi or ESP32 yet. Only the laptop webcam numbers are our own measurements. Prices are INR as listed by Indian sellers; they move often, so confirm at checkout.

## 1. Options compared

| | Pi Camera Module 3 (CSI) | USB webcam (Logitech C270 / C920) | ESP32-S3 camera (OV2640 / OV5640, DVP) |
|---|---|---|---|
| Connects to | Pi 4 CSI ribbon port | Pi 4 USB port (or any PC) | ESP32-S3 camera pins (DVP) |
| Sensor | Sony IMX708, 12 MP (4608x2592), autofocus (PDAF), HDR | C270: 720p. C920: 1080p | OV2640 2 MP; OV5640 5 MP (optional autofocus) |
| Lens | Standard 75° diagonal, focus 10 cm to infinity. Wide: 120° diagonal, 5 cm to infinity. NoIR versions are infrared-sensitive | Fixed lens, built in | Small fixed lens, varies by module |
| Software on the board | Picamera2 / libcamera | Normal OpenCV capture (V4L2) | esp32-camera driver, ESP-WHO / ESP-DL for AI |
| Who runs the AI | Pi 4 (YOLO, MediaPipe, OpenCV) | Pi 4 | ESP32-S3 itself (small models only), or stream to the Pi |
| Price in India (INR) | Standard about 2,999 to 3,810; Wide about 3,599 to 5,078; NoIR about 2,700 to 2,919 | C270 about 1,700 to 2,295; C920 about 7,900 to 8,995 | ESP32-CAM (not S3) 199 to 709; XIAO ESP32S3 Sense (OV2640 + mic) about 1,463; LILYGO T-Camera S3 about 4,000 incl. GST; ESP32-S3-EYE about 4,299 to 5,145; OV5640 AF module about 700 to 2,549 |

## 2. Pros and cons

**Pi Camera Module 3 (CSI)**
- Pros: best image quality per rupee for the Pi; autofocus; wide-angle version for obstacle awareness; low latency (direct to the Pi, no USB); uses no USB port; official support and Picamera2 is one of our target repos.
- Cons: Pi only (does not work with the ESP32); ribbon cable length limits where it can be mounted; 12 MP is far more than the AI needs, so it must be run at 640x480 or similar; costs more than a basic USB webcam.

**USB webcam**
- Pros: simplest and cheapest; works the same on a laptop and the Pi, so the code we tested here runs unchanged (we used the laptop's webcam through OpenCV); many models have a built-in microphone (relevant to the voice team).
- Cons: bulkier; uses USB bandwidth and a USB port; image quality and autofocus vary by model; USB webcams have more latency than CSI in general (not measured by us).

**ESP32-S3 camera**
- Pros: cheapest option; low power; can act as a small remote "eye" that sends results or video to the Pi over Wi-Fi/UART; ESP-WHO has ready face and pedestrian detection for ESP32-S3-EYE and Korvo-2 boards.
- Cons: very limited compute (ESP32-S3 has no hardware JPEG codec; it needs PSRAM for most resolutions; Espressif recommends a camera with JPEG output above 1024x720); only small models (face, pedestrian, simple classes) realistically fit; OV2640 images are noisy; generic S3 boards need their own pin map for ESP-WHO (only ESP32-S3-EYE and Korvo-2 are supported out of the box).

## 3. What we measured ourselves (laptop, integrated 640x480 webcam)
- The webcam delivers about 30 FPS. Several of our results are camera-limited at 27 to 29 FPS (MediaPipe, OpenCV SSD), so the camera is not the bottleneck for the lightweight models; the model is.
- For the heavy models the model is the limit, not the camera: YOLO11n 15 FPS at 480 px, Depth Anything 3 to 4 FPS at 252 px.
- These laptop numbers say nothing about CSI vs USB latency. That comparison needs the Pi and both cameras (see section 5).

## 4. Recommendation (provisional, to be confirmed with Pi measurements)
1. **Primary: Pi Camera Module 3 (standard) on the Pi 4**, run at 640x480. Best quality for about INR 3,000 to 3,800, autofocus helps with people at 1 to 3 m, and it is the supported Picamera2 path. Consider the Wide version if G1 needs to see more of the room (120° vs 75° diagonal), at about INR 3,600 to 5,100.
2. **Backup / development: a Logitech C270 (about INR 1,700 to 2,300)**. It runs our existing code with no changes and has been the camera model class used in all our tests.
3. **ESP32-S3 camera: use as an optional low-cost add-on, not the main vision.** Good for a simple "someone is here" trigger (ESP-WHO face/pedestrian) that wakes the Pi, but not for YOLO-class detection.
4. For distance and obstacles, use a dedicated sensor (ultrasonic or time-of-flight). Our tests showed box size and Depth Anything are not reliable for that on this hardware.

## 5. Still to do before this is final (needs the boards)
- Measure Pi 4 FPS, CPU, RAM, temperature with CSI camera vs USB webcam at the same resolution (`experiments/picamera2/demo.py`).
- Measure ESP32-S3 face/pedestrian FPS and latency with ESP-WHO (`experiments/esp-who/README.md`).
- Confirm that a USB webcam can be used directly on the ESP32-S3 (UVC host support). Not verified, so it is not in the table above.
- Re-check prices on the day of purchase.

## Sources (checked 18 Dec 2026)
- Pi Camera Module 3 prices in India: [Robocraze](https://robocraze.com/products/raspberry-pi-camera-module-3), [Indian Hobby Center](https://indianhobbycenter.com/products/official-raspberry-pi-camera-module-3), [Tanotis (SparkFun version)](https://www.tanotis.com/products/sparkfun-raspberry-pi-camera-module-3), [Robocraze Wide](https://robocraze.com/products/raspberry-pi-camera-module-3-wide), [Robocraze NoIR](https://robocraze.com/products/raspberry-pi-camera-module-3-noir), [Ubuy Wide](https://www.ubuy.co.in/product/LV2R9NZPG-camera-module-3-noir-wide)
- Pi Camera Module 3 specs: [Raspberry Pi product page](https://raspberrypi.com/products/camera-module-3), [Raspberry Pi docs](https://www.raspberrypi.com/documentation/accessories/camera-module-3.html), [product brief (SparkFun)](https://cdn.sparkfun.com/assets/c/b/3/a/1/Camera_Module_3_Product_Brief.pdf), [Pimoroni](https://shop.pimoroni.com/en-ca/products/raspberry-pi-camera-module-3)
- Logitech prices: [Smartprix Logitech list](https://www.smartprix.com/computer_webcams/logitech-brand), [Flipkart C920](https://www.flipkart.com/logitech-c920-hd-pro-1080-webcam-built-in-microphone-usb-connectivity/p/itme551b075c4bd1), [IndiaMART Lucknow](https://m.indiamart.com/city/lucknow/logitech-webcam.html)
- ESP32 camera prices: [Robocraze ESP32-CAM](https://robocraze.com/products/esp32-camera-module), [Probots LILYGO T-Camera S3](https://probots.co.in/lilygo-t-camera-s3-esp32-s3-ov2640-pir-oled.html), [XIAO ESP32S3 Sense price history](https://www.cheapestinindia.com/price-history/seeed-studio-xiao-esp32s3-sense-24ghz-wi-fi-ble-50-ov2640-camera-sensor-digital-microphone-battery-charge-supported-rich-interface-iot-embedded-ml--6696d69b3e931378d08acfe0), [Robu ESP32-S3-EYE](https://st.robu.in/product/espressif-esp32-s3-eye-en-development-board), [Electropi ESP32-S3-EYE](https://www.electropi.in/espressif-esp32-s3-eye-development-board), [OV5640 AF module (IndiaMART)](https://m.indiamart.com/proddetail/ov5640-5mp-camera-module-with-af-autofocusing-78mm-length-strip-suitable-for-esp32-cam-ai-thinker-2851950234255.html), [Hubtronics OV5640 board](https://hubtronics.in/ov5640-camera-board-a?tag=camera+board)
- ESP32 camera technical notes: [Espressif DVP camera solution](https://docs.espressif.com/projects/esp-techpedia/en/latest/esp-friends/solution-introduction/camera/dvp-camera-solution.html), [esp32-camera component](https://components.espressif.com/components/espressif/esp32-camera/versions/2.1.0/readme)

Caveats on prices: many are marketplace or reseller listings captured at different dates; the XIAO ESP32S3 Sense price history only runs to Nov 2025; one IndiaMART seller of the LILYGO board has a low rating; the OV5640 price range (700 to 2,549) mixes different module types and interfaces, so check the exact pinout before buying.
