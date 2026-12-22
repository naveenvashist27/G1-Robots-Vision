# ESP32-S3 setup: ESP-IDF, ESP-WHO and ESP-DL (Windows)

Status (21 Dec 2026): written, not run. ESP-IDF is not installed on this laptop yet (`idf.py` not found) and no board has been connected. Facts about the repos come from their READMEs in `repos/esp-who` and `repos/esp-dl`. The installer steps in Part 1 come from general knowledge of Espressif's tools, so check them against https://idf.espressif.com when you install.

## What each piece is

| Piece | What it is |
|---|---|
| ESP-IDF | Espressif's official toolchain. Compiler, build tool (`idf.py`), flasher. Needed to build anything for the ESP32. |
| ESP-DL | Library and model zoo that runs neural networks on the chip (face, hand, pedestrian, YOLO11). |
| ESP-WHO | Ready apps built on ESP-DL that add the camera, display and buttons (face recognition, object detect). |

ESP-WHO ships apps that read the camera. ESP-DL examples are smaller. For example `hand_gesture_recognition` decodes a JPEG bundled in the firmware (`gesture.jpg`) and prints the class, so it does NOT read a live camera. Use ESP-WHO for live camera tests.

## Part 1 status: DONE on 21 Dec 2026 (took several tries, see "What went wrong")
Installed with the Espressif installer (`winget install Espressif.EIM-CLI`, then `eim install -i v5.5.5 -t esp32s3 -p C:\esp -n true -a true`).
- Use **ESP-IDF v5.5.5**, not v5.5. The plain v5.5 is IDF 5.5.0, which has no ESP32-S3 camera support (`SOC_LCDCAM_CAM_SUPPORTED`), so the ESP-WHO camera example does not compile on it.
- ESP-IDF source: `C:\esp\v5.5.5\esp-idf`. Tools, compilers and Python env: `C:\Espressif` (about 14 GB with both IDF versions and the download cache in `C:\Espressif\dist`; the v5.5.0 install can be deleted).
- Target installed: esp32s3 only.
- Activate in any new PowerShell window:
  ```
  . C:\Espressif\tools\Microsoft.v5.5.5.PowerShell_profile.ps1
  ```

### What went wrong (so it is not repeated)
1. **Compilers half unpacked.** The installer's fast unzip failed ("ZipArchive decompression failed") and its PowerShell fallback left folders such as `include` and `libexec` as 0-byte files, so builds failed with "cannot execute cc1". `--version` still worked, so it looked fine. Check with a real build, or look for `cc1.exe` under `libexec`. Fix used: delete the tool folder and run `Expand-Archive` on the zip in `C:\Espressif\dist`. The v5.5.5 install did not have this problem.
2. **Wrong board package version.** ESP-WHO's tool ignores the example's shipped `dependencies.lock.*` and picks the newest components. That broke the build twice (button names, then a renamed ESP-DL header).

### Build that worked: ESP-WHO `human_face_recognition`, ESP32-S3-EYE (21 Dec 2026)
Result: `Project build complete`, `human_face_recognition.bin` is 4,316,800 bytes (0x41de80), 40% of the app partition free. Built only, not flashed (no board yet).

