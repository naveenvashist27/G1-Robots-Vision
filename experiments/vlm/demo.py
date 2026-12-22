"""Small vision-language model (VLM) ONLY: scene understanding level 4 = a free description of the picture.
Model: SmolVLM-256M-Instruct (Hugging Face, Apache-2.0), run on the CPU with transformers.

usage: demo.py [--image FILE ...] [--camera 0] [--split] [--max-new-tokens 80] [--offline]
  demo.py --image ..\\..\\repos\\ultralytics\\ultralytics\\assets\\bus.jpg     still image, no camera
  demo.py                     camera: a preview opens, press SPACE to capture a scene, q to quit
  demo.py --offline           same, but Hugging Face network access is blocked (HF_HUB_OFFLINE=1):
                              proves the model runs from the local cache. Run it with Wi-Fi off too.

The first run downloads the model (about 0.5 GB) into the Hugging Face cache; later runs are local.
Each image gets the same two questions. For every answer it records: seconds, new tokens, tokens/s,
process RAM, and the answer text, in benchmarks/vlm.csv. Camera captures are saved in benchmarks/vlm/
so the answer can be checked against the picture.
--split turns on SmolVLM's image tiling (more detail, many more image tokens, slower). Default off."""
import argparse, csv, os, sys, time
ap = argparse.ArgumentParser()
ap.add_argument("--image", nargs="*"); ap.add_argument("--camera", type=int, default=0)
ap.add_argument("--model", default="HuggingFaceTB/SmolVLM-256M-Instruct")
ap.add_argument("--max-new-tokens", type=int, default=80); ap.add_argument("--split", action="store_true")
ap.add_argument("--offline", action="store_true")
a = ap.parse_args()
if a.offline: os.environ["HF_HUB_OFFLINE"] = "1"    # must be set before transformers is imported

import cv2, psutil, torch
from PIL import Image
from transformers import AutoModelForImageTextToText, AutoProcessor

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_CSV = os.path.join(HERE, "..", "..", "benchmarks", "vlm.csv")
SHOTS = os.path.join(HERE, "..", "..", "benchmarks", "vlm")
QUESTIONS = ["Describe what is in front of the camera in one or two sentences.",
             "Is there a person close to the camera? Answer yes or no, then say where they are."]
proc = psutil.Process()

def ram_mb():
    mi = proc.memory_info()
    return round(mi.rss / 1e6), round(getattr(mi, "peak_wset", mi.rss) / 1e6)   # now, peak (Windows)

t = time.perf_counter()
processor = AutoProcessor.from_pretrained(a.model, do_image_splitting=a.split)
model = AutoModelForImageTextToText.from_pretrained(a.model, dtype=torch.float32).eval()
LOAD_S = round(time.perf_counter() - t, 1)
print(f"model loaded in {LOAD_S} s, RAM now/peak {ram_mb()} MB, threads {torch.get_num_threads()}, offline={a.offline}")

def ask(img, q):
    msgs = [{"role": "user", "content": [{"type": "image"}, {"type": "text", "text": q}]}]
    prompt = processor.apply_chat_template(msgs, add_generation_prompt=True)
    inputs = processor(text=prompt, images=[img], return_tensors="pt")
    t0 = time.perf_counter()
    with torch.inference_mode():
        out = model.generate(**inputs, max_new_tokens=a.max_new_tokens, do_sample=False)
    dt = time.perf_counter() - t0
    new = out[0, inputs["input_ids"].shape[1]:]
    text = processor.decode(new, skip_special_tokens=True).strip()
    return text, dt, len(new), inputs["input_ids"].shape[1]

def run(img, name):
    for q in QUESTIONS:
        text, dt, ntok, nin = ask(img, q)
        now, peak = ram_mb()
        row = dict(time=time.strftime("%Y-%m-%d %H:%M:%S"), model=a.model.split("/")[-1], split=a.split,
                   offline=a.offline, image=name, question=q, input_tokens=nin, new_tokens=ntok,
                   seconds=round(dt, 2), tokens_per_s=round(ntok / dt, 1), load_s=LOAD_S,
                   ram_mb=now, ram_peak_mb=peak, answer=text)
        new_file = not os.path.exists(OUT_CSV)
        with open(OUT_CSV, "a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=row.keys())
            if new_file: w.writeheader()
            w.writerow(row)
        print(f"\nQ: {q}\nA: {text}\n   {dt:.1f} s, {ntok} new tokens ({ntok / dt:.1f}/s), {nin} input tokens, RAM {now} MB (peak {peak})")

if a.image:
    for p in a.image:
        run(Image.open(p).convert("RGB"), os.path.basename(p))
else:
    os.makedirs(SHOTS, exist_ok=True)
    cam = cv2.VideoCapture(a.camera)
    cv2.namedWindow("vlm", cv2.WINDOW_NORMAL); cv2.setWindowProperty("vlm", cv2.WND_PROP_TOPMOST, 1)
    n = 0
    print("SPACE = capture and describe, q = quit")
    while True:
        ok, frame = cam.read()
        if not ok: break
        vis = frame.copy()
        cv2.putText(vis, "SPACE: describe   q: quit", (10, 30), 0, .7, (0, 255, 255), 2)
        cv2.imshow("vlm", vis)
        k = cv2.waitKey(1) & 0xFF
        if k == ord("q"): break
        if k == ord(" "):
            n += 1
            name = f"scene_{time.strftime('%H%M%S')}.jpg"
            cv2.imwrite(os.path.join(SHOTS, name), frame)
            cv2.putText(vis, "thinking...", (10, 70), 0, 1, (0, 0, 255), 2); cv2.imshow("vlm", vis); cv2.waitKey(1)
            run(Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)), name)
            print("\nSPACE for the next scene, q to quit")
