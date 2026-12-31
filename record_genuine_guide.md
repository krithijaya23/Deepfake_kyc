# Recording genuine clips for evaluation

Place your recordings in `data/real/`. Name them anything without "fake", "clone",
"synthetic", "spoof", or "tts" in the filename — for example `genuine_krithi.wav`.

---

## Option A — Windows Voice Recorder (easiest)

1. Press **Start**, search **Voice Recorder**, open it.
2. Click the microphone button to record.
3. Say one of the sentences below, then stop.
4. Click the three-dot menu → **Open file location**.
5. Rename the file (e.g. `genuine_krithi_01.m4a`) and copy it to `data/real/`.
6. Repeat for each teammate (aim for 8–10 clips total).

> The app accepts `.wav`, `.mp3`, and `.m4a` — no conversion needed.

---

## Option B — Phone voice memo

Record on your phone's default Voice Recorder app, then transfer via USB or WhatsApp
to your laptop and drop into `data/real/`.

---

## Sentences to say (match the fake clips)

Say whichever you like — you don't need all ten, just one or two per person.

1. "Hello, I'd like to transfer two lakh rupees to my supplier's account."
2. "My name is Rahul Sharma and I want to initiate a high-value transfer today."
3. "Please process a payment of five lakh rupees to account number 9876543210."
4. "I am calling to authorise a wire transfer to my business partner in Mumbai."
5. "I confirm that I want to send one lakh fifty thousand rupees to Priya Enterprises."
6. "This is an urgent transfer of three lakh rupees, please process it immediately."
7. "I need to move funds to my savings account at another bank, the amount is two lakh."
8. "Kindly transfer eighty thousand rupees to my vendor before end of day."
9. "I would like to verify my identity and proceed with a large transfer."
10. "Please help me complete a wire transfer of four lakh rupees to my contractor."

---

## Running the evaluation once you have both sets

```
python evaluate.py 0.5
```

Target numbers for your report:
- Accuracy ≥ 70 % is acceptable for a prototype; explain limitations in write-up.
- False-positive rate (genuine customers wrongly frozen) matters more than raw accuracy.
- Per-file results are written to `evaluation_results.csv` for your appendix.
