# Đọc kết quả trong bối cảnh giao thông Việt Nam

Đối chiếu văn bản tháng 12/2026 cho phạm vi đồ án. Một cảnh báo có nghĩa là **cần xem lại đoạn video vì có dấu hiệu người trên xe không đội mũ**. Người xem cần kiểm tra cả người, xe và biển số trước khi sử dụng kết quả. Độ tin cậy của mô hình không đo xác suất một cá nhân đã vi phạm pháp luật.

## Đội mũ và trách nhiệm của từng người

[Khoản 2 Điều 33 Luật Trật tự, an toàn giao thông đường bộ](https://datafiles.chinhphu.vn/cpp/files/vbpq/2026/3/55-vbhn-vpqh.pdf) yêu cầu cả người lái và người được chở trên mô tô hai bánh, ba bánh và xe gắn máy đội mũ đạt quy chuẩn và cài quai đúng cách. Luật số 36/2024/QH15 có hiệu lực từ 01/01/2025. Bản hợp nhất 55/VBHN-VPQH đã cập nhật Luật số 118/2025/QH15 có hiệu lực từ 01/07/2026.

| Điều nhìn thấy trong video | Cách ghi nhận khi gán nhãn và kiểm tra |
| --- | --- |
| Người lái đội mũ, người ngồi sau để đầu trần | Đánh dấu theo từng người. Xem lại người ngồi sau và mối liên hệ với xe. |
| Mũ trùm áo mưa, đầu khuất sau người khác hoặc ảnh quá tối | Ghi nhận chưa rõ. Việc mô hình bỏ sót mũ không đủ để gán nhãn đầu trần. |
| Nhìn thấy mũ nhưng không thấy quai hoặc nhãn chứng nhận | Chỉ ghi nhận nhìn thấy mũ. Không suy đoán mũ đạt chuẩn hoặc quai cài đúng. |
| Hai xe đi sát nhau, biển số có thể thuộc xe bên cạnh | Để trống biển số nếu không thể kiểm tra qua các khung hình kế tiếp. |

Khi đánh giá, tách hành vi của người lái tại điểm h và việc chở người tại điểm i khoản 2 Điều 7. **Riêng điểm i** có ngoại lệ khi chở người bệnh đi cấp cứu, chở trẻ dưới 6 tuổi hoặc áp giải người có hành vi vi phạm pháp luật. Điểm b khoản 5 Điều 12 quy định riêng về người được chở. Không suy đoán tuổi, hoàn cảnh cấp cứu hay trách nhiệm từ ảnh. Xem [Nghị định 168/2024/NĐ-CP](https://xaydungchinhsach.chinhphu.vn/toan-van-nghi-dinh-168-2024-nd-cp-quy-dinh-xu-phat-vi-pham-hanh-chinh-ve-trat-tu-atgt-duong-bo-119241231164556785.htm) cùng [Nghị định 238/2026/NĐ-CP sửa đổi có hiệu lực từ 15/08/2026](https://chinhphu.vn/?docid=218613&pageid=27160&typegroupid=4).

## Biển số xe máy và nhãn OCR

[Khoản 4 và khoản 5 Điều 37 Thông tư 79/2024/TT-BCA](https://xaydungchinhsach.chinhphu.vn/van-ban-hop-nhat-thong-tu-quy-dinh-ve-cap-thu-hoi-chung-nhan-dang-ky-xe-bien-so-xe-co-gioi-xe-may-chuyen-dung-119251114070809667.htm) quy định biển mô tô gắn phía sau, rộng 190 mm và cao 140 mm. Với biển trắng thông dụng cấp mới cho cá nhân trong nước, dòng trên gồm mã địa phương và sêri hai chữ cái, dòng dưới gồm năm chữ số. [QCVN 08:2024/BCA, mục 1.3 phần quy định kỹ thuật và mục 2 của phụ lục](https://datafiles.chinhphu.vn/cpp/files/vbpq/2024/12/81-bca.pdf) minh họa cả bố cục có sêri chữ và số.

- Quay từ phía sau hoặc chếch sau. Khi gán nhãn, giữ cả hai dòng trong một khung. Đọc từ trái sang phải trên từng dòng, dòng trên trước. Ví dụ minh họa trong quy chuẩn là `29-AB` phía trên và `123.45` phía dưới, chuẩn hóa thành `29AB12345`. Giữ số 0 đầu dãy.
- Dùng dạng ký tự để phát hiện lỗi cần xem lại. Khoản 3 Điều 39 của Thông tư trên cho phép nhiều biển đã cấp tiếp tục lưu hành, gồm biển 3 hoặc 4 số. Xe cơ quan và xe có yếu tố nước ngoài còn có bố cục khác. Không tự điền ký tự thiếu hoặc kết luận biển sai quy định vì không khớp một mẫu.
- Tách riêng trường hợp biển bị khuất, mất nét, phản sáng hoặc thuộc xe khác khi báo cáo lỗi. Không dùng biển số để xác định danh tính người đang lái.

## Dữ liệu dùng để huấn luyện và trình diễn

Theo khoản 6 và 7 Điều 3 [Nghị định 356/2025/NĐ-CP](https://datafiles.chinhphu.vn/cpp/files/vbpq/2026/01/356-nd.signed.pdf), hình ảnh cá nhân và số biển số xe thuộc nhóm dữ liệu cá nhân cơ bản. Điều 10 cũng bảo vệ kết quả suy luận có thể giúp xác định một người. Nghị định và [Luật Bảo vệ dữ liệu cá nhân số 91/2025/QH15](https://datafiles.chinhphu.vn/cpp/files/vbpq/2025/7/91qh.signed.pdf) đều có hiệu lực từ 01/01/2026.

1. **Chọn nguồn ảnh.** Lưu nguồn, tác giả, giấy phép và mục đích được phép. Kiểm tra riêng quyền xử lý dữ liệu cá nhân và [quyền đối với hình ảnh theo Điều 32 Bộ luật Dân sự](https://congbao.chinhphu.vn/tai-ve-van-ban-so-91-2015-qh13-18397-12965?format=pdf#page=10). Một đường dẫn tải công khai chưa đủ chứng minh các quyền này. Nếu chưa xác minh, dùng cảnh dựng có người lớn tình nguyện trong khu vực khép kín và biển mô phỏng. Có thể tạo mẫu đầu trần trên xe đứng yên.
2. **Khi tự quay.** Theo Điều 9 và Điều 11 của Luật 91, cần sự đồng ý trước khi thu thập trừ trường hợp luật quy định khác. [Điều 32 về ghi hình nơi công cộng](https://xaydungchinhsach.chinhphu.vn/quy-dinh-bao-ve-du-lieu-ca-nhan-thu-duoc-tu-hoat-dong-ghi-am-ghi-hinh-tai-noi-cong-cong-119250730154729554.htm) nêu các trường hợp ngoại lệ cụ thể và nghĩa vụ thông báo, trừ khi có quy định khác. Với trẻ em, xem thêm Điều 24 của Luật 91.
3. **Khi dùng AI.** Điều 30 của Luật 91 và Điều 10 Nghị định 356 yêu cầu giới hạn dữ liệu theo mục đích, phân loại rủi ro và bảo mật. Bên kiểm soát dữ liệu cần thông báo về xử lý tự động, giải thích nguyên tắc hoạt động, tác động và cách từ chối tham gia. Giới hạn quyền truy cập vào video gốc, ảnh cắt, nhãn OCR, tệp kết quả và ảnh mẫu do công cụ huấn luyện tự lưu. Đặt thời hạn lưu phù hợp rồi xóa khi hết hạn.
4. **Khi trình diễn.** Ưu tiên số liệu tổng hợp, cảnh mô phỏng hoặc bản sao đã che mặt và biển thật. Rà từng khung hình trước khi chia sẻ vì bộ phát hiện có thể bỏ sót người hoặc xe. Không công bố danh sách người bị nghi vi phạm.

Các bước trên định hướng thiết kế đồ án. Khi chuyển sang vận hành thực tế, cần đánh giá lại nguồn dữ liệu, quyền xử lý và trách nhiệm theo vai trò triển khai. Giữ quyền kiểm tra và can thiệp của con người theo [khoản 2 Điều 4 Luật Trí tuệ nhân tạo số 134/2025/QH15](https://datafiles.chinhphu.vn/cpp/files/vbpq/2025/12/134-luat-qh.pdf), có hiệu lực từ 01/03/2026.
