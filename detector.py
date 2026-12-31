"""Step 2 of the methodology: run a pretrained deepfake-voice detector and return a risk score (0..1).

Primary mode : Hugging Face audio-classification model (wav2vec2 fine-tuned for real-vs-fake speech).
DEMO fallback: used only if transformers/torch/model cannot be loaded (e.g. offline lab PC).
               It guesses from the file NAME ("fake", "clone", "synthetic", "tts" -> high risk)
               so the UiPath workflow can still be demonstrated end-to-end. It is NOT a real detector.
"""
import os, time, hashlib

MODEL_ID = os.getenv("DEEPFAKE_MODEL", "MelodyMachine/Deepfake-audio-detection-V2")
MAX_SECONDS = 15          # only the first 15 s of the call are scored -> keeps latency low
FAKE_HINTS = ("fake", "clone", "cloned", "synthetic", "spoof", "tts", "deepfake")


class Detector:
    def __init__(self):
        self.mode = "demo"
        self.pipe = None
        try:
            from transformers import pipeline
            self.pipe = pipeline("audio-classification", model=MODEL_ID)
            self.mode = "model"
            print(f"[detector] loaded pretrained model: {MODEL_ID}")
        except Exception as e:  # no internet / libs missing
            print(f"[detector] !! could not load model ({e.__class__.__name__}). Running in DEMO mode.")

    def score(self, path):
        """Return dict(risk_score, label, latency_ms, mode)."""
        t0 = time.perf_counter()
        if self.mode == "model":
            risk = self._score_model(path)
        else:
            risk = self._score_demo(path)
        ms = round((time.perf_counter() - t0) * 1000)
        return {"risk_score": round(risk, 4),
                "label": "SYNTHETIC" if risk >= 0.5 else "GENUINE",
                "latency_ms": ms, "mode": self.mode}

    # ---- real model ----
    def _score_model(self, path):
        import librosa
        audio, sr = librosa.load(path, sr=16000, mono=True, duration=MAX_SECONDS)
        out = self.pipe({"raw": audio, "sampling_rate": sr}, top_k=None)
        fake = [o["score"] for o in out if any(k in o["label"].lower() for k in ("fake", "spoof", "synth", "ai"))]
        if fake:
            return float(max(fake))
        real = [o["score"] for o in out if any(k in o["label"].lower() for k in ("real", "bonafide", "genuine"))]
        return float(1 - max(real)) if real else 0.5

    # ---- demo fallback ----
    def _score_demo(self, path):
        name = os.path.basename(path).lower()
        jitter = (int(hashlib.md5(name.encode()).hexdigest(), 16) % 1000) / 1000 * 0.12
        time.sleep(0.25)  # pretend to compute
        return (0.82 + jitter) if any(h in name for h in FAKE_HINTS) else (0.05 + jitter)
