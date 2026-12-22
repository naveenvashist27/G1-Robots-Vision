"""Rule-based scene summary for g1.vision.v1. No model, no network: it only reads what
vision.py already found (persons, objects, gestures) and turns it into a short, stable summary.

Stable = debounced over the last WINDOW_S seconds (default 1 s, whatever the FPS). A thing is reported
only if it was seen in at least half of those frames, so a gesture or object that flickers for one
frame does not change the text. Zones and ranges use the most common value in the window; a tie keeps
what was said last. So the text lags reality by about half the window (~0.5 s).

Output (the "scene" field of each JSON line):
  {"people": 1,
   "nearest": {"id": 3, "zone": "CENTER", "range": "close"},   # null when nobody is in view
   "objects": {"chair": 1, "bottle": 2},                        # stable non-person objects, with count
   "gestures": ["Thumb_Up"],                                    # stable gesture names
   "text": "1 person in the centre, close. Also: a chair on the left. Gesture: thumb up."}
"range" is from box area (close >25% of the frame, near >8%, else far). It is NOT metres.
Left and right are from the camera's point of view (the robot's own left and right).

Test without a camera: python scene.py ..\\..\\benchmarks\\offline_combined_2p.jsonl"""
from collections import Counter, deque

ZONE_WORD = {"LEFT": "on the left", "CENTER": "in the centre", "RIGHT": "on the right"}
NEAR, CLOSE = 8.0, 25.0          # percent of frame, same thresholds as the zones in vision.py


def range_of(area_pct):
    return "close" if area_pct > CLOSE else "near" if area_pct > NEAR else "far"


def plural(n, word):
    if n == 1: return f"a {word}"
    return f"{n} {word}s" if not word.endswith(("s", "sh", "ch")) else f"{n} {word}es"


class Scene:
    def __init__(self, window_s=1.0):
        # per frame: (t, people count, Counter(objects), set(gestures), nearest (zone, range) or None,
        #             {label: [zones of every instance]})
        self.hist, self.window_s = deque(), window_s
        self.prev = {}      # what was said last time (nearest zone/range, object zones): wins a tie
        self.text = None

    def _mode(self, counter, key):
        """Most common value; on a tie keep what was said last, so two equal options do not flicker."""
        top = counter.most_common()
        best = [v for v, c in top if c == top[0][1]]
        v = self.prev.get(key) if self.prev.get(key) in best else best[0]
        self.prev[key] = v
        return v

    def update(self, persons, objects, gestures, t):
        """Feed one frame (the lists vision.py builds, t in seconds). Returns (scene dict, changed: bool)."""
        objs = Counter(o["label"] for o in objects)
        ozones = {}
        for o in objects: ozones.setdefault(o["label"], []).append(o["zone"])
        p = max(persons, key=lambda q: q["area_pct"]) if persons else None   # biggest box = nearest person
        near_zr = (p["id"], p["zone"], range_of(p["area_pct"])) if p else None
        self.hist.append((t, len(persons), objs, {g["name"] for g in gestures}, near_zr, ozones))
        while t - self.hist[0][0] > self.window_s: self.hist.popleft()
        hist = [h[1:] for h in self.hist]
        n, half = len(hist), len(hist) / 2

        people = sorted(h[0] for h in hist)[n // 2]          # median count over the window
        stable_objs = {}
        for label in set().union(*(h[1] for h in hist)):
            counts = sorted(h[1].get(label, 0) for h in hist)
            if counts[n // 2] >= 1: stable_objs[label] = counts[n // 2]   # seen in at least half the frames
        stable_g = sorted(g for g in set().union(*(h[2] for h in hist))
                          if sum(g in h[2] for h in hist) >= half)

        nearest = None
        near = [h[3] for h in hist if h[3]]   # (id, zone, range) of the nearest person, per frame
        if people and near:
            # pick the person who was nearest most often, then THAT person's usual zone and range,
            # so the id, zone and range always describe the same person
            nid = self._mode(Counter(x[0] for x in near), "nearest_id")
            zone, rng = self._mode(Counter(x[1:] for x in near if x[0] == nid), "nearest_zr")
            nearest = dict(id=nid, zone=zone, range=rng)
        obj_zone = {l: self._mode(Counter(z for h in hist for z in h[4].get(l, [])), "obj:" + l)
                    for l in stable_objs}

        parts = []
        if not people:
            parts.append("Nobody in view.")
        else:
            who = "1 person" if people == 1 else f"{people} people, the nearest"
            parts.append(f"{who} {ZONE_WORD[nearest['zone']]}, {nearest['range']}.")
        if stable_objs:
            items = [f"{plural(c, l)} {ZONE_WORD[obj_zone[l]]}" for l, c in sorted(stable_objs.items())]
            parts.append(("Also: " if people else "Seen: ") + ", ".join(items) + ".")
        if stable_g:
            parts.append("Gesture: " + ", ".join(g.replace("_", " ").lower() for g in stable_g) + ".")

        text = " ".join(parts)
        changed, self.text = text != self.text, text
        return dict(people=people, nearest=nearest, objects=stable_objs, gestures=stable_g, text=text), changed


if __name__ == "__main__":    # replay a recorded JSONL run and print each time the sentence changes
    import json, sys
    s, frames, changes = Scene(), 0, 0
    with open(sys.argv[1], encoding="utf-8") as f:
        for line in f:
            m = json.loads(line)
            if m.get("schema") != "g1.vision.v1": continue
            sc, changed = s.update(m["persons"], m["objects"], m["gestures"], m["t"])
            frames += 1
            if changed:
                changes += 1
                raw = f"raw: {len(m['persons'])}p {[o['label'] for o in m['objects']]} {[g['name'] for g in m['gestures']]}"
                print(f"t={m['t']:6.2f}  {sc['text']}    [{raw}]")
    print(f"\n{frames} frames, sentence changed {changes} times")
