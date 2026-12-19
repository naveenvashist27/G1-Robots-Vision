# Repo survey for G1 vision integration (19 Dec 2026)

Status: first pass from web search results only. I read search summaries and
repo descriptions. I did not clone, build or run any of these. Anything marked
"unverified" needs a real look at the repo before we rely on it.

Assumption: "G1" means the Unitree G1 humanoid. Confirm with the team lead.

## Short list

| Repo | What it is | Why it matters to us | Verdict |
|---|---|---|---|
| [78/xiaozhi-esp32](https://github.com/78/xiaozhi-esp32) | MIT-licensed ESP32 voice chatbot firmware (ESP32-C3, S3, P4). Has a camera class (esp_camera, OV2640/GC0308/OV3660 sensors) exposed to the AI through an MCP server. | Closest match to the ESP32-S3 camera experiment, and it overlaps Karan's voice work. | Study first |
| [espressif/esp-who](https://github.com/espressif/esp-who) and ESP-DL | Espressif image-processing platform: face detection, face recognition, pedestrian detection, QR codes. Master branch targets ESP32-S3 and ESP32-P4. | Our planned on-chip detector for the ESP32-S3. Face detection returns a score, box and landmarks. | Use for ESP32 |
| [unitreerobotics](https://github.com/unitreerobotics) (`unitree_sdk2_python`, `xr_teleoperate`, `unitree_IL_lerobot`) | Official SDK (DDS) and G1 projects. | How our vision output would reach the robot, and what the robot's own camera exposes. | Read the SDK camera examples |
| [LeRobot G1 integration](https://huggingface.co/docs/lerobot/en/unitree_g1) | Hugging Face G1 support. Streams the head camera over ZMQ from the robot to a workstation. | A tested pattern for getting G1 camera frames off the robot. | Reference only |
| [nkasmanoff/pi-card](https://github.com/nkasmanoff/pi-card) | Raspberry Pi 5 assistant with mic, speaker and camera, running a vision-language model locally. | Evidence of a camera-plus-voice pipeline on a Pi. | Reference only |
| [Picovoice LLM voice agent recipe](https://picovoice.ai/cookbook/llm-voice-ai-agent-assistant/) | Local wake word, speech-to-text, LLM and text-to-speech on Pi 4 and 5. | Karan's side. Shows how a local voice stack is wired. | Pass to Karan |

## Findings

### Xiaozhi (78/xiaozhi-esp32)
- Camera support exists in firmware, through Espressif's `esp_camera` driver for parallel (DVP) sensors. Release notes mention OV2640 and OV3660 support and a mirrored-image fix for one board.
- The camera is exposed to the model as an MCP tool, so the model can ask for a photo.
- Third-party guides run it on a DFRobot ESP32-S3 AI camera board.
- Camera support depends on the board config. Check the board's folder in the repo before assuming a camera works.
- Unverified: how heavy the firmware is next to our own detection code, and whether it can run a detector on the chip.
- Idea, not tested: expose our `g1.vision.v1` output as a similar MCP-style tool, so the voice side can ask "who is in front of the robot".

### ESP-WHO / ESP-DL
- Supports ESP32-S3 (S3-EYE, Korvo-2) and ESP32-P4. Works with ESP-IDF 5.4 to 6.1.
- The original ESP32 and ESP32-S2 are on an old branch (release/v1.1.0).
- One index says the ESP32-S3-EYE is end-of-life. Pick the board with that in mind.
- Fits the plan: face detection and simple detection on the chip, heavier tracking and gestures on the Pi or laptop.
- Unverified: real FPS and RAM on our ESP32-S3 board. Nothing has been measured on an ESP32 yet.

### Unitree G1 side
- Per search results, the G1 EDU carries a RealSense D435i depth camera and a Livox MID-360 lidar. Unverified for our unit.
- `unitree_sdk2_python` talks to the robot over DDS. Its README lists camera features, but I did not see the camera API.
- If the G1 already has a depth camera, that changes the distance question. Box size is not a reliable distance, and a real depth sensor may remove the need for Depth Anything on the robot.

## Open questions for the team lead
1. Is our robot the Unitree G1, and which variant (EDU or not)?
2. Does it have its own depth camera we can read, or must we add a camera?
3. Should vision run on the robot's computer, a Pi, or an ESP32?

## Next
- Read the Xiaozhi camera code and one board config (about 30 minutes).
- Read the SDK camera example.
- Add the answers above to the final recommendation.
