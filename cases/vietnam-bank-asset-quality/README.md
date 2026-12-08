# Chất lượng tài sản và dự phòng · Ngân hàng Việt Nam

[Dashboard và số liệu](https://susayold.github.io/credit-portfolio-monitoring/cases/vietnam-bank-asset-quality/) · [Memo phân tích](RISK_MEMO.md) · [Danh mục BCTC sử dụng](data/sources.csv) · [Nhật ký tìm nguồn](data/research_register.csv)

Case giám sát nợ nhóm 2, nợ nhóm 3–5 và dự phòng cho vay bằng **số liệu đã công bố**. Phạm vi chính là BCTC hợp nhất lập theo chuẩn mực và chế độ kế toán áp dụng tại Việt Nam. Mỗi dữ kiện có mã tài liệu và trang PDF. Báo cáo có bảng so sánh theo ngày, diễn biến theo ngân hàng và cầu nối dự phòng theo đúng khoảng thời gian nguồn công bố.

## Câu hỏi nghiệp vụ

- Tỷ lệ nhóm 3–5 thay đổi vì số dư nợ xấu thay đổi hay vì quy mô danh mục thay đổi?
- Số dư dự phòng cuối kỳ tăng hay giảm do trích lập, sử dụng hay điều chỉnh khác?
- Hai tỷ lệ gần giống nhau trên công bố có cùng tử số, mẫu số và phạm vi hợp nhất?
- Số kỳ trước có được trình bày lại và có khớp với đầu kỳ của cầu nối dự phòng?

## Bộ dữ liệu

| Tệp | Nội dung |
| --- | --- |
| [sources.csv](data/sources.csv) | Mã ngân hàng, ngày BCTC, tình trạng báo cáo, nơi đăng, URL, số trang, dung lượng và SHA-256 của PDF tải để kiểm tra. |
| [loan_snapshots.csv](data/loan_snapshots.csv) | Số dư từng nhóm 1–5, khoản cho vay được trình bày ngoài năm nhóm, tổng cho vay gộp, dự phòng chung/cụ thể/khác và trang thuyết minh. |
| [provision_flows.csv](data/provision_flows.csv) | Dòng đầu kỳ, trích hoặc hoàn nhập ròng, sử dụng, điều chỉnh và cuối kỳ theo từng cấu phần. Có ngày bắt đầu/kết thúc, các trang PDF và phân biệt dòng tổng công bố với dòng tổng cộng từ cấu phần. |
| [vib_scope.csv](data/vib_scope.csv) | Cấu phần mẫu số VIB và tỷ lệ công bố tại ba mốc. |
| [restatements.csv](data/restatements.csv) | Đối chiếu số cuối 2025 của Vietcombank giữa BCTC năm và số trình bày lại trong quý III/2026. |
| [research_register.csv](data/research_register.csv) | Kết quả truy cập nguồn và trạng thái tiên quyết để đưa vào panel. BCTC thu thập thêm chỉ đi vào dashboard sau khi xác minh bảng và phạm vi. |
| [kpis.csv](kpis.csv), [provision_reconciliation.csv](provision_reconciliation.csv), [vib_denominator_reconciliation.csv](vib_denominator_reconciliation.csv) | Kết quả có thể tái tạo. Các tệp kết quả dùng **đồng VND**. Tệp đầu vào giữ đơn vị nguồn theo `source_unit` trong danh mục BCTC, gồm VND và triệu VND. |

**Thu thập.** Ưu tiên trang quan hệ nhà đầu tư hoặc HOSE. Khi dùng bản lưu của Vietstock, tài liệu là BCTC do ngân hàng lập, nơi tải được ghi rõ. Trang PDF là chỉ số từ 1 trong tệp tải, có thể khác số in trên trang. Chỉ công bố dữ kiện tổng hợp đã trích và đường dẫn. Các PDF và ảnh OCR phục vụ đối chiếu nằm ngoài repo.

**Loại báo cáo.** Giữ số hợp nhất, kiểm tra ngày và cột so sánh trước khi đọc. Các bản tra cứu do ngân hàng công bố được lưu đúng mã tài liệu và kiểm tra trong phạm vi những thuyết minh được dùng. Kỳ quý có thể có hoặc không có báo cáo soát xét kèm theo. Cột so sánh trình bày lại của VCB và TPB được ghi chú ở điểm dữ liệu tương ứng. Chuỗi không nội suy kỳ thiếu.

## Phương pháp

| Chỉ tiêu | Định nghĩa |
| --- | --- |
| Cho vay gộp | Tổng cho vay khách hàng theo nguồn. Khớp tổng nhóm 1–5 cộng khoản cho vay nằm ngoài bảng phân nhóm. |
| Tỷ lệ nhóm 2 / nhóm 3–5 | Số dư nhóm 2 / tổng năm nhóm hoặc tổng nhóm 3–5 / tổng năm nhóm. Khoản ký quỹ và ứng trước đứng ngoài năm nhóm ở nguồn nằm ngoài mẫu số chính. MB xác định cho vay ký quỹ/ứng trước tại MBS trong nhóm 1, case đánh dấu và giữ nguyên mẫu số được trình bày. CSV có thêm tỷ lệ trên toàn bộ cho vay gộp. |
| Bao phủ nhóm 3–5 | (Dự phòng chung + dự phòng cụ thể cho vay) / số dư nhóm 3–5. Dự phòng cho vay ký quỹ được loại khỏi tử số khi thuyết minh trình bày một cấu phần riêng. CSV cũng giữ tỷ lệ lấy tổng dự phòng cho vay làm tử số. |
| Biến động nợ nhóm 3–5 | So với quan sát liền trước của cùng ngân hàng và mã phạm vi. Gọi N là số dư nhóm 3–5, G là tổng năm nhóm. Phần thay đổi số dư là (N mới − N cũ)/G cũ. Phần thay đổi mẫu số là N mới/G mới − N mới/G cũ. Cộng chính xác trước làm tròn. |
| Cầu nối dự phòng | Cuối kỳ = đầu kỳ + trích lập ròng − sử dụng + điều chỉnh có dấu. Hoàn nhập mang dấu âm. Sử dụng biểu diễn bằng số dương, thực hiện trừ trong công thức. Khoản chênh lệch tỷ giá, điều chỉnh kiểm toán và các dòng điều chỉnh khác giữ nguyên dấu theo nguồn. |
| Mẫu số mở rộng của VIB | Tổng cho vay khách hàng, mua nợ, chứng khoán đầu tư đủ điều kiện và tiền gửi/cho vay TCTD đủ điều kiện theo đúng phạm vi Thuyết minh 44.1. Dùng tổng đó để tái lập tỷ lệ công bố sau làm tròn. |

Nguồn pháp lý để đọc thuyết minh gồm [Thông tư 31/2024/TT-NHNN](https://vanban.chinhphu.vn/?docid=210625&pageid=27160), [Thông tư sửa đổi 37/2025/TT-NHNN](https://vanban.chinhphu.vn/?docid=215867&pageid=27160) và [Nghị định 86/2024/NĐ-CP](https://vanban.chinhphu.vn/?docid=210640&pageid=27160). Số dư giữa hai mốc cho phép phân tích thay đổi ròng. Muốn đo chuyển nhóm, nợ xấu hình thành mới, hoặc giải thích ảnh hưởng một khách hàng/tài sản bảo đảm cần dữ liệu cấp khoản vay và nhật ký xử lý. Dư nợ nhóm 3–5 cũng khác DPD 90+ của case khoản vay mô phỏng. Case này dùng dự phòng cho vay theo BCTC Việt Nam và không tái tính IFRS 9 ECL.

## Chạy lại

Từ thư mục gốc, dùng Python 3.11+ và SQLite đi kèm Python. Build chạy offline từ CSV đã đối chiếu.

```bash
python -B cases/vietnam-bank-asset-quality/build.py
python -B cases/vietnam-bank-asset-quality/build.py --check
python -B -m unittest discover -s cases/vietnam-bank-asset-quality -p "test_*.py"
```

[analysis.sql](analysis.sql) dựng bảng so sánh và kiểm tra cầu nối bằng số nguyên. Build kiểm khóa ngân hàng–kỳ, trang PDF hợp lệ, phân rã theo nhóm và cấu phần, số cuối kỳ khớp snapshot, số đầu kỳ khớp snapshot ngày liền trước khi cả hai có mặt, và tái lập tỷ lệ VIB theo số đã công bố. So sánh phiên bản đầu vào theo SHA-256 trước khi thay tài liệu.
