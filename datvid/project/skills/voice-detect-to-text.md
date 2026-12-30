# Nhận diện lời nói trên toàn bộ nguồn

Đầu vào — script/timeline-spec.md và video trong src/

Đầu ra duy nhất — script/transcript.json

1. Đọc đặc tả để lấy tên riêng, từ khóa và ngữ cảnh cần rà soát. Liệt kê video theo đường dẫn tương đối trong src/. Khi đang thiếu video mà đặc tả đòi hỏi lời nói, báo thiếu nguồn.

2. Chạy python kit.py transcribe (mặc định tiếng Việt, model small). Với ngôn ngữ khác, truyền --lang và mã ngôn ngữ. FFprobe kiểm tra audio. Whisper nhận diện một lần trên từng file, lưu các đoạn trong cùng mảng sources. Mốc giây tính từ đầu từng nguồn. Video không có luồng âm thanh dùng no-audio, có tiếng nhưng không nhận được lời dùng no-speech và cần nghe kiểm tra. Dự án chỉ có ảnh dùng sources rỗng.

3. Đối chiếu từng đoạn với tiếng gốc, kiểm tra số, tên, từ phủ định. Có thể bổ sung trường sceneHints, correction và uncertainty trong từng segment. Không tự thay lời bằng kịch bản. Không ghi file ghi chú phụ. Nếu đã có transcript được sửa, bảo toàn phần sửa thủ công, chỉ dùng --replace khi thực sự phải nhận diện lại và đã đảm bảo không mất phần cần giữ.
