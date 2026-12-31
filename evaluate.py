"""Step 6 / Objective 3: accuracy, false-positive rate, response time.
Put real call recordings in data/real/ and cloned/synthetic ones in data/fake/ (e.g. samples from ASVspoof 2019), then:
    python evaluate.py [threshold]
"""
import os, sys, glob, csv
from detector import Detector
TH = float(sys.argv[1]) if len(sys.argv) > 1 else 0.5
det, rows = Detector(), []
for label, truth in (("real", 0), ("fake", 1)):
    for p in sorted(glob.glob(f"data/{label}/*")):
        r = det.score(p); rows.append((os.path.basename(p), truth, r["risk_score"], r["latency_ms"]))
if not rows: sys.exit("No audio found in data/real and data/fake")
tp = sum(1 for _, y, s, _ in rows if y and s >= TH); tn = sum(1 for _, y, s, _ in rows if not y and s < TH)
fp = sum(1 for _, y, s, _ in rows if not y and s >= TH); fn = sum(1 for _, y, s, _ in rows if y and s < TH)
lat = sorted(r[3] for r in rows)
print(f"mode={det.mode} threshold={TH} samples={len(rows)}")
print(f"accuracy            {(tp+tn)/len(rows):.1%}")
print(f"false-positive rate {fp/max(fp+tn,1):.1%}   (genuine customers wrongly frozen)")
print(f"false-negative rate {fn/max(fn+tp,1):.1%}   (deepfakes missed)")
print(f"latency  avg {sum(lat)/len(lat):.0f} ms | median {lat[len(lat)//2]} ms | max {lat[-1]} ms")
with open("evaluation_results.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["file", "truth(1=fake)", "risk_score", "latency_ms"]); w.writerows(rows)
print("per-file results -> evaluation_results.csv")
