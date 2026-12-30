# Chốt toàn bộ quyết định dựng trong một file

Đầu vào — script/timeline-spec.md, script/transcript.json, nguồn và quy tắc

Đầu ra duy nhất — script/plan.md

1. Đối chiếu từng Sxx với tiếng thật. Chọn đoạn nguồn, giữ đủ âm đầu/cuối, ghi lời thực tế, lý do cắt, B-roll, nhịp, thứ tự và tổng thời lượng. Nếu thiếu lời bắt buộc, dừng trước khi chốt và ghi rõ chỗ thiếu. Với cảnh không lời, nêu cách hình ảnh truyền đạt mục tiêu.

2. Đặt toàn bộ thiết kế hình, xử lý âm thanh, hiệu ứng, font, vùng an toàn, thông số xuất và phương pháp QC trong cùng plan.md. Viết đúng một khối json như mẫu, bỏ comment mẫu. Chính khối này là dữ liệu máy đọc. Tên file tính từ src/. Với FPS đích F, frame nguồn = round(giây nguồn × F); kết thúc loại trừ. Mỗi cue phụ đề tính cục bộ từ đầu đoạn đang dựng. Tổng thời lượng là tổng frames/F. Một cảnh có thể dùng nhiều clip liên tiếp cùng ID. Ghi rõ khi một yêu cầu cần mở rộng renderer trước khi xuất. Mẫu sẵn có chỉ ghép tuần tự, tiêu đề, phụ đề, chỉnh âm lượng và contain/cover.

3. Chạy python kit.py check. So khớp bảng quyết định với dữ liệu dựng, kiểm từng cảnh, độ phủ, âm thanh và tài nguyên. Mọi sửa đổi nằm trong cùng tài liệu.
