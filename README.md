# Survival Webtoon Video Pipeline

Pipeline Python tạo video kể chuyện sinh tồn dạng webtoon dọc 9:16. Mỗi cảnh dùng một ảnh ngang 16:9 ở giữa, phóng nền cùng ảnh và làm mờ, có lời thoại, giọng đọc và phụ đề.

## Cấu trúc

```text
.
├── script_generator.py
├── tts_engine.py
├── video_assembler.py
├── requirements.txt
├── .env.example
└── assets/
    ├── images/          # scene_001.png, scene_002.png, ...
    ├── audio/           # TTS tạo ra
    └── script.json      # kịch bản tạo ra
```

## Cài đặt

Python 3.10+ được khuyến nghị. Cài FFmpeg và đảm bảo lệnh `ffmpeg` có trong PATH (MoviePy dùng FFmpeg; pydub cũng cần FFmpeg để đọc MP3). Sau đó:

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

Sao chép `.env.example` thành `.env`, rồi điền `ELEVENLABS_API_KEY`. Có thể thay `ELEVENLABS_VOICE_ID` và `ELEVENLABS_MODEL_ID` theo tài khoản ElevenLabs. Không commit `.env` lên git.

## Chạy pipeline

1. Tạo kịch bản tiếng Việt theo chủ đề:

   ```bash
   python script_generator.py "Kẹt trong chung cư mất điện 7 ngày"
   ```

   Kết quả mặc định là `assets/script.json`, gồm 7 cảnh, lời thoại ngôi thứ hai và prompt hình ảnh tiếng Anh đồng nhất. Generator hiện dùng bộ khung kể chuyện cục bộ; hãy chỉnh nội dung trong JSON nếu muốn cá nhân hóa trước khi tạo giọng.

2. Tạo ảnh cho từng prompt và đặt ảnh vào `assets/images/` theo tên `scene_001.png`, `scene_002.png`, ... (hoặc JPG). Ảnh nên có tỷ lệ 16:9. Việc sinh ảnh không được gọi tự động bởi pipeline.

3. Tạo giọng đọc và phụ đề:

   ```bash
   python tts_engine.py
   ```

   Audio từng cảnh được lưu ở `assets/audio/scene_001.mp3`... và phụ đề ở `assets/subtitles.srt`. Tốc độ được tăng 1.12x; thời lượng SRT lấy từ audio sau xử lý.

4. Ghép video:

   ```bash
   python video_assembler.py
   ```

   Kết quả mặc định là `output.mp4` (1080×1920, H.264/AAC). Có thể chỉ định đường dẫn với `--script`, `--images`, `--audio`, `--output`.

## Ghi chú

- Cần một ảnh và một file MP3 tương ứng cho mỗi `scene_id`.
- Chữ phụ đề được vẽ trực tiếp vào hình, màu trắng viền đen ở vùng an toàn phía dưới.
- TTS gọi ElevenLabs cho từng cảnh; phí và giới hạn sử dụng phụ thuộc gói tài khoản của bạn.
- Nếu máy không có Arial/DejaVu Sans, Pillow sẽ dùng font mặc định có thể không hiển thị tiếng Việt đầy đủ.
