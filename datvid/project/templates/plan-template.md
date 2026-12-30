# Kế hoạch dựng • {{Tên}}
## Quyết định nội dung
{{Mục tiêu, lựa chọn lời đã đối chiếu, khác biệt với dự kiến, cách đáp ứng quy tắc và tổng thời lượng.}}
| ID | Nguồn và mốc gốc | Mốc bản dựng | Lời giữ / bỏ và lý do | Bố cục, chuyển cảnh, hiệu ứng | Tiếng và chữ | Cách kiểm |
|---|---|---|---|---|---|---|
| S01 | {{nguồn}} | {{đích}} | {{lời}} | {{hình}} | {{âm thanh}} | {{tiêu chí}} |

## Thông số và phương pháp
{{Kích thước, FPS, fit/crop, font, cỡ, màu, lề, điểm cắt, motion, tiếng, gain, sample rate, caption, codec, CRF. Ghi cả yêu cầu ngoài khả năng mẫu và cách triển khai.}}
## Dữ liệu dựng
Thay nội dung dưới đây bằng JSON thật. Dùng số frame ở FPS đích, bắt đầu từ 0, loại trừ mốc cuối. Các mốc caption tính từ đầu clip. Khối này nằm trong cùng tài liệu.
~~~json
{{cấu hình dựng}}
~~~
## Nghiệm thu
{{Cách đo, mốc cần nghe kỹ, tiêu chí khớp đặc tả, rủi ro.}}
<!-- Ví dụ minh họa. Hai đoạn liền nhau. 90 + 120 frame = 7 giây. Câu thứ hai xuất hiện tại (90+15)/30 = 3,5 giây.
{
  "width": 1080,
  "height": 1920,
  "fps": 30,
  "fit": "contain",
  "font": "Arial",
  "fontSize": 56,
  "bottom": 230,
  "color": "#ffffff",
  "background": "#101820",
  "crf": 18,
  "sampleRate": 48000,
  "audio": true,
  "clips": [
    {
      "id": "S01",
      "src": "lead.mp4",
      "inFrame": 60,
      "frames": 90,
      "volume": 1,
      "title": "Mở đầu",
      "captions": [
        {
          "start": 0,
          "end": 65,
          "text": "Xin chào cả nhà!"
        }
      ]
    },
    {
      "id": "S02",
      "src": "lead.mp4",
      "inFrame": 240,
      "frames": 120,
      "volume": 1,
      "title": "",
      "captions": [
        {
          "start": 15,
          "end": 100,
          "text": "Hôm nay chúng ta cùng bắt đầu."
        }
      ]
    }
  ]
}
-->
