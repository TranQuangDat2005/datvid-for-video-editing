# Hợp đồng dữ liệu của transcript.json
Ghi duy nhất một đối tượng JSON UTF-8. unit là seconds. language là mã ngôn ngữ. sources chứa mỗi video một lần, tên tương đối từ src/. Theo từng nguồn, status là speech, no-audio hoặc no-speech. segments chứa mốc gốc start, end, text, words nếu có. Nguồn không lời có segments rỗng. Không chép nội dung từ ví dụ vào kết quả thật.
<!-- Ví dụ
{"unit":"seconds","language":"vi","sources":[{"src":"lead.mp4","status":"speech","segments":[{"start":2,"end":4.17,"text":"Xin chào cả nhà!","sceneHints":["S01"]},{"start":8.5,"end":11.33,"text":"Hôm nay chúng ta cùng bắt đầu.","sceneHints":["S02"]}]}]}
-->
