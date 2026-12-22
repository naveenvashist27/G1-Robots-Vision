# Vision output for voice and AI: `g1.vision.v1`

From: Naveen (vision) To: Karan (voice), Tarun (AI) Date: 19 Dec 2026

This page says what the vision program sends you, how to read it, and what it
cannot tell you. Please read the last two sections and send me your answers.

## 1. What it is

One program, `experiments/combined/vision.py`, runs fully offline. It reads the
camera and writes one JSON object per frame. It finds:

- people, with a tracking ID
- faces
- hand gestures, and which person they belong to
- objects, and whether one is "held" by a person
- a LEFT / CENTER / RIGHT obstacle level

On our laptop it runs at about 5 to 11 frames per second (a CPU-only Ryzen 5).
That means 5 to 11 lines per second. It has not been run on a Pi or ESP32 yet,
so these speeds are laptop numbers only.

## 2. How you receive it

Pick one. All three can be on at once.

| Way | How | Good for |
|---|---|---|
| Terminal (stdout) | default | quick looks |
| File | `--out vision.jsonl` (appends one line per frame) | logs, replay |
| UDP | `--udp 127.0.0.1:5005` (one datagram per frame) | live use by another program |

Run it:

```
.\run.ps1 combined --imgsz 480 --out vision.jsonl --udp 127.0.0.1:5005
```

Lines are about 450 bytes on average in our 60 s offline run (1 to 2 people), so
one datagram holds one whole line.

## 3. One line, explained

A real line from our test (two people, a gesture), cut down to the important parts:

```json
{
  "schema": "g1.vision.v1",
  "t": 18.49,
  "frame": 143,
  "fps": 7.7,
  "latency_ms": 90.6,
  "persons": [
    {"id": 4, "box": [0,163,301,475], "area_pct": 30.6, "zone": "LEFT",
     "conf": 0.9, "gestures": [], "holding": []},
    {"id": 9, "box": [400,97,640,476], "area_pct": 29.6, "zone": "RIGHT",
     "conf": 0.81, "gestures": ["Victory"], "holding": []}
  ],
  "objects": [],
  "faces": [{"box": [133,0,324,323], "conf": 0.64}],
  "gestures": [{"hand": "Right", "name": "Victory", "conf": 0.9,
                "at": [451,413], "person_id": 9}],
  "zones": {"LEFT": "CLOSE", "CENTER": "CLEAR", "RIGHT": "CLOSE"},
  "events": ["gesture:Victory"]
}
```

| Field | Meaning |
|---|---|
| `schema` | Always `g1.vision.v1`. Check it. I will change it if the format changes. |
| `t` | Seconds since the program started. |
| `frame`, `fps`, `latency_ms` | Frame count, running average speed, time spent on this frame. |
| `persons[].id` | Tracker ID for a person. Can be `null` if the tracker has not assigned one yet. |
| `persons[].box` | `[x1, y1, x2, y2]` in pixels, on a 640 x 480 frame. |
| `persons[].area_pct` | Percent of the frame the box covers. Bigger usually means closer. |
| `persons[].zone` | LEFT, CENTER or RIGHT, from the box centre (thirds of the frame width). |
| `persons[].conf` | Detector confidence, 0 to 1. |
| `persons[].gestures` | Gesture names credited to this person this frame. |
| `persons[].holding` | Labels of objects whose centre is inside this person's box. |
| `objects[]` | Other things YOLO saw: `label`, `box`, `conf`, `zone`, `person_id`. |
| `faces[].box` | **`[x, y, width, height]`**, not corners. See section 5. |
| `gestures[]` | `hand` (Left or Right), `name`, `conf`, `at` (hand centre in pixels), `person_id` (or `null`). |
| `zones` | One level per zone: `CLEAR`, `NEAR` or `CLOSE`. |
| `scene` | Short, smoothed summary of the frame, with a plain-English sentence. See section 4a. Added 22 Dec. |
| `events` | Changes since the previous frame only. See section 4. |

Gesture names seen in our tests: `Thumb_Up`, `Pointing_Up`, `Victory`,
`Open_Palm`, `Closed_Fist`. The model also has others (for example `Thumb_Down`,
`ILoveYou`), which we have not tried.

## 4. Events: the easy way to react

`events` only lists what changed, so you do not need to compare frames:

| Event | When |
|---|---|
| `person_appeared` | The frame has people and the previous frame had none. |
| `person_left` | The previous frame had people and this one has none. |
| `gesture:<Name>` | A gesture name that was not present in the previous frame. |

