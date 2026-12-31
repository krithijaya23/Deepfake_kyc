"""Python stand-in for the UiPath workflow (same REST calls, same logic, same audit CSV).
Use it to test the bank app when UiPath Studio isn't handy.  Real UiPath build steps: see UiPath_Workflow_Guide.md
"""
import csv, os, sys, time, requests
BASE, THRESHOLD, POLL = "http://localhost:5000", float(os.getenv("RISK_THRESHOLD", 0.5)), 3
AUDIT = "audit_log.csv"

def audit(row):
    new = not os.path.exists(AUDIT)
    with open(AUDIT, "a", newline="") as f:
        w = csv.writer(f)
        if new: w.writerow(["timestamp", "txn_id", "customer", "amount", "risk_score", "threshold", "decision", "actions"])
        w.writerow(row)

print(f"[robot] polling {BASE}  threshold={THRESHOLD}  (Ctrl+C to stop)")
while True:
    try:
        for t in requests.get(f"{BASE}/api/pending", timeout=5).json():
            risky = t["risk_score"] >= THRESHOLD
            body = {"action": "FREEZE" if risky else "APPROVE", "threshold": THRESHOLD, "risk_score": t["risk_score"],
                    "reason": "Deepfake voice suspected" if risky else ""}
            requests.post(f"{BASE}/api/decision/{t['id']}", json=body, timeout=5)
            acts = "freeze;step-up MFA;alert fraud team" if risky else "approve"
            audit([time.strftime("%Y-%m-%d %H:%M:%S"), t["id"], t["customer"], t["amount"], t["risk_score"], THRESHOLD, body["action"], acts])
            print(f"[robot] {t['id']} risk={t['risk_score']:.2f} -> {body['action']}")
    except requests.RequestException as e:
        print("[robot] bank app not reachable:", e)
    time.sleep(POLL)
