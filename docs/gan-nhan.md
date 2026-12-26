# Kiểm tra theo lượt xe trên video Việt Nam

Mục tiêu là đo xem hệ thống có ghép đúng trạng thái đầu, xe và biển số khi các xe đi gần nhau. Điểm từng mô hình không thay thế phép đo này.

## Quay và chọn cảnh

- Ưu tiên camera cố định nhìn từ phía sau, thấy cả đầu và biển. Kiểm tra độ rõ ở kích thước gốc trước khi thu nhiều video. Chọn đoạn có xe máy dừng, chạy, cắt ngang, bị che và chở người.
- Giữ mẫu ban ngày, trời mưa, áo mưa, ngược sáng, chạng vạng, ban đêm và nhiều loại mũ. Bổ sung người đi bộ, mũ lưỡi trai, mũ treo trên tay lái và xe đỗ không người để kiểm tra báo nhầm.
- Có thể dựng cảnh có người lớn tình nguyện và biển minh họa trong khu vực khép kín, xe đứng yên. [Đọc hướng dẫn pháp lý](phap-ly.md) trước khi thu và chia sẻ dữ liệu.
- Chia tập theo camera và phiên quay trước khi lấy khung. Giữ các clip liền nhau và cùng lượt xe trong một tập. Đóng băng tập kiểm tra độc lập trước khi điều chỉnh ngưỡng.

## Gán nhãn bằng CVAT

Tạo các track `motorcycle`, `head`, `plate`, liên kết bằng thuộc tính `bike_id`. Mỗi người trên cùng xe có `rider_id` riêng. Dùng số nguyên nội bộ chỉ có ý nghĩa trong một clip. Lưu thông tin dưới đây trong bản xuất có quan hệ track. Bản xuất YOLO thông thường sẽ làm mất quan hệ này.

| Vùng | Khung và thuộc tính |
|---|---|
| `motorcycle` | Khoanh thân xe, giữ cùng ID qua các khung. Nếu cần dạy lớp `rider` thì tạo thêm khung bao trọn xe và người. |
| `head` | Khoanh đầu hoặc mũ đang đội. Trạng thái `with_helmet`, `without_helmet` hoặc `uncertain`. Vai trò `driver`, `passenger` hoặc `unknown`. Không tự gán đầu trần vì không thấy mũ. |
| `plate` | Khoanh toàn bộ biển. Ghi rõ `readable`, `occluded` hoặc `blurred`. Khi đủ rõ, nhập dòng trên trước, bỏ dấu cách, gạch ngang và dấu chấm, giữ chữ Đ. Để trống chuỗi khi không đọc chắc. |

Không chuyển những ảnh chỉ có nhãn mũ sang tập đầu trần bằng cách coi phần còn lại là âm tính. Kiểm tra chéo các ca hai xe che nhau và bất đồng giữa người gán nhãn. Không dùng dự đoán chưa duyệt làm đáp án chuẩn.

## Cách chấm

1. Lập bảng từng lượt xe với clip, ID xe, khung đầu và cuối, trạng thái từng người, biển nếu đọc được và lý do chưa rõ. Chỉ số khung bắt đầu từ 0.
2. Đối chiếu thời gian và vị trí của cảnh báo với xe thật trong video. Mỗi lượt xe dương tính chỉ được ghép một lần. Tách báo trùng, sai xe, xe bị bỏ sót, OCR sai và OCR bỏ trống.
3. Báo cáo precision và recall sự kiện đầu trần. Trong các lượt có biển đọc được, báo cáo riêng tỷ lệ đúng cả xe, đầu trần và toàn bộ chuỗi. Tính cả số lần hệ thống bỏ trống vào mẫu số. Thống kê riêng nhóm không thể đọc bằng mắt.
4. Công bố số lượt, điều kiện ánh sáng và loại camera cho từng phép đo. Bản demo và bảng đối chiếu TP.HCM hiện chưa có nhãn đầy đủ theo lượt xe.