Steps, in a copy of `repos/esp-who` at `C:\esp\work\esp-who`:
```
. C:\Espressif\tools\Microsoft.v5.5.5.PowerShell_profile.ps1
$Env:IDF_EXTRA_ACTIONS_PATH="C:\esp\work\esp-who\tools"
cd C:\esp\work\esp-who\examples\human_face_recognition
```
Before the next step, put this in `main\idf_component.yml` (versions from the example's shipped lock):
```
dependencies:
  esp32_s3_eye:
    version: '6.0.0'
  espressif/esp-dl:
    version: '3.3.8'
```
```
idf.py -DSDKCONFIG_DEFAULTS="sdkconfig.bsp.esp32_s3_eye" set-target "esp32s3"
idf.py build
```
Solver then picks esp_video 2.0.1, human_face_detect 0.5.0, human_face_recognition 0.3.3. Other examples may need the same kind of pins; compare with their `dependencies.lock.*` file.

The steps below are what the manual route looks like, kept for reference.

## Part 1 (reference): Install ESP-IDF (about 30 to 45 min, needs internet)

1. Version: use ESP-IDF **v5.5.5** (see Part 1 status; plain v5.5 does not work for the camera example). ESP-WHO supports v5.4, v5.5, v6.0 and v6.1 (its README table). ESP-DL needs v5.4 or above. Do not use v5.3 or older.
2. Download the ESP-IDF installer for Windows from https://dl.espressif.com (or the "ESP-IDF Installation Manager" from https://idf.espressif.com) and choose v5.5.5.
3. Install into a SHORT path with no spaces, for example `C:\esp`. Long Windows paths break builds.
4. The installer also installs Python, Git (if missing), the compilers and the USB driver option. Say yes to the driver.
5. Open the shortcut "ESP-IDF 5.5 PowerShell" it creates. Check:
   ```
   idf.py --version
   ```
   Pass: it prints `ESP-IDF v5.5.5`.
6. Free disk: this laptop has about 117 GB free on C:, which is plenty (ESP-IDF plus tools is a few GB).

## Part 2: Work from a short path, not OneDrive

Our repo is under `OneDrive\Desktop`. The path is long and OneDrive syncs build files, which can slow or break the build. Copy the example you want to build to a short folder:

```
mkdir C:\esp\work
Copy-Item -Recurse <project>\repos\esp-who C:\esp\work\esp-who
```

Use the copy for building. Keep `repos/` read-only as a reference.

## Part 3: Build order (one at a time)

Do them in this order. Record each in TEST_GUIDE.md before the next.

### Test A: ESP-WHO `human_face_recognition` (live camera)
Built successfully on 21 Dec for the ESP32-S3-EYE (not flashed). Apply the two version pins from "Build that worked" above before `set-target`. Target boards in the example: ESP32-S3-EYE, ESP32-S3-Korvo-2, ESP32-P4 Function EV Board. Ask which board we are getting. If it is a different ESP32-S3 camera board, the example may need a board change.

```
$Env:IDF_EXTRA_ACTIONS_PATH="C:\esp\work\esp-who\tools"
cd C:\esp\work\esp-who\examples\human_face_recognition
idf.py -DSDKCONFIG_DEFAULTS="sdkconfig.bsp.esp32_s3_eye" set-target "esp32s3"
idf.py build
idf.py -p COMx flash monitor
```
Replace `esp32_s3_eye` with `esp32_s3_korvo_2` for Korvo-2. Replace `COMx` with the port shown in Device Manager under "Ports". Take only these commands from the ESP-WHO README Quick Start.

### Test B: ESP-WHO `object_detect` (face, pedestrian, cat, dog)
Built successfully on 21 Dec for the ESP32-S3-EYE with `pedestrian_detect` (not flashed). Result: `object_detect.bin` is 2,831,664 bytes (0x2b3530), 65% of the app partition free.

Pins needed in `main\idf_component.yml` of the working copy (same as Test A, plus the model; values from the example's shipped lock `dependencies.lock.esp32_s3_eye_noglib.pedestrian_detect`):
```
dependencies:
  esp32_s3_eye_noglib:
    version: '6.0.0'
  espressif/esp-dl:
    version: '3.3.8'
  pedestrian_detect:
    version: '0.3.2'
```
Without them the solver picks ESP-DL 3.3.17 and pedestrian_detect 0.3.4.
```
cd C:\esp\work\esp-who\examples\object_detect
idf.py -DSDKCONFIG_DEFAULTS="sdkconfig.bsp.esp32_s3_eye_noglib" -DDETECT_MODEL=pedestrian_detect set-target "esp32s3"
idf.py build
```
For the face case use `-DDETECT_MODEL=human_face_detect` (its lock file is `dependencies.lock.esp32_s3_eye_noglib.human_face_detect`; read the model version from it).

### Test C: ESP-DL `hand_gesture_recognition` (static image only)
Built successfully on 21 Dec for esp32s3 (not flashed). Result: `hand_gesture_recognition.bin` is 2,403,968 bytes (0x24ae80), 66% of the app partition free.
Folder: `repos/esp-dl/examples/hand_gesture_recognition`. Chips: ESP32-S3, S31, P4. It prints the gesture class and score for the bundled picture. Gestures: one, two, three, four, five, like, ok, no_gesture, call, dislike (MediaPipe's set differs). Use it for timing and accuracy on a fixed image, not for a live demo.

### Test D: ESP-DL `yolo11_detect` (static image only)
Built successfully on 21 Dec for esp32s3 (not flashed). Result: `yolo11_detect.bin` is 3,987,696 bytes (0x3cd8f0), 51% of the app partition free.
It runs YOLO11n (`coco_detect` model) on the bundled `bus.jpg` and prints category, score and box per detection. Per its README the expected log shows 3 persons and a bus. Not a live camera demo.

### How Tests C and D were built (no version pins needed)
These two use the local ESP-DL source, so they need no pins. Copy the whole `repos/esp-dl` folder, not just the example, because the models load from `../../../models/`:
```
robocopy repos\esp-dl C:\esp\work\esp-dl /E /XD .git
. C:\Espressif\tools\Microsoft.v5.5.5.PowerShell_profile.ps1
cd C:\esp\work\esp-dl\examples\hand_gesture_recognition   # or yolo11_detect
idf.py set-target esp32s3
idf.py build
```
Resolved versions: ESP-DL 3.3.17 (local), board package esp32_s3_eye_noglib 6.0.0, esp_video 2.0.1.

## What to record for each test (same as the laptop tests)

| Item | How |
|---|---|
| FPS | The ESP-WHO apps print timing in the monitor. Note the exact log line used. |
| RAM | Free heap and PSRAM from the monitor log or `esp_get_free_heap_size()`. |
| Latency per frame | ms per detection from the log. |
| Works with Wi-Fi off | Run with no Wi-Fi set up. These examples do not need it, but confirm. |
| What was detected | Your own face, a second person, a photo of a face (false positives). |
| Board, ESP-IDF version, example name, model name | Needed so the result can be repeated. |

Compare against the laptop rows: MediaPipe face 28 FPS (3 ms), combined node 5 to 11 FPS.

## Checklist before the board arrives
- [x] ESP-IDF v5.5.5 installed, `idf.py --version` works
- [ ] Short working folder `C:\esp\work` created, repos copied there
- [ ] USB driver installed, board shows up as a COM port
- [ ] Board name confirmed (S3-EYE, Korvo-2 or other)
- [x] First build of Test A completes with no error (done 21 Dec, not flashed)

## Risks
- The examples target specific boards. A generic ESP32-S3 camera board needs its own pin settings, which is extra work.
- The first build downloads components from the internet, so do it online, then offline runs are fine.
- One search result said the ESP32-S3-EYE is end-of-life. Check it can still be bought in India before picking it.
- No ESP32 numbers exist yet. Do not quote any until measured.
