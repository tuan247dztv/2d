"""Local Flask API for independent Wildframe series episodes."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, jsonify, request, send_from_directory
from PIL import Image

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
EPISODES = ASSETS / "episodes"
ALLOWED_IMAGES = {".jpg", ".jpeg", ".png", ".webp"}
app = Flask(__name__, static_folder=None)
app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024
load_dotenv(ROOT / ".env")


def episode_id(value: str | None = None) -> int:
    raw = value if value is not None else request.args.get("ep", "1")
    if not re.fullmatch(r"\d{1,4}", str(raw)) or int(raw) < 1:
        raise ValueError("Số tập không hợp lệ.")
    return int(raw)


def episode_paths(ep: int) -> tuple[Path, Path, Path, Path]:
    folder = EPISODES / f"ep{ep}"
    return folder, folder / "script.json", folder / "images", folder / "audio"


def save_script(data: dict, ep: int) -> dict:
    scenes = data.get("scenes")
    if not isinstance(scenes, list) or not scenes:
        raise ValueError("Kịch bản cần có ít nhất một phân cảnh.")
    normalized = [{"scene_id": i, "title": str(scene.get("title", f"Cảnh {i}")),
                   "duration_seconds": int(scene.get("duration_seconds", 6)),
                   "dialogue": str(scene.get("dialogue", "")),
                   "image_prompt": str(scene.get("image_prompt", scene.get("prompt", "")))}
                  for i, scene in enumerate(scenes, 1)]
    folder, script, _, _ = episode_paths(ep)
    folder.mkdir(parents=True, exist_ok=True)
    value = {"episode": ep, "topic": str(data.get("topic", "")), "language": "vi", "scenes": normalized}
    script.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
    return value


def run_module(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, *args], cwd=ROOT, capture_output=True, text=True, timeout=60 * 30)


@app.get("/")
def index():
    return send_from_directory(ROOT, "index.html")


@app.get("/api/episodes")
def list_episodes():
    EPISODES.mkdir(parents=True, exist_ok=True)
    ids = sorted(int(p.name[2:]) for p in EPISODES.glob("ep*") if p.is_dir() and p.name[2:].isdigit())
    return jsonify(episodes=ids or [1])


@app.post("/api/episodes")
def create_episode():
    ep = episode_id(str((request.get_json(silent=True) or {}).get("episode", "")))
    folder, script, _, _ = episode_paths(ep)
    folder.mkdir(parents=True, exist_ok=True)
    if not script.exists():
        script.write_text(json.dumps({"episode": ep, "topic": "", "language": "vi", "scenes": []}, ensure_ascii=False), encoding="utf-8")
    return jsonify(episode=ep), 201


@app.post("/api/script/generate")
def generate_script():
    try:
        ep = episode_id()
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    topic = str((request.get_json(silent=True) or {}).get("topic", "")).strip()
    if not topic:
        return jsonify(error="Vui lòng nhập chủ đề."), 400
    folder, script, _, _ = episode_paths(ep)
    folder.mkdir(parents=True, exist_ok=True)
    result = run_module("script_generator.py", topic, "--output", str(script))
    if result.returncode:
        return jsonify(error=result.stderr or result.stdout), 500
    data = json.loads(script.read_text(encoding="utf-8")); data["episode"] = ep
    script.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return jsonify(data)


@app.post("/api/script")
def update_script():
    try:
        ep = episode_id()
        return jsonify(message="Đã lưu kịch bản.", episode=ep, scenes=len(save_script(request.get_json(force=True), ep)["scenes"]))
    except (ValueError, TypeError) as exc:
        return jsonify(error=str(exc)), 400


@app.get("/api/script")
def get_script():
    try:
        ep = episode_id()
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    _, script, _, _ = episode_paths(ep)
    if not script.is_file():
        return jsonify(episode=ep, topic="", scenes=[])
    return jsonify(json.loads(script.read_text(encoding="utf-8")))


@app.post("/api/images/<int:scene_id>")
def upload_image(scene_id: int):
    try:
        ep = episode_id()
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    uploaded = request.files.get("image")
    if scene_id < 1 or uploaded is None:
        return jsonify(error="Thiếu ảnh hoặc scene không hợp lệ."), 400
    if Path(uploaded.filename or "").suffix.lower() not in ALLOWED_IMAGES:
        return jsonify(error="Ảnh phải có định dạng JPG, PNG hoặc WEBP."), 415
    _, _, images, _ = episode_paths(ep); images.mkdir(parents=True, exist_ok=True)
    target = images / f"scene_{scene_id:03}.jpg"
    try:
        with Image.open(uploaded.stream) as image:
            image.convert("RGB").save(target, format="JPEG", quality=92)
    except (OSError, ValueError):
        return jsonify(error="Không đọc được tệp ảnh."), 400
    return jsonify(url=f"/assets/episodes/ep{ep}/images/{target.name}")


@app.post("/api/voice")
def create_voice():
    try:
        ep = episode_id(); data = save_script(request.get_json(silent=True) or {}, ep)
    except (ValueError, TypeError) as exc:
        return jsonify(error=str(exc)), 400
    if not os.getenv("ELEVENLABS_API_KEY"):
        return jsonify(error="Thiếu ELEVENLABS_API_KEY trong file .env."), 400
    _, script, _, audio = episode_paths(ep); audio.mkdir(parents=True, exist_ok=True)
    result = run_module("tts_engine.py", str(script), "--out", str(audio), "--srt", str(script.parent / "subtitles.srt"))
    if result.returncode:
        return jsonify(error=result.stderr or result.stdout), 500
    return jsonify(audio=[f"/assets/episodes/ep{ep}/audio/scene_{i:03}.mp3" for i in range(1, len(data["scenes"]) + 1)])


@app.post("/api/render")
def render_video():
    try:
        ep = episode_id(); data = save_script(request.get_json(silent=True) or {}, ep)
    except (ValueError, TypeError) as exc:
        return jsonify(error=str(exc)), 400
    folder, script, images, audio = episode_paths(ep)
    missing_images = [s["scene_id"] for s in data["scenes"] if not any((images / f"scene_{s['scene_id']:03}{ext}").exists() for ext in (".jpg", ".png"))]
    missing_audio = [s["scene_id"] for s in data["scenes"] if not (audio / f"scene_{s['scene_id']:03}.mp3").exists()]
    if missing_images or missing_audio:
        return jsonify(error=f"Tập {ep}: thiếu ảnh ở cảnh {missing_images}; thiếu âm thanh ở cảnh {missing_audio}."), 400
    output_name = f"output_ep{ep}.mp4"; output = ROOT / output_name
    result = run_module("video_assembler.py", "--script", str(script), "--images", str(images), "--audio", str(audio), "--output", str(output))
    if result.returncode:
        return jsonify(error=result.stderr or result.stdout), 500
    return jsonify(message=f"Tập {ep} đã render xong.", download=f"/api/video/{ep}")


@app.get("/api/video/<int:ep>")
def download_video(ep: int):
    output = ROOT / f"output_ep{ep}.mp4"
    if not output.is_file():
        return jsonify(error="Tập này chưa có video."), 404
    return send_from_directory(ROOT, output.name, as_attachment=True, download_name=output.name)


@app.get("/assets/<path:filename>")
def assets(filename: str):
    return send_from_directory(ASSETS, filename)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.getenv("PORT", "5000")), debug=False)
