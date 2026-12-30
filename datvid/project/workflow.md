# DatVid CLI
Trong chế độ tự động, datvid run gọi agent văn bản tại bước 0, 1, 3 và 4. Agent chỉ trả nội dung tài liệu. Engine ghi file, kiểm tra và ghi nhận từng bước. Bước 2 xử lý bằng Whisper, bước 5 dùng Remotion và FFmpeg, bước 6 chạy kiểm tra kỹ thuật cục bộ và chờ duyệt nội dung. Các hướng dẫn dùng kit.py là cách điều phối thủ công tương đương. Không chạy đồng thời hai chế độ.

# Quy trình điều phối
Mỗi dòng có đúng một đầu ra. Thư mục script/ chứa đầu vào của người dùng và tài liệu biên tập. Mọi đường dẫn tính từ gốc dự án.

| Bước | Skill | Đầu vào | Đầu ra |
|---|---|---|---|
| 0 | constitution-build | prompt người dùng | script/constitution.md |
| 1 | timeline-specify | constitution đã duyệt và script/overal-script.md do người dùng viết | script/timeline-spec.md |
| 2 | voice-detect-to-text | script/timeline-spec.md và video trong src/ | script/transcript.json |
| 3 | video-plan | script/timeline-spec.md, script/transcript.json, nguồn và quy tắc | script/plan.md |
| 4 | edit-task-split | script/plan.md | script/edit-task.md |
| 5 | edit-video | script/edit-task.md, script/plan.md và src/ | output/<version>/video.mp4 |
| 6 | quality-check | MP4 đã chọn, constitution, kịch bản, timeline-spec, transcript, plan và edit-task | output/<version>/quality-check.md |

## Hành trình
~~~mermaid
flowchart TD
 A[Prompt] --> B[0. Constitution]
 B --> C{Người dùng xem quy tắc và nhập kịch bản}
 C -->|Đã xác nhận| D[1. Timeline spec]
 C -->|Muốn sửa| B
 D --> E[2. Transcript]
 E --> F[3. Plan]
 F --> G[4. Edit task]
 G --> H[5. MP4]
 H --> I[6. Báo cáo QC]
 I -->|Sai thoại| E
 I -->|Sai lựa chọn dựng| F
 I -->|Lỗi triển khai| H
 I -->|Đạt| J[Bàn giao]
~~~

## Vận hành
1. Đọc python kit.py status. NEXT N dẫn đến templates/commands/<skill>.md. Thực hiện command, skill và mẫu đúng theo đầu ra đã định. Không tự gọi lặp lại chính command.
2. Ở bước 0, viết constitution theo prompt, chạy python kit.py done 0 "đã so quy tắc với prompt". Dừng. Người dùng xem và chỉnh constitution.md nếu cần, tự nhập kịch bản vào file có sẵn, đưa nguồn vào src/ và yêu cầu tiếp tục. Chỉ sau đó chạy python kit.py approve. Việc xem và điền kịch bản là thao tác của người dùng, không sinh thêm tài liệu từ skill.
3. Với NEXT 1–6, mỗi lần chỉ chạy một bước đúng thứ tự. Kiểm tra nội dung rồi ghi nhận bằng python kit.py done N "bằng chứng". Bước 5 cần thêm --version v01. Chạy tiếp nếu được giao dựng trọn quy trình. PASS chỉ xuất hiện sau khi đã xác nhận bước 6.
4. Nếu tài liệu bị sửa ở bước N, status trở lại N để kiểm tra lại file đã sửa, không tự ghi đè bản người dùng. Ghi nhận lại N sẽ làm mất hiệu lực các bước sau. Lệnh reset N mở lại bước N, giữ nguyên tệp trên đĩa. Chỉ dùng nếu cần làm lại bước đã qua. Đổi brief hoặc quy tắc cần duyệt lại. Sửa media được phát hiện theo tên, kích thước và thời gian sửa; nếu các thuộc tính này không đổi, dùng reset 1.
5. Lỗi QC giữ nguyên báo cáo FAIL và video của phiên bản đó. Chọn reset 1 nếu sai ý, 2 nếu sai nhận diện, 3 nếu chọn cảnh/cắt sai, 4 nếu thiếu task, 5 nếu dựng sai. Xuất bản mới v02, v03… Khi chỉ thiếu bằng chứng, giữ PENDING và tiếp tục trên báo cáo đang có.
6. .datvid/state.json lưu lịch sử điều phối và dấu vết để tiếp tục phiên sau. Mọi dữ liệu trung gian của Whisper, Remotion và FFmpeg nằm trong vùng tạm. File có sẵn trên đĩa không tự động chứng minh bước đã hoàn tất.
