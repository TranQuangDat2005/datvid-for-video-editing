# DatVid · CLI dựng video theo kịch bản

DatVid tạo dự án từ một lệnh. Người dùng chọn AI cho những bước viết tài liệu. Engine chạy Whisper, Remotion, FFmpeg tại máy và dừng để người dùng duyệt quy tắc ban đầu cùng video cuối.

## Dự án đã khởi tạo
Chạy datvid doctor, datvid tools install --dry-run, rồi datvid tools install nếu cần. Dùng datvid agent login codex (hoặc agent đã chọn). Chạy datvid run --prompt "Mô tả quy tắc". Xem script/constitution.md, điền script/overal-script.md, thêm ảnh và video vào src/ rồi chạy datvid resume --approve. Với dự án đã tạo, bỏ qua datvid init trong ví dụ dưới đây.

## Chọn agent


~~~powershell
datvid init . --ai codex
datvid agent set claude --step timeline-specify
datvid agent set gemini --step video-plan
datvid tools install --dry-run
datvid tools install
datvid agent list
datvid agent login claude
datvid agent login gemini
datvid run --dry-run
~~~

Lệnh trên minh họa một dự án mới. AI mặc định dùng cho bước chưa có cấu hình riêng. datvid agent set codex thay đổi mặc định. datvid resume --ai claude --step chỉ đổi tạm cho lần chạy này và dừng sau một bước. Claude dùng chế độ print, Gemini dùng headless plan + JSON, Codex dùng exec read-only. Cần CLI hỗ trợ những cờ đã chọn. Gemini mở giao diện tương tác để đăng nhập, đóng phiên sau khi đăng nhập xong. CLI có thể yêu cầu chấp nhận điều khoản, phí hoặc hạn mức riêng. Lệnh login khác nhau tùy nhà cung cấp. Chỉ cần đăng nhập những agent thực sự sử dụng. Không có chuyển nhà cung cấp ngầm khi lỗi.

## Cơ chế chạy
| Bước | Thực thi | Tệp chính |
|---|---|---|
| 0 | AI · constitution-build | script/constitution.md |
| Duyệt | Người dùng chỉnh quy tắc và nhập kịch bản | script/overal-script.md |
| 1 | AI · timeline-specify | script/timeline-spec.md |
| 2 | Whisper và FFprobe | script/transcript.json |
| 3 | AI · video-plan | script/plan.md |
| 4 | AI · edit-task-split | script/edit-task.md |
| 5 | Remotion và FFmpeg | output/v01/video.mp4 |
| 6 | Kiểm tra kỹ thuật và duyệt nội dung | output/v01/quality-check.md |

Bước 2 lấy mốc lời gốc. Bước 3 gửi transcript vào agent và lưu cấu hình JSON ngay trong plan.md. Bước 4 soạn checklist. Bước 5 dựng theo cấu hình có cấu trúc và kiểm tra sự tồn tại của checklist. CLI không tự biên dịch câu lệnh tùy ý trong checklist thành hiệu ứng. Renderer mẫu hỗ trợ ghép tuần tự, ảnh, tiêu đề, phụ đề trên hình và track trong MP4 khi có cue, chỉnh volume, contain và cover. Muốn có hiệu ứng mới cần bổ sung renderer. Audio rời, trộn nhạc và B-roll nhiều lớp chưa tích hợp. Bản tự động dùng xử lý cục bộ cho các bước 2, 5, 6. Tính năng nhận diện chỉ chạy trên video có audio. Không gửi video cho AI để xem.

