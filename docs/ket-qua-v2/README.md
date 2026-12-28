# Kết quả thử nghiệm trên ảnh và video Gò Vấp

Ngày chạy 27/12/2026. OCR v2 đọc đúng **115/161 ảnh biển số cắt sẵn**. Khi ghép các mô hình trên video, hệ thống phát 7 cảnh báo. Xem lại video gốc cho thấy người được đánh dấu có vẻ đội mũ trong ít nhất 6 trường hợp. Cần cải thiện bước nhận diện mũ và ghép người với xe trước khi dùng kết quả để thống kê.

[Video gốc rõ 1080p](https://commons.wikimedia.org/wiki/File:Saigon_traffic-oVbn3HeLDA0.webm) · [MP4 đã làm mờ và vẽ khung](video/preview.mp4) · [Bảng cảnh báo](video/events.csv) · [Cấu hình](config-da-chay.yaml) · [Kết quả xử lý video](video/summary.json) · [Nhật ký huấn luyện](train/)

## 1. Xem từng cảnh báo

**Vì sao cảnh đường phố bị mờ nhưng khung màu vẫn rõ?** Hệ thống phân tích video gốc. Khi xuất bản công khai, chương trình thu nhỏ toàn cảnh xuống 72 × 40 pixel, phóng lên 1280 × 720 rồi mới vẽ khung và nhãn. Vì vậy ảnh dưới chỉ phù hợp để tìm mã xe và thời điểm cần xem lại.

Muốn kiểm tra chi tiết mũ, [mở bản gốc từ giây 25](https://upload.wikimedia.org/wikipedia/commons/c/c6/Saigon_traffic-oVbn3HeLDA0.webm#t=25). Nếu đã có mô hình, làm theo [hướng dẫn xuất bản rõ có khung trên máy](../../README.md#xem-bản-rõ-có-khung-theo-dõi-trên-máy).

![Khung 779 của video Gò Vấp, mã 1679 có khung màu cam ở giữa ảnh](video/evidence/1679.jpg)

Ở giây 25,967, xe có mã **1679** nằm trong khung cam ở giữa. Máy đọc cùng một chuỗi 13 lần. Đồng thuận này chưa xác nhận biển thuộc đúng xe hay người trên xe không đội mũ. Mã 1566 trong khung đỏ bên phải là lượt theo dõi khác.

Khung ảnh minh họa có thể xuất hiện trước khi hệ thống tích lũy đủ bằng chứng. `CHECK` báo một quan sát nghi ngờ, `REVIEW` cho biết đã có cảnh báo cần xem lại, `HELMET` là nhận diện có mũ và `?` là chưa rõ. Cột số khung nghi ngờ ghi lại trường `positives` trong CSV.

| Mã theo dõi | Giây | Khung hình | Số khung nghi ngờ | Số lượt đọc cùng chuỗi được giữ |
|---|---:|---:|---:|---:|
| [1433](video/evidence/1433.jpg) | 21,900 | 657 | 8 | 0 |
| [1546](video/evidence/1546.jpg) | 22,700 | 681 | 7 | 0 |
| [1620](video/evidence/1620.jpg) | 24,967 | 749 | 6 | 0 |
| [1566](video/evidence/1566.jpg) | 25,533 | 766 | 9 | 0 |
| [1663](video/evidence/1663.jpg) | 25,600 | 768 | 4 | 0 |
| [1679](video/evidence/1679.jpg) | 25,967 | 779 | 6 | 13 |
| [1816](video/evidence/1816.jpg) | 32,433 | 973 | 3 | 0 |

Tải kho về máy rồi mở [video/index.html](video/index.html) bằng trình duyệt để xem báo cáo ngoại tuyến. Giữ các tệp trong thư mục `video/` cùng nhau. Trên GitHub, có thể mở ảnh trực tiếp bằng cách bấm mã theo dõi trong bảng.

Hệ thống xử lý 1.403 khung hình của video 30 FPS trong 190,79 giây, trung bình **7,35 khung hình/giây** trên RTX 3060 khi máy còn chạy tác vụ khác. Một xe có thể được gán nhiều mã trong tổng số 456 mã theo dõi. Chưa có nhãn toàn video để xác nhận số vi phạm, đánh giá độ chính xác từng biển hay đếm các trường hợp bỏ sót.

## 2. Kiểm thử các bộ phát hiện

| Đối tượng | Mô hình | Tập test | AP50 | AP50–95 |
|---|---|---|---:|---:|
| Xe máy | `bike_all` | 40 ảnh, 123 xe | 92,6% | 55,8% |
| Đầu trần | `head_all` | 237 ảnh, 288 đầu trần | 91,3% | 60,4% |
| Biển số | `plate_mix` | 184 ảnh, 185 biển | 98,4% | 34,6% |

AP50 đo chất lượng phát hiện khi độ giao trên hợp (IoU) của khung dự đoán với nhãn đạt ít nhất 0,50. AP50–95 lấy trung bình qua nhiều mức IoU từ 0,50 đến 0,95. Khoảng cách lớn giữa hai điểm của mô hình biển số cho thấy cần kiểm tra độ khít của vùng cắt.

### Ảnh hưởng của ngưỡng đầu trần

| Ngưỡng | Đúng | Báo nhầm | Bỏ sót | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|
| 0,50 | 227 | 17 | 61 | 93,0% | 78,8% | 85,3% |
| 0,35 | 243 | 34 | 45 | 87,7% | 84,4% | 86,0% |

Video dùng ngưỡng **0,35**. Trên ảnh EdgeVision, hạ ngưỡng từ 0,50 xuống 0,35 tìm thêm 16 đầu trần nhưng tăng 17 báo nhầm. [Số liệu theo lớp](detectors.json) nằm ở `test.helmet.head_all.fixed`. Chưa xác nhận tập ảnh này đại diện cho giao thông Việt Nam.

Ở [bài kiểm tra ghép xe](pipeline_0.50.json) với ngưỡng 0,50, 174 ảnh có ít nhất một đầu trần. Sau khi ghép với xe máy được phát hiện riêng, chỉ 77/174 ảnh còn ít nhất một tín hiệu. Dùng khung bao cả người và xe cho kết quả 157/174 ảnh. Phép đo theo ảnh này chưa chứng minh đã ghép đúng người với xe hoặc biển.

## 3. So sánh OCR

![OCR v2 đọc đúng 115 ảnh, bản ocr_remix đọc đúng 86 ảnh trên cùng 161 ảnh](ocr-test.png)

| Phép đo | ocr_remix | OCR v2 |
|---|---:|---:|
| Đúng toàn bộ chuỗi | 86/161 (53,42%) | 115/161 (71,43%) |
| Tỷ lệ lỗi ký tự | 11,93% | 7,44% |
| Đúng trong số ảnh qua bộ lọc | 66/86 (76,74%) | 106/113 (93,81%) |
| Ảnh bị loại | 75 | 48 |
| Thời gian trung vị mỗi ảnh cắt | 2,74 ms | 13,80 ms |

OCR v2 ước lượng bốn góc biển, đọc cả ảnh gốc và ảnh đã nắn rồi tổng hợp các chuỗi từ nhiều biến thể. Trong 113 ảnh đủ điều kiện bỏ phiếu vẫn có 7 biển đọc sai. Tỷ lệ đúng trên 161 ảnh là phép đo cho vùng biển đã cắt sẵn. Video có thêm lỗi phát hiện, cắt và ghép biển.

[Kết quả OCR trên tập test](ocr/comparison.json) · [Chọn phương án trên validation](ocr/validation.json) · [Kiểm tra khi thu nhỏ ảnh](ocr/crop_check.json)

## 4. Dữ liệu và cấu hình huấn luyện

| Nhật ký theo vòng | Train | Validation | Test | Số vòng | Đầu vào |
|---|---:|---:|---:|---:|---|
| [bike_all](train/bike_all.csv) | 286 | 56 | 40 | 10 | 640 px |
| [head_all](train/head_all.csv) | 1.955 | 242 | 237 | 8 | 512 px |
| [plate_mix](train/plate_mix.csv) | 683 | 60 | 184 | 12 | 384 px |
| [ocr_plus_b](train/ocr_plus_b.csv) | 1.419 | 183 | 161 | 55 | 128 × 64 px |

![Diễn biến mAP50–95 và tỷ lệ OCR đúng toàn biển trong huấn luyện](huan-luyen.png)

Các hàng dùng chung một số ảnh. Mô hình OCR học thêm với 24.000 ảnh sinh. Mạng nắn góc dùng bộ riêng gồm 16.000 ảnh sinh, trong đó 512 ảnh dùng để đánh giá. Xem [nguồn dữ liệu và cách tách tập](../du-lieu.md).

Tệp [cấu hình đã chạy](config-da-chay.yaml) ghi tham số và đường dẫn tương đối của bản v2 trên máy huấn luyện. Khi chạy video, mô hình xe dùng đầu vào 960 px. [Bốn trọng số được chọn](ocr/selected.json) có [mã kiểm tra SHA-256](ocr/sha256.json). Để chạy lại chính xác cần mã nguồn v2, dữ liệu và trọng số tương ứng trong gói cục bộ. Có thể xem mọi kết quả ở đây mà không cần huấn luyện lại.

## Nguồn ảnh và video

Ảnh và video ở thư mục `video/` trích từ [Saigon traffic](https://commons.wikimedia.org/wiki/File:Saigon_traffic-oVbn3HeLDA0.webm) của Karel Bilek, ghi ngày 29/05/2019. Nhóm đã thu nhỏ, làm mờ toàn cảnh, che vùng đầu và biển phát hiện được, vẽ khung, thêm mã theo dõi và bỏ âm thanh. Các bản ảnh và video đã xử lý được chia sẻ theo [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
