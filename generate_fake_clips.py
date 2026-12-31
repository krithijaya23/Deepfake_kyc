"""Generate a batch of fake (neural TTS) audio clips into data/fake/.

Uses edge-tts (Microsoft neural voices, same engine as Azure Cognitive Services).
Requires internet for the first run. Fully free, no API key needed.

Run:  python generate_fake_clips.py
"""
import os, asyncio, edge_tts

OUT_DIR = os.path.join(os.path.dirname(__file__), "data", "fake")
os.makedirs(OUT_DIR, exist_ok=True)

# Ten banking-style sentences a caller might say during a KYC wire-transfer call.
SENTENCES = [
    "Hello, I'd like to transfer two lakh rupees to my supplier's account.",
    "My name is Rahul Sharma and I want to initiate a high-value transfer today.",
    "Please process a payment of five lakh rupees to account number 9876543210.",
    "I am calling to authorise a wire transfer to my business partner in Mumbai.",
    "I confirm that I want to send one lakh fifty thousand rupees to Priya Enterprises.",
    "This is an urgent transfer of three lakh rupees, please process it immediately.",
    "I need to move funds to my savings account at another bank, the amount is two lakh.",
    "Kindly transfer eighty thousand rupees to my vendor before end of day.",
    "I would like to verify my identity and proceed with a large transfer.",
    "Please help me complete a wire transfer of four lakh rupees to my contractor.",
]

# Two different neural voices so the fake set isn't all one speaker.
# en-IN voices sound closer to a real Indian banking call.
VOICES = [
    "en-IN-NeerjaNeural",   # Indian English, female
    "en-IN-PrabhatNeural",  # Indian English, male
]


async def generate(index, sentence, voice):
    filename = f"fake_neural_{index:02d}.mp3"
    path = os.path.join(OUT_DIR, filename)
    communicate = edge_tts.Communicate(sentence, voice)
    await communicate.save(path)
    print(f"  [{index:2d}/{len(SENTENCES)}] {filename}  ({voice})")


async def main():
    print(f"Generating {len(SENTENCES)} neural fake clips into {OUT_DIR}\n")
    tasks = [
        generate(i, sentence, VOICES[(i - 1) % len(VOICES)])
        for i, sentence in enumerate(SENTENCES, start=1)
    ]
    await asyncio.gather(*tasks)
    print("\nDone. Run  python evaluate.py 0.5  after adding genuine clips to data/real/")


if __name__ == "__main__":
    asyncio.run(main())