### Duyệt và sửa
- WAIT_USER chờ duyệt constitution và kịch bản. --approve xác nhận cả hai tệp tại thời điểm đó. Không dùng cờ này khi chưa xem.
- Dùng datvid resume để chạy tiếp sau khi đã duyệt. --step chỉ chạy một bước. datvid status cho biết bước đang chờ. Không chạy song song các lệnh ghi cùng dự án.
- Nếu gặp tệp đã tồn tại, giữ và kiểm tra nó. Dùng datvid done N "bằng chứng" để xác nhận sau kiểm tra. Khi muốn sinh lại từ bước 3, chạy datvid reset 3 rồi datvid resume --replace. Cờ --replace áp dụng cho mọi bước được xử lý trong lần chạy, lưu bản cũ dưới .datvid/previous/. Thêm --step nếu chỉ muốn tạo lại một bước. Bản xuất mới được đặt mã v02, v03…
- WAIT_QC yêu cầu xem nghe video thật. Điền mốc và bằng chứng trong từng dòng của quality-check.md, thay trạng thái từng cảnh và RESULT bằng PASS chỉ khi đúng. Chạy datvid done 6 "mô tả kiểm tra thực tế". Khi sai, đánh dấu FAIL và quay về bước liên quan. CLI kiểm tra kỹ thuật lại trước khi nhận PASS.
- Công cụ không xử lý thay các yêu cầu thiếu dữ liệu, phản hồi BLOCKED, lỗi xác thực hoặc thiếu hạn mức. Sau khi khắc phục, chạy lại với cùng agent hoặc chỉ định agent khác.

## Bộ công cụ và quyền riêng tư

~~~powershell
datvid tools install --only agent --ai claude
datvid tools install --only ffmpeg whisper --model small
datvid tools install --only remotion
datvid tools install --skip-model
datvid doctor
~~~

Bộ cài ưu tiên Node >=22 kèm npm, FFmpeg và FFprobe sẵn trong PATH. Nếu thiếu, tải Node 22.x từ nodejs.org và so SHA256 theo manifest. Windows x64 dùng FFmpeg Essentials của Gyan có kiểm tra SHA256. Linux và macOS dùng gói npm @ffmpeg-installer và @ffprobe-installer theo nền tảng (nếu hệ thống chưa có sẵn). Whisper được cài từ PyPI trong venv riêng. Model tải khi cài trừ khi chọn --skip-model. Remotion và React cài theo package.json và tải trình duyệt qua CLI. Agent thiếu được lấy từ npm theo cấu hình. Chỉ thêm PATH trong tiến trình DatVid. Node, FFmpeg và agent có sẵn được dùng lại. Cần kết nối mạng để tải và xác thực. Thư mục .datvid/tools và node_modules chỉ dành cho máy hiện tại.

Chỉ chạy dự án và công cụ đáng tin cậy. Mỗi cuộc gọi AI có thể gửi prompt, quy tắc, kịch bản, tên file, thông số, transcript hoặc kế hoạch đến nhà cung cấp đã chọn. Agent chạy từ thư mục tạm với đầu vào qua stdin. Hãy kiểm tra chính sách tài khoản, các công cụ bổ trợ và quyền chia sẻ trước khi chạy. Không lưu khóa hoặc nội dung khách hàng trong Git. Chỉ dùng dry-run nếu chưa muốn gọi AI. Khi khởi tạo trong repo có .gitignore, DatVid giữ file cũ. Bổ sung src/, output/, .datkit/, .datvid/tools/, node_modules/ và tài liệu riêng tư vào quy tắc loại trừ theo nhu cầu.

## Windows, Linux và macOS
| Hệ điều hành | Nền tảng mục tiêu | Khi chưa có trong PATH |
|---|---|---|
| Windows | x64 | Node + npm dạng ZIP và FFmpeg Essentials |
| Linux | glibc x64, arm64 | Node + npm dạng tar.xz, FFmpeg và FFprobe theo CPU |
| macOS | Intel x64, Apple Silicon arm64 | Node + npm dạng tar.gz, FFmpeg và FFprobe theo CPU |

Trên Linux cần thư viện hệ thống cho trình duyệt Chromium, font và môi trường venv. Trên macOS có thể cần chấp thuận bảo mật hệ thống hoặc cài sẵn FFmpeg từ nguồn được phép. Không tự chạy sudo. Alpine/musl, Windows ARM và máy 32-bit chưa được xác nhận. Ưu tiên công cụ có sẵn. Tính khả dụng của agent, Whisper, trình duyệt và codec còn phụ thuộc bản phát hành cho từng nền tảng. Không đồng bộ node_modules hoặc .datvid/tools giữa các hệ điều hành. Cài lại công cụ trên mỗi máy.