| `scene_changed` | The `scene.text` sentence is different from the previous frame's (added 22 Dec). |

Most lines have an empty `events` list. Use `events` as the trigger and the
other fields as detail.

## 4a. The scene summary (added 22 Dec)

Every line now has a `scene` field. It answers "what is in front of the robot"
in one sentence, so the voice side can speak it and the AI side can put it in
its prompt without reading boxes.

```json
"scene": {
  "people": 2,
  "nearest": {"id": 9, "zone": "RIGHT", "range": "near"},
  "objects": {"bottle": 1},
  "gestures": ["Victory"],
  "text": "2 people, the nearest on the right, near. Also: a bottle on the left. Gesture: victory."
}
```

| Field | Meaning |
|---|---|
| `people` | Number of people, smoothed (median over the last second). |
| `nearest` | The person with the biggest box: `zone` and `range` (`close`, `near`, `far`). `null` when nobody is in view. `range` is box size, not metres. |
| `objects` | Non-person objects seen in at least half of the last second, with a count. |
| `gestures` | Gesture names seen in at least half of the last second. |
| `text` | The same information as one sentence. Left and right are from the camera's point of view. |

How it behaves:
- It is smoothed over the last 1 second (`--scene-window`), so one-frame flickers
  do not change it. The cost: it lags reality by about half a second.
- On recorded runs, smoothing cut how often the sentence changes by about half
  (for example 96 to 51 changes in a 60 s, 2-person run). It still changes about
  40 to 50 times a minute when two people move and gesture. Do not speak every
  `scene_changed`; speak it on a question ("what do you see?") or on
  `person_appeared`.
- It uses no extra model, so it costs almost nothing and works offline.
- It knows only what YOLO and MediaPipe find (80 object types, 7 gestures). It
  cannot answer free questions like "what colour is the shirt". That needs a
  vision-language model (being tested, Phase 4) or a cloud model.

## 5. What it cannot tell you (please read)

These come from our own tests, not guesses.

1. **Zones are not distances.** `NEAR` means a box covers more than 8% of the
   frame, `CLOSE` more than 25%. A big object far away looks the same as a person
   up close. The zone level also counts every detected object, not only people.
   Real distance needs a depth or range sensor.
2. **IDs are not permanent.** In a 60 s run with 2 people, IDs jumped, for
   example 1 to 6. If a person leaves and returns, they may get a new ID. Do not
   treat an ID as a name.
3. **Gesture ownership can be wrong.**
   - If two people stand close, a hand where their boxes overlap may flip
     between them from one frame to the next.
   - If one person's box drops out for a few frames, their hand can be credited
     to the other person.
   - Gestures are credited to the nearest person even if the hand is outside any
     box (raised above the head).
   For one person in view this is not an issue.
4. **False people and faces happen.** In one test a person box and a face box
   stayed at the same spot at the top of the frame for 30 seconds. It was probably
   a wall object. Use `conf` and persistence (several frames) before acting.
5. **Box formats differ.** `persons` and `objects` use corners `[x1,y1,x2,y2]`.
   `faces` use `[x,y,w,h]`.
6. **`hand` Left/Right is the model's label.** It may be mirrored. Do not rely on
   it.
7. **No identity, no speech, no emotion.** It does not know who someone is.
8. **Speed is laptop speed.** Nothing has been measured on a Pi or ESP32.

## 6. A tiny receiver (Python)

```python
import socket, json
s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
s.bind(("127.0.0.1", 5005))
while True:
    data, _ = s.recvfrom(65535)
    m = json.loads(data)
    if m["schema"] != "g1.vision.v1":
        continue
    for e in m["events"]:
        print(m["t"], e)
    if m["zones"]["CENTER"] == "CLOSE":
        print("something close in front")
```

## 7. Questions for you

Karan (voice):
1. Which events should trigger speech: `person_appeared`, `person_left`, certain gestures?
2. Do you want a plain-English summary field, for example "one person on the right waving"? I can add it, but it adds one more thing to keep in step.

Tarun (AI):
1. Do you want every frame, or a slower stream (one line per second, or only when something changes)?
2. Which fields do you need that are missing: object names, a count of people, face yes/no?
3. UDP, file or stdout: which suits your side?

Both:
- Is `[x1,y1,x2,y2]` pixels fine, or do you want values scaled 0 to 1?
- Who changes the schema if we both need something new? My suggestion: I own it, and any change bumps `schema` to `g1.vision.v2`.
