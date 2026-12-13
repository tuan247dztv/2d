"""Assemble scene images and generated narration into a 9:16 MP4."""
import argparse
import json
import shutil
from pathlib import Path

from PIL import Image, ImageFilter
from moviepy import AudioFileClip, CompositeAudioClip, ImageClip, concatenate_videoclips

W, H = 1080, 1920

def frame(image_path: Path, out: Path):
    src = Image.open(image_path).convert("RGB")
    bg = src.resize((W, H), Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(32))
    bg = Image.blend(bg, Image.new("RGB", (W, H), (0, 0, 0)), .35)
    panel = src.copy(); panel.thumbnail((W, 608), Image.Resampling.LANCZOS)
    x, y = (W-panel.width)//2, (H-panel.height)//2
    bg.paste(panel, (x, y))
    bg.save(out, quality=94)

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--script", default="assets/script.json")
    ap.add_argument("--images", default="assets/images")
    ap.add_argument("--audio", default="assets/audio")
    ap.add_argument("--output", default="output.mp4")
    ap.add_argument("--fps", type=int, default=30)
    args = ap.parse_args()
    scenes = json.loads(Path(args.script).read_text(encoding="utf-8"))["scenes"]
    clips, audio_clips, cursor = [], [], 0
    video = None
    temp = Path(".render_frames"); temp.mkdir(exist_ok=True)
    try:
        for s in scenes:
            n = int(s["scene_id"])
            img = Path(args.images) / f"scene_{n:03}.png"
            if not img.exists(): img = Path(args.images) / f"scene_{n:03}.jpg"
            aud = Path(args.audio) / f"scene_{n:03}.mp3"
            if not img.exists() or not aud.exists(): raise FileNotFoundError(f"Missing scene asset: {img} or {aud}")
            still = temp / f"scene_{n:03}.jpg"; frame(img, still)
            ac = AudioFileClip(str(aud)); duration = ac.duration
            base = ImageClip(str(still)).with_duration(duration)
            # Gentle center zoom across each still.
            clip = base.resized(lambda t: 1 + 0.035*t/max(duration, .01)).with_position("center")
            clips.append(clip); audio_clips.append(ac.with_start(cursor)); cursor += duration
        video = concatenate_videoclips(clips, method="compose").with_audio(CompositeAudioClip(audio_clips))
        video.write_videofile(args.output, fps=args.fps, codec="libx264", audio_codec="aac", bitrate="6000k")
    finally:
        if video is not None:
            video.close()
        for clip in clips:
            clip.close()
        for clip in audio_clips:
            clip.close()
        # MoviePy may keep frame files open on Windows until every clip closes.
        shutil.rmtree(temp, ignore_errors=True)

if __name__ == "__main__": main()
