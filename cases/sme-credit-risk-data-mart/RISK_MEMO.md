# Memo xử lý cảnh báo danh mục SME

**Kỳ báo cáo 30/11/2026 · Dữ liệu mô phỏng**

**Kiến nghị** xác nhận và xử lý vi phạm F001 ngay. Giữ bản chốt gốc ở trạng thái `HOLD`. F002 thuộc sự cố dữ liệu tại kỳ này. Sau khi nhận và đối chiếu khoản thu gốc, trình lại bản ngày 03/12 và giữ F002 ở diện theo dõi do sử dụng 88% hạn mức.

## Hai hồ sơ ưu tiên

| Hồ sơ | Bằng chứng tại 30/11 | Xử lý và điều kiện đóng |
| --- | --- | --- |
| **F001 · Vi phạm hạn mức đã xác nhận** | `QD-F001-02` giảm hạn mức từ 70 xuống **60 tỷ VND** từ 20/11. Hai khế ước `F001-K01` và `F001-K02` còn **45 + 20 = 65 tỷ**. Dư nợ khớp số kiểm soát và vượt **5 tỷ**, sử dụng **108,33%**. Quyết định 75 tỷ chỉ hiệu lực từ 01/12. | **QLRR tín dụng** chuyển Vận hành tạm dừng giải ngân mới trong tình huống và yêu cầu QHKH xác minh lý do giải ngân ngày 23/11. Trong một ngày làm việc, trình phương án giảm dư nợ hoặc xử lý ngoại lệ theo thẩm quyền. Đóng khi có quyết định, số liệu đối soát tại ngày xử lý và bằng chứng giải ngân đã được kiểm soát. Thay đổi ngày sau không xóa lịch sử vi phạm 30/11. |
| **F002 · Sai lệch dữ liệu tại bản chốt gốc** | `EV00003` ghi nhận giải ngân **56 tỷ** một lần dù có hai dòng nguồn. Khoản thu gốc `EV00004` ngày 28/11, **12 tỷ**, đến kho ngày 01/12 lúc 03:00 UTC. Bản gốc thấy 56 tỷ và mức vượt biểu kiến 6 tỷ, trong khi số kiểm soát là 44 tỷ. Bản trình lại khớp **44/50 tỷ**. | **Vận hành dữ liệu** truy vết ngày hạch toán và thời điểm nhận, chạy lại với cutoff trình lại rồi bàn giao chênh lệch trước/sau. **Tài chính** xác nhận chênh lệch bằng 0. **QLRR** gỡ chặn phiên trình lại và duy trì `WATCH` ở mức sử dụng **88%**. Lưu bản gốc, dòng phát lại bị bỏ và thời điểm khoản thu đi vào kho. |

## Quyết định phát hành

Bản gốc ngày 30/11 giữ dấu vết của một hồ sơ chờ đối soát. Số dư công bố, tỷ lệ sử dụng và PAR30 để trống ở cấp danh mục. Vi phạm F001 đã khớp độc lập nên có thể chuyển xử lý ngay. Bản trình lại ghi nhận dư nợ **434,63 tỷ VND**, **một vi phạm đã xác nhận** và **PAR30 3,45%**. F003 đưa **15 tỷ VND** vào tử số PAR30 do một khế ước còn gốc đã quá hạn **36 ngày**. QHKH xác minh lịch thu và kế hoạch giảm nợ cho hồ sơ này.

**Truy vết** chọn ngày `2026-11-30` và mã hạn mức trong tab **Điều tra cảnh báo** của Power BI, rồi bấm một dòng phiên chốt. Có thể tái lập cùng kết quả từ [SQL điều tra](sql/03_investigate.sql), [cầu nối theo hạn mức](generated/powerbi/snapshots.csv) và [giao dịch đến kho](generated/powerbi/evidence.csv).
