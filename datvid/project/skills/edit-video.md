# Dựng và xuất một MP4

Đầu vào — script/edit-task.md, script/plan.md và src/

Đầu ra duy nhất — output/<version>/video.mp4

1. Đọc task theo thứ tự phụ thuộc, lấy thông số từ plan.md và giữ nguyên tài liệu đầu vào. Kiểm tra môi trường bằng python kit.py doctor. Nếu hiệu ứng được yêu cầu chưa có trong renderer, triển khai trong vùng làm việc tạm và kiểm thử trước khi xuất. Không bỏ qua yêu cầu âm thầm. Tài nguyên trung gian và preview chỉ lưu tạm. Không ghi thêm nhật ký hoặc bản sub rời.

2. Chạy python kit.py render v01 với số phiên bản chưa dùng. Xem lại MP4 trước khi chuyển sang QC. Nếu cần sửa, xuất mã phiên bản mới. Ghi nhận bản chuyển QC bằng python kit.py done 5 "mô tả kiểm tra" --version v01. Không tự xác nhận QC khi chưa xem nghe.

3. Mặc định hiển thị phụ đề trên hình, kèm luồng phụ đề trong MP4 khi có lời được gắn cue. Không có cue thì không có track phụ đề.
