"""Standalone measurement helper. Depends only on psutil, so it adds no
vision features to any experiment. Each experiment imports it via sys.path."""
import csv, os, time, psutil, platform

class Bench:
    def __init__(self, repo, model, device=None, resolution="", out="../../benchmarks/results.csv"):
        self.meta = dict(repo=repo, model=model, device=device or platform.processor() or platform.machine(), resolution=resolution)
        self.proc = psutil.Process(os.getpid())
        self.proc.cpu_percent(None)
        self.lat, self.t0, self.out = [], time.perf_counter(), out

    def frame(self, seconds):
        self.lat.append(seconds * 1000)

    def save(self):
        n = len(self.lat)
        if not n: return
        elapsed = time.perf_counter() - self.t0
        row = dict(self.meta, frames=n, fps=round(n / elapsed, 2),
                   latency_ms_avg=round(sum(self.lat) / n, 1),
                   latency_ms_p95=round(sorted(self.lat)[int(n * .95) - 1], 1),
                   cpu_pct=self.proc.cpu_percent(None),
                   ram_mb=round(self.proc.memory_info().rss / 1e6, 1))
        new = not os.path.exists(self.out)
        with open(self.out, "a", newline="") as f:
            w = csv.DictWriter(f, fieldnames=row.keys())
            if new: w.writeheader()
            w.writerow(row)
        print(row)
