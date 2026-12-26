# Kết quả thử nghiệm

Mô hình đã chạy trên RTX 3060 12 GB. Các phép đo sau đánh giá từng công đoạn. Chưa có video Việt Nam với nhãn đầy đủ cho từng người, xe, trạng thái mũ và chuỗi biển số qua nhiều khung hình để chấm toàn hệ thống.

## Kiểm tra với ngưỡng dùng trong demo

Đầu vào của mô hình vùng đầu là 512 pixel. Khi chấm riêng mô hình này, ghép dự đoán với nhãn cùng lớp theo IoU từ 0,5, tối đa một lần cho mỗi nhãn. Giữ các dự đoán đầu trần có điểm từ 0,50 và đầu có mũ từ 0,30. Đây là số liệu trước khi ghép xe, lọc mâu thuẫn và bỏ phiếu theo thời gian.

| Lớp trên 237 ảnh test EdgeVision | Đúng | Báo nhầm | Bỏ sót | Precision | Recall |
|---|---:|---:|---:|---:|---:|
| Đầu trần | 187 | 10 | 101 | 94,9% | 64,9% |
| Đầu đội mũ | 116 | 11 | 27 | 91,3% | 81,1% |

Việc thay đổi độ phân giải có ảnh hưởng lớn. Cùng ngưỡng, trên 242 ảnh validation, mô hình phát hiện được 146/273 đầu trần ở 512 px và 87/273 ở 960 px. Giữ đầu vào 512 cho vùng đầu và 960 cho xe. EdgeVision chưa được xác nhận là cảnh Việt Nam. Đã xem kết quả test trong quá trình phát triển, do đó nên dùng video độc lập để xác nhận lại.

## Các mô hình thành phần

Các chỉ số mAP dưới đây do Ultralytics tính trên nhiều ngưỡng điểm. mAP@50 dùng IoU 0,50. mAP@50–95 lấy trung bình trên các ngưỡng IoU từ 0,50 đến 0,95. Hai chỉ số đều đo khả năng định vị và phân lớp đối tượng.

| Mô hình | Tập kiểm tra | mAP@50 | mAP@50–95 |
|---|---|---:|---:|
| `head_mix.pt`, riêng lớp đầu trần | EdgeVision, 237 ảnh | 86,0% | 55,7% |
| `bike.pt`, riêng lớp xe máy | hquan345, 40 ảnh, 123 khung xe | 91,4% | 53,7% |
| `plate.pt`, chỉ train ảnh cổng | 184 ảnh xe đỗ ngoài trời, 185 biển | 88,0% | 36,3% |
| `plate_mix.pt`, dùng trong demo | Cùng 184 ảnh trên | 98,4% | 34,6% |

Bản ghép biển số có precision 95,3% và recall 98,2% tại điểm vận hành Ultralytics báo cáo. Khung cắt còn lệch khi yêu cầu IoU cao. Hai thử nghiệm biển dùng độ phân giải và tập train khác nhau, nên chưa tách riêng tác động của mỗi thay đổi. Các ảnh xe đỗ chưa phản ánh hết chuyển động và che khuất ngoài đường.

**OCR trên 161 vùng biển được cắt sẵn** đọc đúng hoàn toàn 76 biển, tương đương 47,2%. Tỷ lệ lỗi ký tự CER là 13,6%, tính bằng tổng số thao tác thêm, xóa hoặc thay ký tự chia cho tổng số ký tự chuẩn. Lỗi cắt từ detector có thể làm giảm thêm tỷ lệ đúng khi chạy video. Không dùng tỷ lệ 98,4% của detector để mô tả hiệu quả đọc biển.

## Hai tình huống để chạy lại

Sau khi [chuẩn bị môi trường và mô hình](../README.md#triển-khai-từ-bản-clone), chạy lệnh đầu với video mẫu. Lệnh thứ hai cần thêm dữ liệu EdgeVision từ `scripts/rebuild.py data`. Các báo cáo được tạo cục bộ. Đổi tên thư mục đích nếu đã có kết quả.

~~~powershell
.\.venv\Scripts\python.exe -m quoccv.infer data/samples/saigon.webm --stride 3 --out outputs/check-video
.\.venv\Scripts\python.exe -m quoccv.infer data/edge/images/test/Image_00004.jpg --groups --out outputs/check-image
~~~

Mở `outputs/check-video/index.html` để xem video và `outputs/check-image/observations.json` để kiểm tra dự đoán cho ảnh.

- Video Gò Vấp, TP.HCM của [Karel Bilek](https://commons.wikimedia.org/wiki/File:Saigon_traffic-oVbn3HeLDA0.webm). Lấy 1 trong 3 khung ở 30 FPS, xử lý 468 khung trong khoảng 26,75 giây sau khi tải mô hình. ByteTrack sinh 180 ID, có thể cấp nhiều ID cho cùng xe. Không có cảnh báo đạt ngưỡng và không có chuỗi biển được ghi nhận. Không thể suy ra mọi người đều đội mũ. Trên [nhóm đối chiếu TP.HCM](vn-audit.md), hai mô hình nhận đúng 3 trong 9 vùng có mũ ở IoU từ 0,5. Nhóm nhỏ này chưa có trường hợp đầu trần được xác nhận và chưa được người gán nhãn kiểm tra chéo.
- Ảnh EdgeVision số 4 có trạng thái đầu trần trong nhãn gốc. Khi chạy `--groups`, mô hình tìm được vùng đầu trần với điểm 0,8367 và một vùng biển. Một ảnh chưa đủ để xác nhận chuỗi OCR theo thời gian. Đây là ví dụ minh họa có chọn, chưa xác minh vị trí ở Việt Nam. Nguồn Gajjar và cộng sự, [EdgeVision v1](https://data.mendeley.com/datasets/j82bnw7gsr/1), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Ảnh đã giảm độ phân giải, làm mờ, che chi tiết và vẽ khung.

## Kiểm thử mã

Tám kiểm thử kiểm tra ghép người và biển khi xe gần nhau, người ngồi sau khác trạng thái với người lái, mất dấu, phiếu mâu thuẫn, đọc biển theo cửa sổ thời gian và xuất báo cáo. Một kiểm thử dùng dự đoán mô phỏng trên video thật để xác nhận tệp MP4 đọc được, mốc thời gian đúng và chuỗi biển không xuất hiện trong bản che thông tin. Các số liệu thực nghiệm ở trên dùng mô hình đã train.
