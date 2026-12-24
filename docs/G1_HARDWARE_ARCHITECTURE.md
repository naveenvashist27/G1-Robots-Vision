# G1 Hardware Architecture: which board does what (draft v1, 24 Dec 2026)

Author: Vision (Naveen Vashist). This is the common-research part of the 16 Dec brief. Voice (Karan) and AI (Tarun) should correct or add to it.

Status of the facts: board and protocol specs are general datasheet knowledge, not measured by us. The only measured numbers are the vision ones from our laptop (see `TEST_GUIDE.md`). No Pi, ESP32 or Pico has been run yet. Rows marked "to confirm" need Karan or Tarun.

## 1. The boards

| | Raspberry Pi 4 (8 GB) | ESP32-S3 | Raspberry Pi Pico 2 W | Arduino Uno R3 |
|---|---|---|---|---|
| Type | Small Linux computer | Wi-Fi/Bluetooth microcontroller | Wi-Fi/Bluetooth microcontroller | Basic microcontroller |
| Processor | 4 cores, 1.5 GHz (Cortex-A72) | 2 cores, 240 MHz (Xtensa LX7) | 2 cores, 150 MHz (RP2350) | 1 core, 16 MHz (ATmega328P) |
| Memory | 8 GB RAM | 512 KB SRAM, plus 8 MB PSRAM on boards that have it | 520 KB SRAM | 2 KB SRAM |
| Runs | Linux, Python, YOLO, MediaPipe, ONNX | Firmware in C/C++ (ESP-IDF); small AI models (ESP-DL) | Firmware (C/C++ or MicroPython) | Firmware (Arduino C++) |
| Wireless | Wi-Fi (2.4 and 5 GHz), Bluetooth 5 | Wi-Fi 2.4 GHz, Bluetooth LE 5 | Wi-Fi 2.4 GHz, Bluetooth | None |
| Camera | CSI port (Pi Camera) and USB | DVP camera pins (OV2640) | No practical camera support | No |
| Microphone / speaker | USB or I2S audio | I2S (mic and amplifier) | I2S through PIO | No |
| Good at | Vision, speech, AI glue, storing data | Cheap "eye", wake word, low power, always-on tasks | Sensors, motor and servo control, timing | Simple motor, servo and sensor control |
| Cannot do | Hard real-time control (Linux timing is not exact) | YOLO-class models, large speech models | Any AI beyond tiny models | Anything with networking or audio |
| Price (INR, see COST_INR.md) | about 15,700 to 23,500 | board with camera about 1,500 to 5,000 | about 600 to 900 | about 250 to 2,500 |

Our own evidence for the Pi and ESP32-S3 split: on the laptop, YOLO11n + MediaPipe takes about 350 to 450 MB RAM and 50 to 70 ms per frame. That is far beyond the ESP32-S3's 512 KB SRAM plus 8 MB PSRAM, so only the Pi can run our combined node. The ESP32-S3 can run Espressif's own small face, pedestrian and gesture models (builds ready in `docs/ESP32_SETUP.md`, not flashed yet).

**USB pendrive and external storage:** only the Pi uses these well. Use them for logs, recordings, model files and a safe copy of the code. An SD card is fine to boot from but wears out with constant writes; a USB drive (ideally an SSD) lasts longer for recordings. The ESP32-S3 can read an SD card over SPI or SDMMC and has USB, but it is for small files only. Not tested by us.

## 2. How they talk

| Link | Speed class | Range / wires | Best use in G1 | Notes |
|---|---|---|---|---|
| Wi-Fi | high | room | Boards to Pi on the same network; MQTT; video from ESP32 to Pi | A local router or the Pi's own hotspot works with **no internet**. Fully switching the Wi-Fi radio off removes this link. |
| Bluetooth | low to medium | a few metres | Phone control, headset, setup | Not needed for the core demo. |
| UART (serial) | low to medium | 3 wires, short | Pi to Pico / Arduino / ESP32 commands and results | Wired, so it still works when Wi-Fi is down. Simple and robust. Voltage: Pi, ESP32 and Pico use 3.3 V, the Uno uses 5 V, so use a level shifter. |
| I2C | low | 2 wires, short, shared bus | Sensors (distance sensor VL53L1X, IMU) | Many sensors on one bus; keep wires short. |
| SPI | high | 4+ wires, short | Displays, SD cards, fast sensors, camera links | One chip-select wire per device. |
| USB | high | cable | Pi to ESP32 or Pico (appears as a serial port), webcam, microphone, storage | Also powers the board. |
| MQTT | message system over Wi-Fi | LAN | Publish/subscribe messages between all boards (for example `g1/vision`, `g1/audio`, `g1/cmd`) | Needs a broker (Mosquitto) on the Pi. Works on a local network without internet. |

