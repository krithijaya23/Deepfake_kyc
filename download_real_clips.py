"""Download 8 genuine human speech clips directly from Hugging Face
   using the LibriSpeech parquet files — no datasets library, no torchcodec.
   Saves real_hf_01.wav ... real_hf_08.wav into data/real/.
"""
import os, io, struct, urllib.request, soundfile as sf, numpy as np
import pyarrow.parquet as pq

OUT_DIR = os.path.join(os.path.dirname(__file__), "data", "real")
os.makedirs(OUT_DIR, exist_ok=True)

# Direct parquet shard from HF — contains audio bytes + metadata for ~600 clips
PARQUET_URL = (
    "https://huggingface.co/datasets/openslr/librispeech_asr/resolve/main"
    "/clean/test/0000.parquet"
)

print("Fetching LibriSpeech parquet index...")
req = urllib.request.Request(PARQUET_URL, headers={"User-Agent": "Mozilla/5.0"})
with urllib.request.urlopen(req, timeout=60) as resp:
    data = resp.read()

print(f"Downloaded {len(data)//1024} KB. Extracting clips...")

table = pq.read_table(io.BytesIO(data))
df = table.to_pydict()

saved = 0
ffmpeg_exe = None
try:
    import imageio_ffmpeg
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
except Exception:
    pass

for i in range(len(df["audio"])):
    if saved >= 8:
        break

    audio_entry = df["audio"][i]
    raw_bytes   = audio_entry.get("bytes") or audio_entry.get("path")
    if not isinstance(raw_bytes, (bytes, bytearray)):
        continue

    duration_estimate = len(raw_bytes) / 32000   # rough flac estimate
    if duration_estimate < 3 or duration_estimate > 15:
        continue

    fname = f"real_hf_{saved+1:02d}.wav"
    path  = os.path.join(OUT_DIR, fname)

    try:
        # soundfile can read flac directly from bytes
        audio_arr, sr = sf.read(io.BytesIO(raw_bytes), dtype="float32", always_2d=False)
        # resample to 16kHz if needed
        if sr != 16000:
            import librosa
            audio_arr = librosa.resample(audio_arr, orig_sr=sr, target_sr=16000)
            sr = 16000
        duration = len(audio_arr) / sr
        if duration < 3 or duration > 15:
            continue
        sf.write(path, audio_arr, sr)
        speaker = df.get("speaker_id", [None] * (i+1))[i]
        print(f"  [{saved+1}/8] {fname}  ({duration:.1f}s)  speaker={speaker}")
        saved += 1
    except Exception as e:
        print(f"  skipping clip {i}: {e}")
        continue

print(f"\nSaved {saved} clips to {OUT_DIR}")
if saved < 8:
    print("Note: fewer than 8 clips saved — some were skipped for duration. Re-run to try more shards.")
