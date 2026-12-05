# Kiểm chất lượng lọc V1 · Museum Paper 1

Kết luận **chưa đạt để chạy toàn bộ**. Đã rà 27/27 kết quả gồm 24 bài ngẫu nhiên và 3 đối chứng. Tài liệu chuẩn là mục IC-P/IC-I, EC-O/EC-N trong scope-and-review-plan.md đã được người dùng xác nhận cho pilot. Ở V1, chỉ loại khi tác vụ ngoài phạm vi rõ ràng. Nhánh phương pháp cho phép bài ngoài miền trực tiếp đánh giá support, sufficiency, citations, conflict hoặc abstention của QA có nguồn. P/I/C/O của thí nghiệm Museum không phải điều kiện bắt mọi bài tổng quan dùng hiện vật tiếng Việt.

## Kết quả đối chiếu từng dòng

| Phát hiện | Số |
|---|---:|
| Giữ nhãn model sau rà AI | 23/27 |
| Đề nghị đổi nhãn | 4/27 |
| Trong đó EXCLUDE → INCLUDE | 1 (ALCE) |
| Trong đó EXCLUDE → Unsure | 3 (ARTEMIS, EVisRAG, FBV-KGQA) |
| Giữ EXCLUDE nhưng tác vụ trong lý do bị mô tả sai | 1 (Chinese NER/BERT) |

Bảng audit-27.csv ghi đầy đủ nhãn trước, nhãn đề nghị, mã tiêu chí và giải thích. Đây là rà AI trong cùng chat, đã nhìn nhãn và báo cáo trước. Chưa có nhãn chuẩn con người độc lập. Tỷ lệ 23/27 là số nhãn được giữ trong lượt rà này. Nó chưa đủ cơ sở làm accuracy cho bộ dữ liệu 16.609 bài. Mẫu đối chứng được chọn có chủ đích và chưa đủ để tính recall đại diện.

### Các trường hợp cần đổi

- **ALCE → INCLUDE V1.** Abstract nêu rõ questions + retrieval corpora, generating answers with citations và đo citation quality. Model loại chỉ vì thiếu miền bảo tàng tiếng Việt, trái nhánh đối chiếu phương pháp của scope.
- **ARTEMIS → Unsure.** Có QA dựa trên corpus nguồn, so context tổng hợp với raw chunks và báo answerability. Cần toàn văn xác định đây là completeness, coverage hay sufficiency. Nhãn Unsure bảo toàn bài cho V2.
- **EVisRAG → Unsure.** Có grounded VQA, evidence localization và giảm hallucination. Cần xem khả năng áp dụng hoặc vai trò đối chiếu đa phương thức. Chưa kết luận nó đủ tiêu chí empirical included cho Museum.
- **FBV-KGQA → Unsure.** Có kiểm ảnh hưởng của evidence path và human traceability. Graph/KG nằm ở hồ sơ đối chiếu hoặc tương lai theo scope, cần phân định vai trò sau toàn văn.
- **Chinese NER → giữ EXCLUDE, sửa lý do.** Abstract mô tả nhận dạng thực thể trong văn bản với BERT-BiLSTM-CRF. Model gọi là nhận dạng ảnh. Lý do đúng là NER độc lập ngoài QA/support.

## Kiểm kỹ thuật và khả năng truy vết

27/27 dòng cuối giữ đúng ID, nguồn metadata và nhãn thuộc bộ cho phép. 27/27 quote tìm được nguyên văn trong tiêu đề hoặc abstract. Đoạn trích tồn tại chỉ chứng minh tính nguyên văn. Nội dung suy luận từ đoạn trích vẫn có thể sai như bài NER.

Lượt thử đầu gặp lỗi IC-E ở V1 và đổi chữ hoa trong quote. Lượt v2 có một lỗi JSON/engine, đã chạy lại thành công; bản thử hỏng được giữ riêng. Chuỗi 27 đầu ra cuối qua kiểm cấu trúc.

Thiết kế pilot còn thiếu ca thử. Mẫu 24 đều có abstract, 21 bài được lượt rà này đề nghị EXCLUDE và 3 Unsure. Cần thêm các bài phù hợp ngoài miền, các bài sát ranh, bài thiếu abstract và các phiên bản trùng. Ba đối chứng hiện mới kiểm được 2 bài cùng miền và 1 phương pháp ngoài miền. Model giữ 2 bài cùng miền, loại ALCE, cho thấy thiên lệch theo miền.

## Cách xử lý sau audit

Hiệu chỉnh hướng dẫn để model xét hai nhánh eligibility riêng và ghi bằng chứng cho từng nhánh, rồi chạy pilot mới có bài phù hợp ngoài miền và các ca sát ranh. Bài thiếu thông tin đi Unsure. Đánh giá lại trên mẫu mới chưa dùng để sửa prompt. Người thứ hai kiểm chéo 20% bài bị loại theo Week 6 và ghi bất đồng trước khi chốt. Lượt rà này giữ nguyên kết quả model, chỉ bổ sung nhãn đề nghị vào bảng audit.
