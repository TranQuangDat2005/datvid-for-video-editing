---
description: Tạo quy tắc dự án từ prompt
---
# constitution-build

Đối số người dùng — {ARGS}

1. Chạy python kit.py status từ gốc dự án. Áp dụng điều kiện bước 0 trong workflow.md. Lấy yêu cầu từ prompt.
2. Đọc prompt người dùng. Tham chiếu templates/constitution-template.md, bỏ comment minh họa và điền các trường. Thực hiện skills/constitution-build.md.
3. Kiểm tra đầu ra duy nhất script/constitution.md. Khi đủ bằng chứng, chạy python kit.py done 0 "bằng chứng cụ thể".
4. Dừng ở WAIT_USER. Chỉ tiếp tục khi người dùng đã xem, điền kịch bản và yêu cầu chạy tiếp.
