# Đối chiếu sản phẩm với đặc tả và quy tắc

Đầu vào — MP4 đã chọn, constitution, kịch bản, timeline-spec, transcript, plan và edit-task

Đầu ra duy nhất — output/<version>/quality-check.md

1. Chạy python kit.py qc. Lệnh lấy đúng phiên bản đã chọn, kiểm luồng, độ phân giải, FPS, thời lượng và giải mã, sau đó tạo khung báo cáo. Nếu báo cáo đã có, chạy python kit.py verify và cập nhật trực tiếp, giữ hash MP4. Không xuất thêm file kỹ thuật.

2. Xem nghe toàn bộ video. Với từng Sxx, điền timecode, so với ý, câu, số, điều kiện, hình ảnh và khẩu hình, đối chiếu phụ đề, chất lượng âm thanh, điểm nối, nội dung thừa, quy tắc riêng. Ghi bằng chứng vào dòng cảnh. Bổ sung ghi nhận task lỗi và bước cần sửa. Nếu không kiểm được thì để PENDING. Chỉ đổi RESULT: PASS khi từng dòng đều PASS, có bằng chứng và kỹ thuật đạt. Thất bại ghi RESULT: FAIL và thông báo bước cần quay lại, không sửa MP4 trong skill này.

3. Gọi done 6 chỉ khi PASS. Với lỗi đặc tả quay về 1, lỗi thoại về 2, sai kế hoạch về 3, thiếu task về 4, lỗi triển khai về 5. Bản sửa xuất phiên bản mới, giữ báo cáo cũ.
