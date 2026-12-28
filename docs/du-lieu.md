# Dữ liệu và phạm vi sử dụng

Các số dưới đây đếm ảnh đã qua bước kiểm tra. Mỗi hàng biểu diễn một bài toán riêng. Ảnh OCR là vùng biển đã cắt. Không cộng các hàng để suy ra số xe độc lập.

| Nguồn | Train | Validation | Test | Nhãn và giới hạn |
|---|---:|---:|---:|---|
| [Aneesarom v3](https://www.kaggle.com/datasets/aneesarom/rider-with-helmet-without-helmet-number-plate) | 103 | 9 | 10 | Cụm xe và người, đầu có mũ, đầu trần, vùng biển số. Ảnh trên mạng, có hình mờ và nhiều định dạng biển nước ngoài. |
| [hquan345 v1](https://www.kaggle.com/datasets/hquan345/helmet-person-motorbike) | 286 | 56 | 40 | Người, xe máy, mũ. Nhiều cảnh có dấu hiệu giao thông Việt Nam. Không có tọa độ xác nhận vị trí. Thứ tự lớp được suy ra bằng quan sát khung nhãn. |
| [Gajjar và cộng sự, EdgeVision v1](https://data.mendeley.com/datasets/j82bnw7gsr/1) | 1.852 | 242 | 237 | Cụm xe và người, đầu trần, đầu có mũ. Không có chuỗi biển số. Chưa xác nhận địa điểm Việt Nam. |
| [miahuynh04 v1](https://www.kaggle.com/datasets/miahuynh04/vietnamese-license-plate-detection) | 1.740 | 60 | 184 | Biển xe máy Việt Nam. Tập train chủ yếu ở cổng bãi xe. Validation và test gồm xe đỗ ngoài trời. |
| [wirqhuy v1](https://www.kaggle.com/datasets/wirqhuy/vietnamese-license-plate-ocr) | 1.419 | 183 | 161 | Ảnh biển Việt Nam có chuỗi ký tự. Giữ số 0 đầu và chữ Đ. Mẫu chỉ bao phủ một phần các biển đang lưu hành. |

## Hai tập ghép dùng để train

- [`head_mix`](../scripts/prepare_head_mix.py) lấy 390 ảnh từ 73 nhóm của tập train EdgeVision và 103 ảnh từ tập train Aneesarom. Mục tiêu là thử nhanh trên máy 16 GB RAM. Sau khi thống nhất thứ tự lớp, 493 ảnh có 753 khung cụm xe, 636 khung đầu trần và 300 khung có mũ. Bỏ lớp biển số ở bước này vì EdgeVision không có nhãn đó. Dùng nguyên validation và test của EdgeVision.
- [`plate_mix`](../scripts/prepare_mix.py) lấy 290 ảnh cổng từ tập train, thêm một vùng cắt quanh biển ở mỗi ảnh và 103 ảnh đường phố có khung biển từ tập train Aneesarom. Tổng 683 mẫu từ 393 ảnh gốc. Dùng nguyên 60 ảnh validation và 184 ảnh test của miahuynh04. Những ảnh đường phố nước ngoài chỉ dạy mô hình tìm khung biển. OCR học từ nhãn tiếng Việt riêng.

Để huấn luyện với toàn bộ tập EdgeVision thay vì mẫu nhỏ, chạy lệnh sau từ thư mục dự án. Quá trình ghi mô hình riêng vào `weights/edge_full.pt`.

~~~powershell
.\.venv\Scripts\python.exe -m quoccv.train helmet --data data/edge/data.yaml --run edge_full --epochs 30 --imgsz 640 --batch 8 --device 0
~~~

## Cách kiểm tra và chia dữ liệu

1. Mỗi nguồn có mã kiểm toàn vẹn của ZIP trong script, bảng `manifest.csv` và tệp thống kê trong thư mục tương ứng. Script kiểm tra ảnh giải mã được, ID lớp và tọa độ. Tọa độ YOLO theo thứ tự tâm x, tâm y, rộng, cao, chia cho kích thước ảnh.
2. Với Aneesarom, loại hai ảnh có phần mở rộng gây nhầm định dạng và giữ chuỗi ảnh cùng cảnh đã biết trong train. Với hquan345, chia theo tiền tố clip và bỏ một ảnh không chắc là ảnh nền. Không chuyển một vùng thiếu nhãn thành nhãn đầu trần.
3. Với EdgeVision, loại 61 mẫu lỗi hoặc thiếu nhãn, chuyển COCO sang YOLO, sửa lệch biên tối đa 3 pixel, giới hạn cạnh dài ở 1.920 pixel và bỏ EXIF trong ảnh đã xử lý. Giữ nhóm ảnh liên tiếp, cùng máy và ngày chụp khi biết, hoặc có dấu vân tay hình ảnh gần nhau trong cùng tập. Không có ID xe đáng tin cậy.
4. Với ảnh phát hiện biển, bỏ 750 mẫu kéo giãn nền. Tách hai dải tên tệp ngoài trời thành validation và test. Cùng xe có thể xuất hiện nhiều lần dù không trùng tệp.
5. Với OCR, loại ảnh trùng pixel, giữ các ảnh trùng chuỗi trong cùng một tập. Đối chiếu tương quan ảnh cắt với khung biển bên tập phát hiện để giảm trùng chéo. Hai nguồn thiếu ID chung nên không thể loại trừ hết trùng xe. Phạm vi nhận dạng bao gồm một số dạng hai chữ cái, chữ và số, MĐ, kèm bốn hoặc năm chữ số. Không tự sửa ký tự theo mã tỉnh.

## Hình ảnh Việt Nam để kiểm tra riêng

[Hai ảnh và video Gò Vấp](vn-audit.md) có địa điểm và tác giả xác định. Video quay năm 2019, không đại diện cho mọi loại biển mới. [Nhãn kiểm tra](vn-audit.json) do trợ lý quan sát và đánh dấu, chưa được người gán nhãn độc lập xác nhận. Nhãn chỉ bao phủ một số xe. Không dùng chúng để huấn luyện, tính mAP toàn cảnh hoặc tuyên bố hiệu quả xử phạt.

## Quyền sử dụng

- Gajjar và cộng sự (2026), *EdgeVision Dataset*, v1, DOI [10.17632/j82bnw7gsr.1](https://doi.org/10.17632/j82bnw7gsr.1), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Bản `data/edge/LICENSE.txt` đi kèm nguồn. Các thay đổi nêu trên áp dụng cả khi dùng phần ảnh trong tập ghép.
- Người đăng Kaggle ghi Apache 2.0 cho Aneesarom, CDLA Sharing 1.0 cho hquan345, MIT cho hai nguồn biển số. Thông tin này chưa xác nhận quyền đối với từng ảnh hoặc dữ liệu cá nhân trong ảnh.
- Xem [nguồn Wikimedia và giấy phép CC BY-SA 4.0](vn-audit.md) cho video, ảnh mẫu và ghi chú về bản đã xử lý. Xem [điều khoản Ultralytics](https://www.ultralytics.com/license) cho YOLO. Git lưu [kết quả tổng hợp và bản minh họa đã làm mờ](ket-qua-v2/README.md). Dữ liệu huấn luyện, trọng số và ảnh biển số gốc nằm ngoài Git.