Our vision node already sends `g1.vision.v1` JSON over stdout, a file or UDP (`docs/VISION_JSON_FOR_VOICE_AND_AI.md`). Putting the same line on MQTT is a small change, and the answer on which transport to use is still waiting from Karan and Tarun.

## 3. Proposed split (recommended, not yet built)

```
                       +------------------------------+
   Camera (CSI/USB) -> |   Raspberry Pi 4 (8 GB)      | <- Microphone (USB/I2S)
                       |  vision node, speech, AI glue |
   Cloud AI (Wi-Fi) <- |  MQTT broker, command checker | -> Speaker (USB/I2S)
                       +--+------------+-----------+--+
                  UART/USB|   Wi-Fi/MQTT|           |USB
                          v             v           v
               Pico 2 W / Arduino   ESP32-S3     USB storage
               (motors, servos,     (camera eye,  (logs, models,
                distance sensors)    wake trigger) recordings)
```

| Job | Device | Why |
|---|---|---|
| Camera, person/face/gesture/object detection, scene sentence | Pi 4 | Our node needs a computer-class board (laptop numbers; Pi not measured) |
| Speech to text, text to speech, wake word | Pi 4 (Karan to confirm) | Whisper.cpp, Piper, openWakeWord are Linux programs |
| Talking to the cloud AI, deciding what to do | Pi 4 (Tarun to confirm) | Needs Wi-Fi and Python |
| "Someone is here" early trigger | ESP32-S3 camera (optional) | Cheap, low power; wakes the Pi. Experiment pending hardware |
| Distance and obstacles | Distance sensor (VL53L1X or ultrasonic) on Pico or Arduino | Our tests showed camera box size and Depth Anything are not reliable for distance |
| Motors, servos, approved commands | Pico 2 W or Arduino over UART | Exact timing; the Pi sends a command, the microcontroller executes it |
| Safety: only approved commands run | Pi checks a whitelist before sending to the microcontroller | Required by the brief ("execute approved commands") |

## 4. What happens when Wi-Fi is disconnected

"Wi-Fi disconnected" can mean two things; the demo should say which.
- **Internet lost, local network still on:** all boards still talk over local Wi-Fi/MQTT. Only cloud features stop.
- **Wi-Fi radio fully off:** board-to-board links must be wired (UART or USB). The local features below still work if the vision, voice and command programs all run on the Pi.

| Capability | With Wi-Fi off | Evidence |
|---|---|---|
| Camera feed | Works | Measured |
| Person detection and tracking, IDs | Works | Measured offline, 15.1 FPS, 52 ms, 353 MB (23 Dec, laptop) |
| Face detection | Works | Measured offline |
| Gestures (thumb up, open palm, fist, victory, pointing up) | Works | Measured offline |
| Objects (80 classes) and obstacle zones | Works | Measured offline |
| Scene sentence ("1 person in the centre, close") | Works | Measured offline |
| Small local vision model (SmolVLM) | Works, weak and slow (2 to 5 s) | Measured offline on laptop |
| Depth Anything | Works, slow (about 3 FPS on laptop) | Measured offline |
| Free questions about the scene ("what is he wearing?") | **Stops** (needs a cloud model) | Literature, not measured by us |
| Wake word | Works (to confirm) | Karan: openWakeWord / ESP-SR run locally |
| Speech to text | Works with Whisper.cpp (to confirm); cloud STT stops | Karan to confirm |
| Text to speech | Works with Piper (to confirm); cloud TTS stops | Karan to confirm |
| Intelligent answers from a large AI | **Stops**; a small local model may answer simply (to confirm) | Tarun to confirm |
| Approved commands to motors | Works (local, over UART) | Not built yet |
| MQTT between boards | Works on a local network; stops if the radio is off | General knowledge |

## 5. Open items
- Confirm the audio and AI rows with Karan and Tarun.
- Run the Pi and ESP32-S3 experiments (needs hardware) and replace the "to confirm" and "not measured" marks with numbers.
- Decide the transport for the vision JSON (UDP, MQTT or UART).
- Pico 2 W vs Arduino for motors: either works; Pico is cheaper than an original Uno and has more memory. Not compared in practice.
