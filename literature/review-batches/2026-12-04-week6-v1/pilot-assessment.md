# Pilot V1 · Museum Paper 1 · 04/12/2026

**Quyết định: giữ kết quả ở mức pilot OpenAlex.** Nhóm đã có dữ liệu để kiểm chéo. Mẫu ngẫu nhiên tập trung vào bài ngoài phạm vi, chưa có nhãn người đọc độc lập để đo bất đồng hoặc ước lượng lỗi loại nhầm. Việc lọc toàn bộ chưa bắt đầu.

## Kiểm đầu vào theo Week 6

- Dùng ba truy vấn OpenAlex trong hồ sơ Week 6. Giữ bộ lọc từ 01/01/2016 đến 21/11/2026. Đây là lần xuất mới ngày 04/12, theo phạm vi thăm dò đã xác nhận.
- Truy vấn miền: 10.827/10.827 ID. Truy vấn độ đủ: 4.065/4.065. Truy vấn trích dẫn: 2.326/2.326. Cộng 17.218 lượt bản ghi–truy vấn. Có 174 trang JSON hợp lệ. Xem raw-pages/*/run-log.txt và source-attempts.csv.
- Đối chiếu số nguồn báo ở API với số ID thực xuất cho từng truy vấn. Chạy lại từng truy vấn cho cùng số đếm. Kiểm 5 bản ghi ngẫu nhiên từ các trang đầu, cả 5 khớp tiêu đề, năm và DOI ở endpoint chi tiết của nguồn. Các kết quả ở verification/checks.csv. Chưa đối chiếu tổng hit qua giao diện web độc lập.
- Có 16.613 OpenAlex ID riêng. Gộp thêm các biểu diễn khớp DOI hoặc khóa thư mục cho ra 16.609 dòng. 15.733 dòng có abstract và 876 dòng thiếu. 160 dòng có cùng khóa tiêu đề–tác giả–năm nhưng DOI xung đột; giữ riêng với version_check=CONFLICTING_DOI để rà phiên bản trước số liệu chính thức.
- Chỉ OpenAlex hoàn tất cho ba truy vấn đã chạy. IEEE Xplore trả HTTP 418, ACM DL 403, Semantic Scholar 429 cả khi thử lại. Đợt 10 dòng lịch sử và catalog 101 không được cộng vào bản xuất mới.

## Pilot và đánh giá

Lấy 24 bản ghi theo thứ tự SHA-256 trên ID trong tập đã khử trùng. Cả 24 đều có abstract. Codex đọc riêng từng tiêu đề và abstract, dùng phạm vi đã xác nhận, ghi nhãn đề xuất, mã IC/EC và lý do từng dòng vào pilot-openalex/pilot.csv. Đây là lượt đọc AI đầu, chưa kiểm độ đồng thuận với người. Tập kết quả này phản ánh cách đọc của Codex trong phiên, chưa đo chất lượng của một mô hình cài cục bộ khác.

| Nhãn | Số | Cách xử lý |
|---|---:|---|
| INCLUDE | 0 | Mẫu ngẫu nhiên chưa kiểm được độ nhạy đối với bài nên giữ. |
| Unsure | 3 | Giữ ARTEMIS, EVisRAG và FBV-KGQA để kiểm định nghĩa answerability hoặc khả năng áp dụng phép đo hỗ trợ bằng chứng sang QA văn bản. |
| EXCLUDE | 21 | Mỗi dòng ghi lý do EC-O cụ thể. Ví dụ HSGM đo parsing/trích xuất, còn AVeriTeC làm fact-checking tuyên bố độc lập. |

Để kiểm xem bộ truy vấn có lấy được tài liệu gần RQ, đối chiếu riêng bốn bài đã biết. Tìm được MuseRAG++, Vichat/ViCH-QA và ALCE. Đọc abstract của cả ba cho nhãn đề xuất INCLUDE (seed-controls.csv). P055 Sufficiency-Gated RAG chưa khớp theo tiêu đề hoặc DOI trong bản xuất này; cần rà phiên bản/ngày và nhánh tham chiếu. Ba đối chứng dương được chọn có chủ đích nên không cộng vào mẫu 24 và không dùng để suy ra recall.

### Điều kiện trước khi mở phần còn lại

1. Người đọc độc lập ghi phiếu pilot-independent.csv trước khi xem nhãn Codex. Quy trình Week 6 yêu cầu thành viên khác đọc lại 20% bài bị loại; pilot-exclusion-check.csv đã chọn sẵn 5/21 bài loại. Quy trình pilot của script so toàn bộ 24 nếu đánh giá độ đồng thuận.
2. Chạy evaluate để ghi số bất đồng. Nếu có, ghi quyết định sau trao đổi và lý do trong pilot-adjudication.csv. Nếu phải đổi tiêu chí, lấy lại pilot trên phiên bản đã sửa. Chưa có cơ sở báo precision, recall hoặc kappa cho pilot hiện tại.
3. Giải quyết các xung đột định danh ảnh hưởng tới mẫu số. Khi có bản xuất bổ sung từ các database khác, hợp nhất và khử trùng lại rồi lấy pilot trên tập đó. Tập OpenAlex hiện chỉ được xác nhận cho pilot thăm dò.
