# Báo cáo tháng danh mục vay mua nhà cá nhân tại Việt Nam

[Đọc bản báo cáo tháng 11/2026](https://susayold.github.io/credit-portfolio-monitoring/cases/vietnam-mortgage/) · [KPI và cầu nối dư nợ](monthly_kpis.csv) · [Ma trận chuyển nhóm DPD](roll_rates.csv) · [Vintage MOB3/MOB6](vintages.csv)

**Quyết định đề xuất.** Giữ trần dư nợ kênh đối tác dự án và tạm hoãn mở rộng nhóm có LTV trên 75%. Kiểm tra ngay các khoản mới chuyển sang 90+ DPD. Báo cáo chỉ rõ vì sao mức giảm nhẹ của 30+ toàn danh mục che khuất mức xấu đi ở kênh đối tác.

## Sản phẩm và nguồn

Case chọn khoản vay mua nhà của cá nhân, có tài sản bảo đảm, đơn vị VND. Công bố của VIB tại 30/09/2026 cho thấy cho vay mua nhà chiếm **55%** danh mục cho vay bán lẻ và DNVVN. Con số **271.000 tỷ đồng** là tổng dư nợ của danh mục bán lẻ và DNVVN trong biểu đồ, gồm cả các sản phẩm khác. Đây là bối cảnh để chọn sản phẩm. Số liệu VIB không tham gia tính KPI, hiệu chỉnh mô phỏng hay so sánh chất lượng danh mục. [Tài liệu VIB 9T2026, trang 26](https://www.vib.com.vn/wps/wcm/connect/4554983d-110b-4881-9120-71089184ae2c/VIE%2BPerformance%2BAnnouncement%2B3Q26.pdf?CACHEID=ROOTWORKSPACE-4554983d-110b-4881-9120-71089184ae2c-q74PssA&CONVERT_TO=url&MOD=AJPERES#page=26)

Nguồn của **toàn bộ số liệu tháng** là trình mô phỏng trong thư mục này. Công bố VIB được sử dụng ở trên không cung cấp lịch sử khoản vay theo tháng, DPD hay chuyển nhóm theo kênh. Case mô phỏng 2.125 khoản giải ngân từ 07/2025 đến 11/2026 với 18.798 dòng khoản vay–tháng, gồm giai đoạn tạo dư nợ đầu kỳ. Trang báo cáo và các CSV công bố số liệu tổng hợp. Không cần thông tin khách hàng, API, tài khoản hay dữ liệu đầu vào bên ngoài để chạy lại.

## Giả định của tình huống

- 125 khoản giải ngân mới mỗi tháng. Gốc ban đầu từ 1,3 đến 4,2 tỷ đồng, thời hạn 15, 20 hoặc 25 năm. LTV lúc cấp được gán theo kênh. Trong kịch bản, tỷ trọng chọn kênh đối tác khi giải ngân tăng từ 27% lên 42% từ tháng 06/2026. Đây là xác suất đầu vào, khác tỷ trọng dư nợ cuối kỳ.
- Từ tháng 08/2026, nhóm đối tác có LTV trên 75% được gán xác suất chuyển nhóm quá hạn cao hơn. Kịch bản dùng để thử việc phát hiện biến động, phân rã đóng góp và xử lý cảnh báo. Các xác suất và mức cảnh báo được khai báo trong mã nguồn. Case không ước lượng tác động nhân quả của kênh hoặc LTV.
- DPD là nhóm giả định được sinh theo tháng. Mô hình đơn giản hóa thu gốc theo kỳ hạn khi khoản vay ở nhóm 0 DPD, mô phỏng tất toán và theo dõi số dư gốc. Lãi, phí, cơ cấu lại, xóa nợ, thu hồi sau xóa nợ và giá trị tài sản theo thời gian nằm ngoài phạm vi.

## Cách đọc các chỉ tiêu

| Chỉ tiêu | Tử số, mẫu số và cách xử lý |
| --- | --- |
| Tỷ lệ dư nợ 30+ và 90+ | Dư nợ gốc cuối tháng ở nhóm DPD tương ứng chia tổng dư nợ gốc còn hiệu lực cùng phạm vi cuối tháng. |
| Khoản mới lên 30+ | Số khoản dưới 30 DPD đầu kỳ chuyển sang 30+ cuối kỳ, chia số khoản dưới 30 DPD có dư nợ đầu kỳ. Tất toán trong nhóm đầu kỳ ở lại mẫu số. Giải ngân trong tháng thuộc kỳ tiếp theo. |
| Chuyển nhóm DPD | Cùng khoản, hai kỳ liền kề. Dòng ma trận theo nhóm đầu kỳ, cột theo nhóm cuối kỳ, có cột tất toán. Mẫu số là số khoản của nhóm đầu kỳ. Ô tỷ lệ để trống nếu không có khoản đầu kỳ. Trường VND là dư nợ đầu kỳ đi theo từng luồng. |
| MOB3/MOB6 | Số khoản 30+ tại cuối tháng thứ 3 hoặc 6 sau tháng giải ngân, chia số khoản ban đầu của cùng lứa và kênh. Tháng giải ngân là MOB0. Các khoản đã tất toán trước mốc vẫn thuộc mẫu số và không nằm trong tử số. Lứa chưa đủ thời gian có trạng thái NOT_YET_MATURE, để trống kết quả. |
| Cầu nối tổng dư nợ | Dư nợ đầu kỳ + giải ngân − thu gốc định kỳ − tất toán = dư nợ cuối kỳ. |
| Cầu nối dư nợ 30+ | 30+ đầu kỳ + dư nợ cuối kỳ của khoản vào nhóm − dư nợ đầu kỳ của khoản rời nhóm − gốc thu từ khoản ở lại nhóm = 30+ cuối kỳ. Mỗi khoản chuyển nhóm xuất hiện trong đúng một cấu phần. |
| Mức đóng góp vào Δ 30+ | Tại mỗi kỳ lấy dư nợ 30+ của từng kênh chia tổng dư nợ danh mục. Thay đổi tỷ trọng đóng góp giữa hai kỳ cộng đúng ra thay đổi tỷ lệ 30+ toàn danh mục trước làm tròn. Đây là phân rã số học, bao gồm thay đổi chất lượng và cơ cấu kênh. |
| Tập trung | Tỷ trọng đối tác dùng dư nợ kênh trên toàn danh mục. Tỷ trọng LTV trên 75% dùng dư nợ thuộc nhóm LTV trên 75 lúc cấp chia dư nợ cùng phạm vi. |

**Phân loại nợ ở Việt Nam.** Chỉ tiêu DPD trong case dùng để vận hành cảnh báo nội bộ. Phân loại tài sản có và trích lập dự phòng đòi hỏi thông tin bổ sung về khách hàng, trạng thái và lịch sử khoản vay cùng quy định áp dụng. Case chỉ công bố DPD, không báo cáo tỷ lệ nợ xấu theo nhóm nợ, IFRS 9 staging hay dự phòng kế toán. [Thông tư 31/2024/TT-NHNN](https://vanban.chinhphu.vn/?classid=1&docid=210625&pageid=27160&typegroupid=6) · [Thông tư sửa đổi 37/2025/TT-NHNN](https://vanban.chinhphu.vn/?docid=215867&pageid=27160&typegroupid=6)

## Chạy lại và đối soát

Chạy từ thư mục gốc của repo. Python 3.11 trở lên, chỉ dùng thư viện chuẩn.

```bash
python -B cases/vietnam-mortgage/build_report.py
python -B cases/vietnam-mortgage/build_report.py --check
python -B -m unittest discover -s cases/vietnam-mortgage -p "test_*.py"
```

Lệnh build tạo trang HTML và ba CSV UTF-8 có BOM để mở trong Excel. Lệnh kiểm tra tính lại từ cùng seed và so sánh chính xác từng tệp. Ngoài các kiểm tra khóa khoản vay–tháng, số dư không âm và liền kề kỳ, ca kiểm thử đối chiếu phép cộng dư nợ, cân đối ma trận, kết quả vintage và việc từ chối luồng sai số dư đầu kỳ.

Để áp dụng khung báo cáo trên dữ liệu được phép sử dụng trong ngân hàng, cần snapshot khoản vay và dư nợ theo tháng, lịch nghĩa vụ và thanh toán để tính DPD, nhật ký cơ cấu và tất toán, mã kênh, LTV tại thời điểm cấp và quy tắc chốt dữ liệu. Cố định phạm vi ở cả hai kỳ, đối chiếu số dư với báo cáo kiểm soát và trình bộ phận nghiệp vụ duyệt ngưỡng trước khi sử dụng.
