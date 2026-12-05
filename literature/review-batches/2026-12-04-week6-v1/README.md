# Museum Paper 1 · Lọc V1 theo Week 6

Phạm vi thăm dò dùng tiêu chí ngày 21/11 trong `scope-and-review-plan.md`. Lượt tháng 12 dùng điều kiện ngày của truy vấn cũ, từ 01/01/2016 đến 21/11/2026. Protocol tìm kiếm chính thức vẫn cần xác nhận. Thư mục này độc lập với danh mục 101 ứng viên tháng 11.

## Dữ liệu và khả năng chạy lại

Dùng Python 3.9+ và curl.exe trên Windows. Chạy lệnh từ thư mục chứa README. `export_openalex.py` đọc nguyên ba truy vấn trong gói Week 6, phân trang thường 100 dòng/trang và giữ JSON gốc. Riêng truy vấn miền được chia 2016–2020 và 2021–21/11/2026 để nằm trong giới hạn phân trang. Tên tệp là SHA-256 của URL. Chạy lại dùng các trang đã có. Dùng thư mục raw mới khi muốn kiểm lại chỉ số trên nguồn đã cập nhật. So sánh số ID thực xuất theo từng khoảng với số nguồn báo trong `run-log.txt`. Kiểm tra trạng thái của từng nguồn trước khi công bố số liệu.

```powershell
python export_openalex.py --archive ../../week6-paper1-closeout-2026-11-22.zip --out raw-pages
python merge_exports.py --raw raw-pages --out records-new.csv
python screen_v1.py prepare --input records-new.csv --size 24 --protocol scope-and-review-plan.md --out pilot-new
```

Khi có bản xuất các database khác, chuẩn hóa thành CSV với các trường `source,source_id,query_id,title,authors,year,doi,abstract`, rồi thêm `--csv file1.csv file2.csv` vào lệnh gộp. Bước gộp giữ xuất xứ từng truy vấn, ghép theo ID trong cùng nguồn, DOI hoặc tiêu đề + tác giả + năm. Những bản thiếu DOI và thiếu khóa thư mục đầy đủ được giữ riêng. Giữ nguyên bản xuất gốc của nhà cung cấp. Chạy pilot mới nếu đổi đầu vào hoặc tiêu chí.

## Quyết định V1 và kiểm chéo

Mẫu pilot dùng thứ tự tạo từ hàm băm trên record_id để có thể tái lập. Đọc tiêu đề và abstract theo tiêu chí đã ghi. Ghi `INCLUDE`, `EXCLUDE` hoặc `Unsure`, mã IC/EC và giải thích vào ba cột cuối của phiếu. Thiếu abstract chuyển Unsure. Bằng chứng về số liệu, số trang và truy cập toàn văn được xác minh ở V2. Bài INCLUDE và Unsure đi tiếp. Không gán nhãn bằng số từ khóa trùng.

Có thể đọc trực tiếp phiếu hoặc dùng `review_local.py` với mô hình chat đã cài cục bộ để tạo nhãn đề xuất và trích câu chứng cứ. Script kiểm ID và kiểm đoạn trích có thật trước khi xuất. Mô hình, tên endpoint và đầu ra là tham số rõ ràng. Chạy `python review_local.py --help` để xem cú pháp. Người đọc xác nhận phiếu trước khi dùng.

Một người khác điền phiếu pilot độc lập trước khi xem nhãn người đọc đầu. Nếu bất đồng, lưu các dòng được phân xử cùng lý do trong `pilot-adjudication.csv` với cùng cấu trúc. Lưu kết quả đánh giá rồi mới mở tập còn lại:

```powershell
python screen_v1.py evaluate --protocol scope-and-review-plan.md --out pilot-new
python screen_v1.py full --protocol scope-and-review-plan.md --out pilot-new
# Điền remaining.csv theo cùng tiêu chí.
python screen_v1.py publish --protocol scope-and-review-plan.md --out pilot-new
```

Khi hoàn tất, `02_after_screening_v1.csv` giữ metadata ban đầu, record_id và quyết định. `crosscheck-20pct.csv` là mẫu 20% bài EXCLUDE (làm tròn lên) để thành viên khác đọc độc lập theo Bước 10 của Week 6. Ghi bất đồng và xử lý vào search-log trước khi chốt. Việc kiểm độc lập toàn bộ **mẫu pilot** là cách đánh giá script trong lượt này. Week 6 yêu cầu kiểm 20% bài loại cho vòng lọc nói chung.


## Chạy tự động trên Windows

Mở PowerShell tại thư mục này và chạy `.\run_v1.ps1`. Script dùng lại các trang OpenAlex của ba truy vấn Week 6, tải tiếp nếu thiếu, khử trùng rồi tạo mẫu pilot 24 bài. Theo dõi bước hiện tại trong `v1-auto/status.json`. Dữ liệu làm việc của lần tự động hóa nằm trong `v1-auto/review`. Bản pilot thăm dò trước đó vẫn ở `pilot-openalex`.

Khi đã chọn mô hình, đặt biến môi trường rồi chạy lại cùng lệnh:

```powershell
$env:MUSEUM_V1_MODEL = 'ten-model-da-cai'
$env:MUSEUM_V1_URL = 'http://127.0.0.1:11434/v1/chat/completions'
.\run_v1.ps1
```

1. Model đọc mẫu pilot và lưu nhãn kèm mã IC/EC, giải thích, trích dẫn từ tiêu đề hoặc abstract. Người thứ hai điền phiếu trắng ghi trong `status.json` trước khi xem nhãn model.
2. Chạy lại lệnh để tính số đồng thuận và tạo phiếu phân xử khi có bất đồng. Báo cáo từng ID nằm trong `review/pilot-evaluation.json`. Đọc báo cáo trước khi quyết định mở lượt toàn bộ.
3. Khi chấp nhận pilot, chạy `.\run_v1.ps1 --full`. Các nhãn đã xử lý được lưu để tiếp tục sau gián đoạn. Chạy lại với cùng tham số ở các lần tiếp theo. Mọi bản ghi thiếu abstract nhận Unsure.
4. Script tạo `02_after_screening_v1.csv`, lấy mẫu 20% bài EXCLUDE và chuẩn bị phiếu trắng. Sau khi thành viên khác điền phiếu, chạy lại với `--full` để ghi số bất đồng. Những dòng có bất đồng xuất hiện trong phiếu phân xử. Bản sau kiểm chéo có tên `02_after_screening_v1_audited.csv`.

Dùng `--work thu-muc-moi` khi thay đổi model, tiêu chí hoặc đầu vào. Dùng `--input duong-dan.csv` cho một bản xuất đã gộp và khử trùng. Quy trình này bao phủ V1 của Museum Paper 1. Với bộ dữ liệu hiện tại, phạm vi là OpenAlex và ngày dừng tìm kiếm 21/11/2026.
