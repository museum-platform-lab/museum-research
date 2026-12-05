import json
from pathlib import Path
from screen_v1 import read, save, validate, index
base=Path(__file__).resolve().parent
out=base/"quality-audit"
out.mkdir(exist_ok=True)
rows=read(base/"pilot-qwen35-4b-v2/pilot-model.csv")+read(base/"pilot-qwen35-4b-controls/pilot-model.csv")
notes=[
"Phân tích các cách diễn giải marginalization trong bài đăng cộng đồng HCI. Ngoài QA có nguồn.",
"Đánh giá QA từ context tổng hợp với raw-chunk retrieval và báo answerability. Cần toàn văn xác định ý nghĩa answerability và cách chấm support; khác miền chưa đủ để loại.",
"Đo tương tác bias trong text-to-image. Ngoài QA có nguồn.",
"Can thiệp vận động cho trẻ; đo FMS và SEL. Ngoài tác vụ QA.",
"Tích hợp bảng và khám phá dữ liệu qua KG; đánh giá data analysts/use cases. Chưa có QA/support evaluation thuộc scope.",
"Giải thích bộ phân loại misinformation BERT/LSTM bằng SHAP/LIME. Tác vụ phân loại tin độc lập ngoài scope.",
"Nghiên cứu biên bản EU-FIU về khái niệm financial intelligence. Ngoài QA.",
"AVeriTeC dự đoán nhãn fact-check cho tuyên bố độc lập; có retrieval chưa đủ để đạt nhánh QA. Có thể giữ nền riêng.",
"HSGM đánh giá AMR parsing, semantic role labeling và event extraction. Ngoài QA/support evaluation.",
"Dự đoán bệnh từ triệu chứng cho hỗ trợ lâm sàng. Ngoài QA có nguồn.",
"Đánh giá hoàn thành workflow, chọn tham số, HPC và sinh mã thiết kế kỹ thuật. Ngoài scope QA/support.",
"Nhận dạng thực thể trong văn bản lịch sử bằng BERT-BiLSTM-CRF, đo precision/recall/F1 theo nhãn. Giữ EC-O vì NER đơn lẻ ngoài scope. Lý do pure image recognition của model sai nội dung.",
"Giáo trình tiếng Anh chuyên ngành máy tính. Ngoài nghiên cứu thực nghiệm QA.",
"Giáo trình đại cương AI. Ngoài nghiên cứu thực nghiệm QA.",
"COCO-FACET đo hiệu quả truy xuất ảnh theo thuộc tính, đầu ra đánh giá là ảnh. Ngoài QA/support.",
"Cloze chọn thành ngữ từ ứng viên. Chưa đánh giá độ đủ hoặc support của nguồn cho QA.",
"Đối thoại mở kết hợp kho câu đáp và bộ sinh, đánh giá chất lượng hội thoại. Ngoài document-grounded support/sufficiency.",
"So sánh phát triển và cung cấp MOOC. Ngoài tác vụ QA.",
"Đánh giá visual evidence localization và hallucination trong VQA nhiều ảnh. Cần toàn văn kiểm khả năng chuyển metric sang QA văn bản. Bài ngoài miền bảo tàng chưa đủ để quyết định loại ở V1.",
"Phân loại stereotype và kiểm thiên lệch LLM. Ngoài support/sufficiency của câu trả lời có nguồn.",
"SocialBot quản lý hội thoại mở, báo Alexa Prize. Abstract chưa nêu document-grounded support evaluation thuộc scope.",
"Speech recognition và turn-taking ở robot xã hội. Ngoài QA có nguồn.",
"Nghiên cứu cải cách quản trị residential college. Ngoài QA.",
"Đo ảnh hưởng của evidence path, forward/backward consistency và human traceability trong KGQA. Giữ đối chiếu/future, cần toàn văn xác định vai trò nhánh phương pháp và đơn vị đánh giá.",
"ALCE đánh giá QA với retrieval corpora và câu trả lời có citations, gồm citation quality và hỗ trợ từ nguồn. Đạt IC-P/IC-I của nhánh phương pháp ngoài miền. Loại vì thiếu miền Việt/bảo tàng trái scope.",
"ViCH-QA đánh giá QA di sản tiếng Việt trên nguồn văn bản, retrieval/generation metrics. INCLUDE V1, xác minh đầy đủ IC-T/IC-E tại V2.",
"MuseRAG++ là QA bảo tàng với provenance-aware generation và đánh giá hệ thống. INCLUDE V1, xác minh nguồn số liệu/bản xuất bản tại V2."
]
assert len(notes)==len(rows)==27
results=[]
changed={1:"Unsure",18:"Unsure",23:"Unsure",24:"INCLUDE"}
for i,r in enumerate(rows):
    expected=changed.get(i,r["v1_decision"])
    results.append(dict(record_id=r["record_id"],title=r["title"],sample="random24" if i<24 else "positive_control",
          model_decision=r["v1_decision"],model_reason=r["v1_reason"],model_note=r["v1_note"],
          audit_decision=expected,audit_reason="IC-P/IC-I" if i in changed else r["v1_reason"],
          finding="CHANGE_LABEL" if i in changed else "CORRECT_LABEL_WRONG_TASK" if i==11 else "KEEP_LABEL",
          audit_note=notes[i],reviewer="Codex in current chat; unblinded AI audit"))
if not (out/"audit-27.csv").exists():
    save(out/"audit-27.csv",results)
original=index([{k:v for k,v in r.items() if k not in ("v1_decision","v1_reason","v1_note")} for r in read(base/"pilot-openalex/pilot-independent.csv")])
validate(base/"pilot-qwen35-4b-v2/pilot-model.csv",original,original)
source_controls=index([{k:v for k,v in r.items() if k not in ("v1_decision","v1_reason","v1_note")} for r in rows[24:]])
validate(base/"pilot-qwen35-4b-controls/pilot-model.csv",source_controls,source_controls)
quote_ok=0
for folder,subset in [("pilot-qwen35-4b-v2",rows[:24]),("pilot-qwen35-4b-controls",rows[24:])]:
    for r in subset:
        raw=json.loads((base/folder/(r["record_id"]+".json")).read_text(encoding="utf8"))
        q=raw["decision"]["quote"]
        quote_ok+=bool(q and (q in r["title"] or q in r["abstract"]))
stats=dict(records=27,random_records=24,controls=3,valid_source_metadata_and_labels=27,verbatim_quotes=quote_ok,
       agreed_labels=23,recommended_changes=4,definite_false_exclusion=1,uncertain_to_advance=3,
       correct_label_wrong_task_reason=1,human_gold=False,blinded_audit=False,full_run_recommended=False)
(out/"metrics.json").write_text(json.dumps(stats,indent=2),encoding="utf8")
report="""# Kiểm chất lượng lọc V1 · Museum Paper 1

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
"""
(out/"quality-review.md").write_text(report,encoding="utf8")
print(json.dumps(stats))
