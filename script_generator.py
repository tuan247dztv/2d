"""Generate a structured survival-webtoon script from a topic."""
import argparse
import json
import re
from pathlib import Path

STYLE = "2D digital comic, Henry Stickmin round white head character, dark thriller lighting"
BEATS = [
    ("Mở đầu", "Bạn nhận ra tình thế nguy hiểm", "Your character discovers the immediate danger"),
    ("Ứng biến", "Bạn kiểm tra những gì còn dùng được", "Your character checks the remaining supplies"),
    ("Rắc rối", "Một sự cố bất ngờ khiến kế hoạch thất bại", "An unexpected setback disrupts the plan"),
    ("Quyết định", "Bạn phải chọn giữa hai phương án khó khăn", "Your character faces a difficult choice"),
    ("Cầm cự", "Bạn tìm cách tiết kiệm sức lực và tài nguyên", "Your character conserves energy and resources"),
    ("Hy vọng", "Bạn phát hiện một dấu hiệu có thể được giúp đỡ", "Your character spots a possible signal for help"),
    ("Kết", "Bạn hành động để thoát khỏi nguy hiểm", "Your character makes a final move toward safety"),
]

def make_scenes(topic: str):
    scenes = []
    for i, (label, vi, visual) in enumerate(BEATS, 1):
        dialogue = f"{vi} trong tình huống {topic}. Bạn hít sâu, giữ bình tĩnh và tự nhắc mình: chỉ cần xử lý từng bước một."
        scenes.append({"scene_id": i, "title": label, "duration_seconds": 6,
                       "dialogue": dialogue,
                       "image_prompt": f"{STYLE}, vertical composition, panel {i} of a continuous survival story about {topic}; {visual}; consistent same round white-headed character, expressive pose, cinematic composition, no text, no speech bubbles"})
    return scenes

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("topic", help="Chủ đề sinh tồn")
    parser.add_argument("-o", "--output", default="assets/script.json")
    args = parser.parse_args()
    path = Path(args.output)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"topic": args.topic, "language": "vi", "scenes": make_scenes(args.topic)}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {len(BEATS)} scenes to {path}")

if __name__ == "__main__": main()
