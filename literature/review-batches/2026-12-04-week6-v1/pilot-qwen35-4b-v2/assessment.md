# Pilot Qwen3.5-4B · Museum Paper 1 · 04/12/2026

Kết luận pilot **chưa đạt để chạy toàn bộ**. Cấu hình hiện tại loại bài phương pháp ngoài bảo tàng dù scope cho phép dùng chúng để đối chiếu. ALCE là trường hợp loại nhầm rõ ràng.

## Kết quả

- Đã xử lý 24/24 bài trong mẫu ngẫu nhiên cũ. Tất cả nhận EXCLUDE. Các hàng giữ metadata, ID, nhãn, lý do và chứng cứ ở pilot-model.csv.
- Khớp 21/24 nhãn với lượt đọc Codex trước. ARTEMIS, EVisRAG và FBV-KGQA được lượt trước giữ Unsure nhưng model loại vì khác miền. Đây là so sánh hai lượt AI, chưa có nhãn con người độc lập để báo accuracy.
- Ba đối chứng được chọn riêng theo catalog. MuseRAG++ và ViCH-QA nhận INCLUDE. ALCE nhận EXCLUDE, trái với phạm vi đối chiếu citation-support. Chỉ giữ đúng 2/3 đối chứng. Mẫu chọn có chủ đích này chưa đại diện để suy ra recall.
- Trung vị 36.0 giây/bài. Tổng thời gian các yêu cầu thành công khoảng 17.4 phút, chưa gồm thời gian tải model, các yêu cầu hỏng và nạp lại. Nếu tốc độ này giữ nguyên, 15.733 abstract cần khoảng 6.5 ngày chạy liên tục, chưa tính kiểm chéo và thử lại.

## Cấu hình và phục hồi

Qwen3.5:4b Q4_K_M, 4.2B, digest d8b0f5e9760cd1682034f292d7ef72ec46f432149be0df7574bf2d6e92e38c04. CPU trên máy 16 GB RAM. temperature=0, think=false, num_ctx=8192, num_predict=450. Model ở D:/AI/Ollama/models.

Lượt thử đầu ở pilot-qwen35-4b không qua kiểm vì model loại theo IC-E ở V1 và đổi chữ hoa của đoạn trích. Lượt v2 thêm thứ tự xét tác vụ trước và JSON schema. Model vẫn hiểu quá hẹp phạm vi phương pháp.

Ở bài 16, đầu ra JSON bị cắt và engine Ollama ngắt. Khôi phục từ 15 kết quả đã lưu, dùng tiêu đề nguyên văn làm quote dự phòng cho bài lỗi. Toàn bộ 24 kết quả cuối qua kiểm ID, enum nhãn, mã tiêu chí và trích dẫn nguồn. Giữ phản hồi hỏng trong các tệp invalid để đối soát.

## Bước sau pilot

Cần hiệu chỉnh cách mô tả nhánh phương pháp S3 và thử lại cùng các đối chứng, hoặc dùng model khác trước khi cân nhắc toàn bộ. Người thứ hai kiểm mẫu bài bị loại theo Week 6. Chưa có kết quả kiểm chéo con người trong lượt này. Việc chạy toàn bộ đang dừng ở pilot.
