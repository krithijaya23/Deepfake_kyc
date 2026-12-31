# Deepfake Voice KYC Fraud Interceptor – prototype (22ETP58, Team 9)

Customer calls the bank for a high-value wire transfer → call audio is scored by a pretrained deepfake-voice detector →
**UiPath** decides (threshold) → freeze + step-up OTP + fraud alert + audit log, or approve.

```
customer page --audio--> Flask app --> detector.py (pretrained wav2vec2) --risk score--+
      ^                      ^                                                         v
 status / OTP       POST /api/decision  <------ UiPath robot (GET /api/pending + threshold) --> audit_log.csv
                             |
                     /fraud dashboard (alerts, cases, avg latency)
```

## Quickstart (fresh clone)
```bash
git clone https://github.com/krithijaya23/Deepfake_kyc.git
cd Deepfake_kyc

# Install dependencies
pip install -r requirements.txt

# Generate fake (neural TTS) audio clips into data/fake/
python generate_fake_clips.py

# Download real (LibriSpeech) audio clips into data/real/
python download_real_clips.py

# Start the app
python app.py                 # http://localhost:5000   (fraud team: /fraud)
```
Demo: transfer >= Rs 50,000 + upload an audio file → status changes → enter the OTP (shown in the "registered phone" box).

## Run (if already set up)
```bash
python app.py                 # http://localhost:5000   (fraud team: /fraud)
# then EITHER start the UiPath workflow (see UiPath_Workflow_Guide.md)
python uipath_sim.py          # ...OR the Python stand-in robot
```

## Detector modes
* **model** (when `transformers` + `torch` + internet are available): downloads `MelodyMachine/Deepfake-audio-detection-V2`
  on first run (change with env var `DEEPFAKE_MODEL`). Scores the first 15 s of the call.
* **demo** (automatic fallback): NOT a real detector - guesses from the file *name* ("fake", "clone", ...). UI shows a warning banner.

## Evaluation (Objective 3)
Put recordings in `data/real/` and `data/fake/` (e.g. ASVspoof 2019 samples), run `python evaluate.py 0.5` ->
accuracy, false-positive rate, false-negative rate, latency.

## Prototype limits (scope as per synopsis)
Audio-first (video = future scope) · OTP simulated on screen (no real SMS) · data in memory · audit log written by the robot.

## Running with UiPath Studio
See `UiPath_Project/HOW_TO_RUN_IN_STUDIO.md`.
