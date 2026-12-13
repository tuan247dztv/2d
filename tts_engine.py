"""Render each script scene with ElevenLabs and write synchronized SRT."""
import argparse
import json
import os
import re
from pathlib import Path

from dotenv import load_dotenv
from elevenlabs.client import ElevenLabs
from pydub import AudioSegment

def stamp(ms: int) -> str:
    h, ms = divmod(ms, 3_600_000); m, ms = divmod(ms, 60_000); s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("script", nargs="?", default="assets/script.json")
    ap.add_argument("--out", default="assets/audio")
    ap.add_argument("--srt", default="assets/subtitles.srt")
    args = ap.parse_args()
    load_dotenv()
    key = os.getenv("ELEVENLABS_API_KEY")
    if not key: raise SystemExit("Set ELEVENLABS_API_KEY in .env")
    voice = os.getenv("ELEVENLABS_VOICE_ID", "21m00Tcm4TlvDq8ikWAM")
    model = os.getenv("ELEVENLABS_MODEL_ID", "eleven_multilingual_v2")
    data = json.loads(Path(args.script).read_text(encoding="utf-8"))
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    client = ElevenLabs(api_key=key)
    cues, cursor = [], 0
    for scene in data["scenes"]:
        sid = int(scene["scene_id"])
        raw = out / f"scene_{sid:03}_raw.mp3"
        final = out / f"scene_{sid:03}.mp3"
        audio = client.text_to_speech.convert(voice_id=voice, text=scene["dialogue"], model_id=model, output_format="mp3_44100_128")
        with raw.open("wb") as f:
            for chunk in audio: f.write(chunk)
        clip = AudioSegment.from_file(raw).speedup(playback_speed=1.12)
        clip.export(final, format="mp3"); raw.unlink(missing_ok=True)
        end = cursor + len(clip)
        cues.append(f"{len(cues)+1}\n{stamp(cursor)} --> {stamp(end)}\n{scene['dialogue']}\n")
        cursor = end
    Path(args.srt).parent.mkdir(parents=True, exist_ok=True)
    Path(args.srt).write_text("\n".join(cues), encoding="utf-8-sig")
    print(f"Rendered {len(cues)} clips and {args.srt}")

if __name__ == "__main__": main()
