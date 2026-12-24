# G1 Vision Hardware Cost in INR (draft v1, 24 Dec 2026)

Author: Vision (Naveen Vashist). Prices are from Indian seller pages found by web search on 24 Dec 2026, shown as a low to high range including GST where the page said so. Listings change daily and some are stale or sold out, so confirm at checkout. Camera prices are from `docs/CAMERA_COMPARISON.md` (checked 18 Dec).

## 1. Price ranges

| Item | Low | High | Notes | Sources |
|---|---|---|---|---|
| Raspberry Pi 4 Model B, 8 GB | 15,700 | 23,500 | Most listings 15,700 to 23,500; one 8,142 listing ignored as an outlier | [Silverline](https://www.silverlineelectronics.in/products/raspberry-pi-4-model-b-8gb-silverline-india), [E2U](https://e2u.in/products/raspberry-pi-4-model-b-8gb-ram), [Robocraze](https://robocraze.com/products/raspberry-pi-4-model-b-8-gb-ram), [Probots](https://probots.co.in/raspberry-pi-4-model-b-with-8-gb-ram.html), [Amazon.in](https://www.amazon.in/Raspberry-Pi-RPI4-MODBP-8GB-Model-8GB/dp/B09TTKT94J) |
| Official Pi 4 power supply 5.1 V 3 A | 715 | 900 | Use an official or good 3 A supply; a weak one causes Pi crashes | [Hubtronics](https://hubtronics.in/official-raspberry-pi-4-usb-c-power-supply), [Rarecomponents](https://rarecomponents.com/store/official-raspberry-pi-4-usb-c-power-supply), [Amazon.in](https://www.amazon.in/Raspberry-Pi-15-3W-USB-C-Supply/dp/B07XY8F3P7) |
| microSD 32 GB (SanDisk Ultra) | 1,500 | 2,500 | Wide spread; a 700 listing looked wrong. Buy from a trusted seller (fake cards exist) | [Rajiv Electronics](https://rajivelectronics.com/product/sandisk-32gb-micro-sd-class-10-memory-card), [Amazon.in](https://www.amazon.in/SanDisk-Ultra-microSD-UHS-I-120MB/dp/B0BP11M1NZ), [Tanotis](https://www.tanotis.com/products/sandisk-32gb-ultra-uhs-i-microsdhc-memory-card) |
| Pi Camera Module 3 (standard) | 3,000 | 3,800 | Primary camera | `docs/CAMERA_COMPARISON.md` |
| Logitech C270 USB webcam | 1,700 | 2,300 | Backup, same camera class as our tests | `docs/CAMERA_COMPARISON.md` |
| ESP32-S3 board with OV2640 + 8 MB PSRAM: XIAO ESP32S3 Sense | 1,463 | 1,463 | One price, history only to Nov 2025; also has a microphone | `docs/CAMERA_COMPARISON.md` |
| ESP32-S3-EYE (OV2640, 8 MB PSRAM) | 4,300 | 5,100 | Supported by ESP-WHO out of the box, so easiest for the experiment | `docs/CAMERA_COMPARISON.md` |
| ESP32-S3-DevKitC-1 N16R8 (no camera) | 740 | 1,500 | 16 MB flash, 8 MB PSRAM; needs a separate camera module | [Mechatron Lab](https://mechatronlab.com/product/esp32-s3-devkit-n16r8), [Amazon.in (Anu Electronics)](https://www.amazon.in/Electronics-ESP32-S3-DevKitC-1-N16R8-Development-Bluetooth-Dual-Core/dp/B0H5DJDY4S) |
| Raspberry Pi Pico 2 W | 595 | 900 | Optional, for motors and sensors | [Silverline](https://www.silverlineelectronics.in/products/raspberry-pi-pico2w-silverline-india), [Indian Hobby Center](https://www.indianhobbycenter.com/products/raspberry-pi-pico-2-w) |
| Arduino Uno R3 | 250 (clone) | 2,500 (original) | Original about 1,860 to 2,500; clones about 250 to 400 | [Robocraze](https://robocraze.com/products/arduino-uno-original), [Robu clone](https://robu.in/product/arduino-uno-r3/) |
| VL53L1X time-of-flight distance sensor | 400 | 1,000 | Up to about 4 m; I2C. Some listings sold out | [KTRON](https://www.ktron.in/product/vl53l1x-laser-ranging-module-tof/), [Makestore](https://www.makestore.in/product/vl53l1x-time-of-flight-tof-distance-sensor-module/), [Amazon.in](https://www.amazon.in/VL53L1X-Flight-Ranging-Sensor-Module/dp/B0G151W5QD) |
| HC-SR04 ultrasonic sensor | 70 | 105 | Cheap alternative, less precise | [Robu](https://robu.in/product/hc-sr04-ultrasonic-range-finder/), [Robocraze](https://robocraze.com/products/hc-sr-04-ultrasonic-sensor) |

## 2. Recommended vision build (my arithmetic from the table above)

| Part | Low | High |
|---|---|---|
| Raspberry Pi 4 (8 GB) | 15,700 | 23,500 |
| Power supply | 715 | 900 |
| microSD 32 GB | 1,500 | 2,500 |
| Pi Camera Module 3 | 3,000 | 3,800 |
| ESP32-S3 camera board (XIAO ESP32S3 Sense) | 1,463 | 1,463 |
| VL53L1X distance sensor | 400 | 1,000 |
| HC-SR04 ultrasonic sensor | 70 | 105 |
| **Total** | **22,848** | **33,268** |

Optional, not in the total: Pico 2 W (595 to 900) for motors and sensors; ESP32-S3-EYE instead of XIAO (add about 2,800 to 3,600); USB storage (not priced). The voice team's microphone and speaker costs are not included.

## 3. Cheaper and bigger variants
- **Cheapest vision-only test:** Pi 4 + supply + SD + C270 = about 19,615 to 29,200 (same Pi, supply and SD ranges, C270 instead of the Pi camera).
- **ESP32-only trigger (no Pi):** about 1,500 to 5,100, but it can only do small face or person detection, not YOLO, tracking or the scene sentence.

## 4. Caveats
- Search-result prices, not quotes. Several listings were out of stock or dated; check each page.
- The Pi 4 is the dominant cost and varies by about 8,000 between sellers.
- The ESP32 boards should match the request already sent to sir (OV2640, 8 MB PSRAM). XIAO ESP32S3 Sense and ESP32-S3-EYE both fit; the EYE is the safer pick for ESP-WHO.
