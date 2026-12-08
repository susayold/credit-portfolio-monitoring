# SME Credit Risk Data Mart & Limit Monitoring

Case mô phỏng giám sát **hạn mức vốn lưu động quay vòng cho doanh nghiệp**. SQL tái lập dư nợ từ giao dịch và kiểm tra hạn mức tại ngày chốt. Power BI phân biệt vi phạm đã xác nhận với hồ sơ bị chặn để đối soát, rồi cho phép truy vết đến dòng nguồn.

## Kết quả kỳ 30/11/2026

| Hồ sơ | Bản chốt gốc | Bản trình lại | Hành động |
| --- | --- | --- | --- |
| **F001** | 65 tỷ VND dư nợ trên 60 tỷ hạn mức, khớp số kiểm soát | **Vượt 5 tỷ VND** | QLRR chuyển Vận hành xử lý vi phạm và xác minh lần giải ngân ngày 23/11. |
| **F002** | 56 tỷ VND dư nợ sổ nghiệp vụ, lệch 12 tỷ so với kiểm soát, chặn vì dữ liệu | **44/50 tỷ VND**, khớp sau khi nhận khoản thu gốc đến muộn | Vận hành dữ liệu đối soát và trình lại. QLRR duy trì theo dõi vì sử dụng 88% hạn mức. |
| **F003** | 15 tỷ VND dư nợ, 36 DPD | **Đưa 15 tỷ VND vào PAR30** | QHKH xác minh lịch thu gốc. |

Một dòng phát lại của giao dịch giải ngân F002 xuất hiện hai lần ở nguồn và chỉ được tính một lần. Bản chốt gốc vẫn được lưu. Bản trình lại có **434,63 tỷ VND dư nợ**, **một vi phạm xác nhận** và **PAR30 3,45%**. [Memo xử lý cảnh báo](RISK_MEMO.md)

## Mở Power BI

1. Tải [SME_Limit_Monitoring.pbix](SME_Limit_Monitoring.pbix) và mở bằng Power BI Desktop. Bản PBIX đã nạp sẵn dữ liệu mô phỏng.
2. Ở **Tổng quan kỳ chốt**, kiểm tra 30/11. `ORIGINAL` có trạng thái `HOLD` và để trống các KPI phát hành. `RESTATED` có trạng thái `READY`.
3. Ở **Điều tra cảnh báo**, lọc ngày `2026-11-30` và `F002`. Bấm dòng `ORIGINAL` để thấy `SRC00004` là dòng phát lại và `SRC00005` đến sau cutoff. Bấm dòng `RESTATED` để thấy khoản thu gốc đi vào số dư. Thực hiện lại với `F001` để đối chiếu hai khế ước và quyết định hạn mức `QD-F001-02`.

Để sửa bản nguồn, giữ nguyên cấu trúc thư mục `powerbi/` và mở [SME_Limit_Monitoring.pbip](powerbi/SME_Limit_Monitoring.pbip) bằng Power BI Desktop hỗ trợ PBIR và TMDL. Chọn **Refresh** ở lần mở dự án nguồn đầu tiên. Build Python nhúng các bảng SQL vào mô hình. Khi chạy lại pipeline, mở lại PBIP, làm mới và lưu PBIX mới nếu cần.

## Dữ liệu và quy tắc

- **Phạm vi.** 40 khách hàng, 42 hạn mức, 153 khế ước và 412 dòng dữ liệu giao dịch. SQL tạo 7.938 dòng hạn mức–ngày–phiên, gồm 504 dòng khớp với phạm vi đối soát của 6 tháng và 2 phiên chốt. Số tiền nguồn và SQL dùng số nguyên VND. Power BI hiển thị tỷ VND.
- **Thời gian.** Ngày hạch toán xác định kỳ kinh tế. Bản gốc lấy dữ liệu nhận đến 17:00 UTC ngày chốt, tức 00:00 đầu ngày kế tiếp tại Việt Nam. Bản trình lại giữ ngày hạch toán và dùng cutoff 03/12/2026 10:00 UTC. SQL chọn phiên bản giao dịch đã nhận mới nhất tại cutoff, sau đó lọc ngày hạch toán. Bản phát lại giống nhau chỉ tính một lần. Bản phát lại có nội dung mâu thuẫn làm build dừng.
- **Hạn mức và tài sản.** Chọn quyết định đã biết tại cutoff và đã hiệu lực tại ngày chốt. Hạn mức và dư nợ cộng theo một dòng mỗi hạn mức, tránh nhân số khi có nhiều khế ước, giao dịch hoặc tài sản. Tài sản bảo đảm là giá trị đủ điều kiện đã phân bổ mô phỏng tại kỳ chốt. Bảng nhóm khách hàng gom dư nợ theo nhóm, và không áp thêm hạn mức cấp nhóm.
- **Đối soát.** Dư nợ đầu tháng + giải ngân − thu gốc + điều chỉnh = dư nợ cuối tháng. Số cuối tháng so với nguồn kiểm soát từ sổ mô phỏng riêng. Lệch số hoặc thiếu số kiểm soát chặn phát hành phiên. Snapshot ngày thường là tạm tính.
- **DPD và hạn mức.** DPD theo khế ước trả gốc một lần, lấy số ngày quá hạn lớn nhất còn gốc của từng hạn mức. PAR30 là toàn bộ dư nợ của hạn mức có DPD từ 30 ngày, chia dư nợ gộp danh mục. Vi phạm là dư nợ lớn hơn hạn mức hiệu lực sau khi đối soát. Ngưỡng theo dõi 85% là chính sách giả định của case. Case không phân loại nợ theo quy định NHNN và không có dữ liệu ngân hàng hay lịch sử giao dịch của HMC.

| Dữ liệu | Vai trò |
| --- | --- |
| [Nguồn mô phỏng](generated/source/) | Khách hàng và nhóm, hạn mức, hồ sơ hạn mức theo thời gian, khế ước, giao dịch đến kho, lịch chốt, số kiểm soát và tài sản đã phân bổ. |
| [Kết quả SQL](generated/powerbi/) | Số dư theo hạn mức, cầu nối, kết quả phát hành, giao dịch gốc có trạng thái theo từng phiên và dư nợ theo nhóm. |
| [Tạo bảng](sql/01_schema.sql) · [Xây mart](sql/02_mart.sql) · [Truy vấn điều tra](sql/03_investigate.sql) | SQLite chạy độc lập, có bước kiểm tra trước khi xuất Power BI. |

## Chạy lại

Từ thư mục gốc repo, dùng Python 3.11+ và SQLite 3.37+. Build dùng thư viện chuẩn và tái tạo cả CSV lẫn mã nguồn Power BI. Có thể dùng `--database` để tạo một tệp SQLite mới, sau đó chạy [truy vấn điều tra](sql/03_investigate.sql) từ công cụ SQLite.

```bash
python -B cases/sme-credit-risk-data-mart/build.py --check
python -B -m unittest discover -s cases/sme-credit-risk-data-mart -v
python -B cases/sme-credit-risk-data-mart/build.py --database sme-case.sqlite
sqlite3 -header -column sme-case.sqlite < cases/sme-credit-risk-data-mart/sql/03_investigate.sql
```

Thiết kế mô phỏng nối tiếp [case thẩm định hạn mức HMC](https://github.com/susayold/financial-risk-analytics-portfolio/tree/main/cases/hmc-working-capital), đặc biệt với điều kiện dùng hạn mức và cảnh báo sau giải ngân.
