"""Mock banking app + detector API.  Run:  python app.py   ->  http://localhost:5000
   /        customer wire-transfer page (uploads the call audio)
   /fraud   fraud-team dashboard (alerts, cases, metrics)
UiPath talks to:  GET /api/pending   and   POST /api/decision/<id>
"""
import os, time, uuid, random, threading
from flask import Flask, request, jsonify, render_template, Response
from detector import Detector

app = Flask(__name__)
UPLOADS = os.path.join(os.path.dirname(__file__), "uploads")
os.makedirs(UPLOADS, exist_ok=True)
HIGH_VALUE = float(os.getenv("HIGH_VALUE_LIMIT", 50000))   # transfers >= this need the voice check
detector = Detector()
TXNS, ALERTS, LOCK = {}, [], threading.Lock()

now = lambda: time.strftime("%H:%M:%S")

def event(t, msg): t["timeline"].append({"time": now(), "event": msg})

def view(t):
    return {k: v for k, v in t.items() if k not in ("otp", "audio_path")}


@app.get("/")
def index(): return render_template("index.html", limit=int(HIGH_VALUE), mode=detector.mode)

@app.get("/fraud")
def fraud(): return render_template("fraud.html")


# ---------- customer side ----------
@app.post("/api/transfer")
def transfer():
    f = request.form
    try: amount = float(f.get("amount", 0))
    except ValueError: return jsonify(error="Invalid amount"), 400
    if amount <= 0: return jsonify(error="Amount must be positive"), 400
    tid = "TXN" + uuid.uuid4().hex[:6].upper()
    t = {"id": tid, "customer": f.get("customer", "").strip() or "Unknown", "beneficiary": f.get("beneficiary", "").strip(),
         "amount": amount, "created": now(), "status": "APPROVED", "risk_score": None, "label": None,
         "detect_ms": None, "detector_mode": None, "attempts": 0, "timeline": []}
    event(t, f"Wire transfer of ₹{amount:,.0f} requested")
    audio = request.files.get("audio")
    if amount < HIGH_VALUE:
        event(t, "Below high-value limit – no voice KYC needed, auto-approved")
    else:
        if not audio or not audio.filename:
            return jsonify(error="High-value transfer: please attach the KYC call audio"), 400
        path = os.path.join(UPLOADS, f"{tid}_{os.path.basename(audio.filename)}")
        audio.save(path); t["audio_path"] = path
        event(t, "Call audio received – running deepfake detector")
        try: res = detector.score(path)
        except Exception as e: return jsonify(error=f"Could not read audio: {e}"), 400
        t.update(risk_score=res["risk_score"], label=res["label"], detect_ms=res["latency_ms"], detector_mode=res["mode"],
                 status="AWAITING_RPA")
        event(t, f"Detector risk score {res['risk_score']:.2f} ({res['latency_ms']} ms) – sent to UiPath workflow")
    with LOCK: TXNS[tid] = t
    return jsonify(view(t))

@app.get("/api/status/<tid>")
def status(tid):
    t = TXNS.get(tid)
    return (jsonify(view(t)) if t else (jsonify(error="not found"), 404))

@app.get("/api/sms/<tid>")          # simulated SMS inbox of the REAL customer's registered phone
def sms(tid):
    t = TXNS.get(tid)
    if not t or t["status"] != "FROZEN_STEP_UP": return jsonify(sms=None)
    return jsonify(sms=f"Bank alert: OTP {t['otp']} to release ₹{t['amount']:,.0f} to {t['beneficiary']}. Not you? Call us.")

@app.post("/api/verify/<tid>")
def verify(tid):
    t = TXNS.get(tid)
    if not t or t["status"] != "FROZEN_STEP_UP": return jsonify(error="No step-up pending"), 400
    if request.json.get("otp") == t["otp"]:
        t["status"] = "RELEASED_AFTER_MFA"; event(t, "Step-up MFA passed – transaction released")
    else:
        t["attempts"] += 1; event(t, f"Wrong OTP (attempt {t['attempts']}/3)")
        if t["attempts"] >= 3: t["status"] = "BLOCKED"; event(t, "3 failed OTPs – transaction blocked")
    return jsonify(view(t))


# ---------- UiPath side ----------
@app.get("/api/pending")
def pending():
    return jsonify([{"id": t["id"], "customer": t["customer"], "beneficiary": t["beneficiary"], "amount": t["amount"],
                     "risk_score": t["risk_score"]} for t in TXNS.values() if t["status"] == "AWAITING_RPA"])

@app.get("/api/pending.txt")        # same data as /api/pending, one line per txn: id|customer|amount|risk  (easy for UiPath)
def pending_txt():
    rows = [f"{t['id']}|{t['customer'].replace('|', ' ')}|{t['amount']:.0f}|{t['risk_score']:.4f}"
            for t in TXNS.values() if t["status"] == "AWAITING_RPA"]
    return Response("\n".join(rows), mimetype="text/plain")

@app.post("/api/decision/<tid>")
def decision(tid):
    t, body = TXNS.get(tid), request.get_json(force=True)
    if not t or t["status"] != "AWAITING_RPA": return jsonify(error="Not awaiting a decision"), 400
    action = str(body.get("action", "")).upper()
    if action == "FREEZE":
        t["status"], t["otp"] = "FROZEN_STEP_UP", f"{random.randint(100000, 999999)}"
        event(t, f"UiPath: risk {t['risk_score']:.2f} ≥ threshold {body.get('threshold')} – TRANSACTION FROZEN")
        event(t, "UiPath: step-up MFA (OTP to registered phone) triggered")
        event(t, "UiPath: fraud team alerted, case logged")
        ALERTS.append({"time": now(), "txn": tid, "customer": t["customer"], "amount": t["amount"], "risk": t["risk_score"],
                       "case": "OPEN", "reason": body.get("reason", "Deepfake voice suspected")})
    elif action == "APPROVE":
        t["status"] = "APPROVED"; event(t, f"UiPath: risk {t['risk_score']:.2f} < threshold {body.get('threshold')} – APPROVED")
    else: return jsonify(error="action must be FREEZE or APPROVE"), 400
    return jsonify(view(t))


# ---------- fraud team ----------
@app.post("/api/case/<tid>")
def case(tid):
    t, act = TXNS.get(tid), request.json.get("action")
    if not t: return jsonify(error="not found"), 404
    for a in ALERTS:
        if a["txn"] == tid:
            a["case"] = "CONFIRMED FRAUD" if act == "fraud" else "FALSE POSITIVE"
    t["status"] = "BLOCKED" if act == "fraud" else "RELEASED_BY_ANALYST"
    event(t, f"Fraud analyst: {'confirmed fraud – blocked' if act == 'fraud' else 'marked false positive – released'}")
    return jsonify(view(t))

@app.get("/api/dashboard")
def dashboard():
    ts = [view(t) for t in TXNS.values()]
    lat = [t["detect_ms"] for t in ts if t["detect_ms"]]
    return jsonify(transactions=ts[::-1], alerts=ALERTS[::-1], mode=detector.mode,
                   avg_detect_ms=round(sum(lat) / len(lat)) if lat else None,
                   frozen=sum(1 for t in ts if t["status"] in ("FROZEN_STEP_UP", "BLOCKED", "RELEASED_AFTER_MFA", "RELEASED_BY_ANALYST")))

if __name__ == "__main__":
    app.run(port=5000, debug=False, threaded=True)
