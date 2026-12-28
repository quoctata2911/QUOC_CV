# QUOC CV · Phát hiện dấu hiệu không đội mũ và đọc biển số xe máy

*Helmet Violation Detection and License Plate Recognition System for Motorcyclists*

Hệ thống theo dõi từng xe máy, tìm dấu hiệu người trên xe không đội mũ và thử đọc biển số hai dòng. Mỗi cảnh báo gắn với một thời điểm và một ảnh để người xem kiểm tra. Hệ thống chưa xác định được chất lượng mũ, cách cài quai hay một vi phạm đã xảy ra.

## Xem video Gò Vấp

| Bạn muốn xem gì? | Mở tại đây |
|---|---|
| Hình rõ, chưa vẽ khung | [Video gốc 1920 × 1080 trên Wikimedia](https://commons.wikimedia.org/wiki/File:Saigon_traffic-oVbn3HeLDA0.webm) |
| Xe nào được hệ thống đánh dấu | [Tải MP4 có khung theo dõi, đã làm mờ](https://raw.githubusercontent.com/quoctata2911/QUOC_CV/main/docs/ket-qua-v2/video/preview.mp4) |
| Mốc thời gian và ảnh của từng xe | [7 cảnh báo kèm ảnh](docs/ket-qua-v2/README.md) và [bảng CSV](docs/ket-qua-v2/video/events.csv) |
| Tham số và kết quả máy ghi lại | [Cấu hình đã chạy](docs/ket-qua-v2/config-da-chay.yaml) và [tóm tắt JSON](docs/ket-qua-v2/video/summary.json) |

**Vì sao video trên GitHub bị mờ?** Sau khi mô hình xử lý xong mỗi khung hình, [hàm xuất video](quoccv/infer.py) thu nhỏ cảnh xuống 72 × 40 pixel rồi phóng lên 1280 × 720. Chương trình còn che vùng đầu, biển số và ẩn chuỗi ký tự trong CSV. Bước này giúp bảo vệ người đi đường khi chia sẻ. Mô hình lấy dữ liệu từ khung hình gốc trước khi làm mờ.

Để đối chiếu, mở [video gốc từ giây 25](https://upload.wikimedia.org/wikipedia/commons/c/c6/Saigon_traffic-oVbn3HeLDA0.webm#t=25) và dừng ở **00:25,97**. Trong ảnh dưới, khung cam `#1679 CHECK` ở giữa là xe cần xem. Khung đỏ `#1566 REVIEW` bên phải thuộc xe khác.

[![Khung 779 đã làm mờ, xe 1679 ở giữa và xe 1566 bên phải](docs/ket-qua-v2/video/evidence/1679.jpg)](docs/ket-qua-v2/video/evidence/1679.jpg)

`HELMET` là thấy mũ. `CHECK` là có dấu hiệu đầu trần trong khung hiện tại. `REVIEW` là đã đủ số khung để đề nghị kiểm tra. `?` là chưa rõ. Ảnh minh họa có thể được chọn trước lúc phát cảnh báo.

*Nguồn ảnh và video [Saigon traffic, Karel Bilek, 29/05/2019](https://commons.wikimedia.org/wiki/File:Saigon_traffic-oVbn3HeLDA0.webm). Nhóm đã làm mờ, che chi tiết, thêm khung và bỏ âm thanh. Bản xử lý dùng [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).*

### Xem bản rõ có khung theo dõi trên máy

Sau khi [cài đặt và chuẩn bị trọng số](#triển-khai-từ-bản-clone), chạy lệnh sau trong PowerShell. Chọn thư mục đầu ra mới hoặc trống.

~~~powershell
.\.venv\Scripts\python.exe -m quoccv.infer data/samples/saigon.webm --stride 1 --threshold 0.35 --private --out outputs/xem-ro
Invoke-Item .\outputs\xem-ro\preview.mp4
~~~

**Chế độ `--private` xuất hình rõ** và có thể ghi biển số đầy đủ vào ảnh, HTML và CSV. Chỉ mở trong môi trường được phép. Để chia sẻ, chạy lại từ video gốc, bỏ `--private` và dùng thư mục đầu ra khác. Tăng độ phân giải của MP4 đã làm mờ không khôi phục được chi tiết.

Lệnh trên dùng mô hình demo mặc định. Với gói OCR v2 cục bộ, thêm `--profile runs/ocr_v2` để dùng đúng bốn trọng số của lượt đo bên dưới. Bản v2 cần mã nguồn, hồ sơ và trọng số trong gói đó.

## Kết quả thử nghiệm ngày 27/12/2026

| Phép thử | Kết quả | Cách hiểu |
|---|---|---|
| Tìm đầu trần trên 237 ảnh EdgeVision | F1 86,0% tại ngưỡng 0,35 | Đo theo vùng đầu, trước khi ghép với xe. |
| OCR v2 trên 161 ảnh biển cắt sẵn | Đúng toàn bộ chuỗi ở 115 ảnh (71,43%) | Chưa tính lỗi phát hiện và cắt biển từ video. |
| Video Gò Vấp dài 46,77 giây | 7 cảnh báo, 1 xe có 13 lượt đọc cùng chuỗi | Ít nhất 6 cảnh báo có dấu hiệu báo nhầm. Chưa xác nhận vi phạm nào. |

[![Kết quả so sánh hai bộ đọc biển số trên cùng tập kiểm thử](docs/ket-qua-v2/ocr-test.png)](docs/ket-qua-v2/README.md)

[Biểu đồ huấn luyện](docs/ket-qua-v2/huan-luyen.png) · [Số liệu từng vòng](docs/ket-qua-v2/train/) · [Kiểm tra theo lớp](docs/ket-qua-v2/detectors.json) · [So sánh OCR](docs/ket-qua-v2/ocr/comparison.json)

**[Kết quả bản demo](docs/ket-qua.md)** · [Dữ liệu và giấy phép](docs/du-lieu.md) · [Bối cảnh pháp lý Việt Nam](docs/phap-ly.md)

Ứng dụng chạy từ dòng lệnh, xử lý từng tệp rồi tạo báo cáo HTML xem ngoại tuyến. Đầu vào phải là tệp trên máy. Phiên bản này chưa có dịch vụ web hoặc kết nối camera RTSP.

## Triển khai từ bản clone

Kho Git có mã nguồn, tài liệu, kiểm thử và kết quả đã che thông tin nhận dạng. Dữ liệu huấn luyện và trọng số nằm ngoài Git. Nếu máy đã có `.venv`, bốn trọng số và video mẫu, chuyển thẳng đến [Chạy thử](#chạy-thử).

Trên máy mới có Git, mở PowerShell và tải mã nguồn công khai.

~~~powershell
git clone https://github.com/quoctata2911/QUOC_CV.git
Set-Location QUOC_CV
~~~

### 1. Tạo môi trường

Mở PowerShell tại thư mục chứa `requirements.txt`. Dùng Python 3.11 hoặc 3.12. Nếu máy dùng Anaconda, mở Anaconda PowerShell Prompt trong môi trường có phiên bản Python tương ứng.

~~~powershell
python --version
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install torch==2.6.0 torchvision==0.21.0 --index-url https://download.pytorch.org/whl/cpu
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
~~~

Với GPU NVIDIA tương thích, thay `/whl/cpu` bằng `/whl/cu118` trong lệnh cài PyTorch. Cấu hình đã chạy thử dùng Python 3.12.7, PyTorch 2.6.0 CUDA 11.8 và RTX 3060. Trên Linux, dùng `python3` để tạo môi trường và `.venv/bin/python` để chạy lệnh.

### 2. Chuẩn bị mô hình

Chọn một trong hai cách sau.

- **Đã có trọng số** từ máy huấn luyện hoặc bản `QUOC_CV_Demo.zip` riêng. Chép `bike.pt`, `head_mix.pt`, `plate_mix.pt` và `ocr.pt` vào `weights/` ở thư mục gốc. Chỉ dùng trọng số từ nguồn tin cậy.
- **Tự huấn luyện** nếu chưa có bốn tệp trên. Chạy hai lệnh trong phần [Tái tạo từ mã nguồn](#tái-tạo-từ-mã-nguồn). Bước này cần cả dữ liệu huấn luyện.

### 3. Kiểm tra cài đặt

Lệnh đầu tải và kiểm tra ảnh, video mẫu cùng trọng số khởi tạo `yolo11n.pt`. Bốn mô hình đã huấn luyện phải được chuẩn bị riêng ở bước 2. Có thể bỏ qua lệnh tải nếu chỉ xử lý video riêng. Khi thiếu `saigon.webm`, bộ kiểm thử sẽ bỏ qua bài xuất báo cáo video.

~~~powershell
.\.venv\Scripts\python.exe scripts/fetch_assets.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
~~~

## Chạy thử

Lệnh sau xử lý trọn video Gò Vấp, lấy một trong ba khung hình. Thêm `--limit 30` để kiểm tra nhanh. Chọn thư mục `--out` mới hoặc trống cho mỗi lần chạy.

~~~powershell
.\.venv\Scripts\python.exe -m quoccv.infer data/samples/saigon.webm --stride 3 --out outputs/demo
Invoke-Item .\outputs\demo\index.html
~~~

Thay đường dẫn bằng tệp của bạn để xử lý video riêng hoặc một ảnh.

~~~powershell
.\.venv\Scripts\python.exe -m quoccv.infer "D:\Video\camera-sau.mp4" --out outputs/camera-sau
.\.venv\Scripts\python.exe -m quoccv.infer data/samples/hcmc.jpg
~~~

Nếu bỏ `--out`, chương trình tạo thư mục mới theo thời gian trong `outputs/`. Với ảnh tĩnh, xem `cover.jpg` và `observations.json`. Một ảnh chỉ hiển thị quan sát, chưa đủ để tạo sự kiện nhiều khung.

| Tệp kết quả video | Nội dung |
|---|---|
| `index.html`, `preview.mp4`, `cover.jpg` | Báo cáo, video có khung đánh dấu và ảnh toàn cảnh. Giữ các tệp trong cùng thư mục. |
| `summary.json` | Số khung đã xử lý, mã theo dõi, cảnh báo, biển đạt đồng thuận và thời gian chạy. |
| `events.csv` | Mỗi dòng là một cảnh báo, có ID xe, khung gốc, mốc giây, điểm, số phiếu và đường dẫn ảnh. Nếu chưa có cảnh báo, CSV chỉ có tiêu đề. |
| `evidence/*.jpg` | Ảnh minh họa tại khung có điểm đầu trần cao nhất được chọn cho từng cảnh báo. |

| Tùy chọn | Tác dụng |
|---|---|
| `--stride 1` | Xử lý từng khung. Với video 30 FPS, `--stride 3` giảm xuống khoảng 10 lần quan sát mỗi giây. Bước quá lớn dễ đổi ID. |
| `--limit 100` | Dừng sau 100 khung đã xử lý. |
| `--imgsz 512` và `--bike-imgsz 960` | Kích thước đầu vào cho mô hình đầu và mô hình xe. Phần biển số dùng vùng ảnh gốc. |
| `--device cpu` hoặc `--device 0` | Chọn CPU hoặc GPU. Mặc định tự chọn CUDA nếu có. |
| `--threshold 0.5` | Điểm tối thiểu cho lớp đầu trần. Hiệu chỉnh trên tập validation của camera đích. |
| `--groups` | Thử theo dõi khung bao cả người và xe từ mô hình đầu thay cho mô hình xe riêng. |
| `--private` | Xuất hình rõ. Với video, ghi chuỗi biển khi đủ phiếu. Với ảnh, `observations.json` có thể chứa ngay kết quả OCR của một lần đọc. Chỉ dùng trong môi trường kiểm soát. Mặc định làm mờ toàn cảnh, che vùng đầu và biển đã phát hiện, ẩn chuỗi biển. Kiểm tra lại trước khi chia sẻ. |

## Luồng xử lý của bản demo

1. [Bộ phát hiện và theo dõi](quoccv/vision.py) dùng `bike.pt` để tìm xe máy và mũ. ByteTrack theo dõi xe theo thời gian. `head_mix.pt` phát hiện vùng đầu có mũ hoặc đầu trần. Các lớp được đọc theo tên vì thứ tự nhãn giữa các bộ khác nhau.
2. Ghép từng vùng đầu vào xe dựa trên vị trí tương đối và kích thước. Nếu hai xe có điểm ghép quá gần nhau, bỏ qua vùng đó. Hai người trên một xe có thể khác trạng thái. Không gán vai trò lái xe hay người ngồi sau khi thiếu nhãn. Khi hai dự đoán đối lập chồng lên cùng vùng đầu, hệ thống giữ trạng thái chưa rõ.
3. Khi có dấu hiệu đầu trần hoặc trong khoảng ngắn sau cảnh báo, `plate_mix.pt` tìm biển trên vùng xe ở độ phân giải gốc. Hệ thống bỏ qua biển mơ hồ và chỉ đọc vùng cắt ít nhất 38 × 24 pixel, có tỷ lệ rộng/cao từ 0,65 đến 2,3. [Mô hình OCR](quoccv/ocr.py) dùng CNN, GRU hai chiều và CTC để đọc dòng trên rồi dòng dưới. Ảnh được chuyển sang thang xám và đổi kích thước thành 128 × 64. Bản demo chưa nắn biển nghiêng khi suy luận. OCR v2 trong gói cục bộ có thêm bước nắn theo bốn góc. Mô hình chỉ được học với các biến đổi góc nhỏ khi huấn luyện.
4. [Bộ tổng hợp](quoccv/events.py) cần tối thiểu 3 khung đầu trần trong 7 khung đã xử lý và nhiều phiếu đầu trần hơn phiếu thấy mũ. Một track phát tối đa một cảnh báo. Nếu mất dấu, track mới có thể tạo cảnh báo lặp. Không tính ID là số người hay số xe duy nhất.
5. Chỉ giữ biển khi ít nhất 2 lần đọc cùng chuỗi, chiếm ít nhất 60% các lần đọc đạt ngưỡng trong cửa sổ quanh khung minh họa. Mỗi lần đọc cần điểm ký tự thấp nhất từ 0,65 và đúng dạng mô hình được học. Đồng thuận vẫn có thể sai. Mốc giây dùng FPS tệp gốc, phù hợp với video có tốc độ khung hình cố định.
6. [Chương trình xử lý video](quoccv/infer.py) lưu ảnh, CSV và thống kê, sau đó [tạo báo cáo HTML](quoccv/report.py) để người xem đối chiếu từng cảnh báo với video.

## Tái tạo từ mã nguồn

Sau khi tạo môi trường, chạy từ thư mục gốc. Thay `--device 0` bằng `--device cpu` nếu dùng CPU. Sao lưu trọng số cần giữ trước khi huấn luyện lại.

~~~powershell
.\.venv\Scripts\python.exe scripts/rebuild.py data
.\.venv\Scripts\python.exe scripts/rebuild.py train --device 0
~~~

`rebuild.py data` tải các tệp còn thiếu, kiểm tra SHA-256, tạo nhãn và chia tập. Kích thước ZIP nguồn khoảng 2,2 GB, cần thêm chỗ cho ảnh giải nén, tệp mẫu và trọng số. `rebuild.py train` chạy tuần tự và ghi lại các trọng số cùng tên. Thêm `--baselines` nếu muốn train cả bản phát hiện biển chỉ học ảnh cổng. Có thể dùng `--device cpu` trên máy không có CUDA.

## Huấn luyện và kiểm tra từng phần

~~~powershell
.\.venv\Scripts\python.exe -m quoccv.train helmet --epochs 32 --imgsz 640 --batch 8 --device 0
.\.venv\Scripts\python.exe -m quoccv.train helmet --run head_mix --data data/head_mix/data.yaml --init weights/helmet.pt --epochs 10 --imgsz 512 --batch 12 --device 0
.\.venv\Scripts\python.exe -m quoccv.train bike --epochs 12 --imgsz 640 --batch 8 --device 0
.\.venv\Scripts\python.exe -m quoccv.train plate --run plate_mix --data data/plate_mix/data.yaml --epochs 12 --imgsz 384 --batch 16 --device 0
.\.venv\Scripts\python.exe -m quoccv.ocr --epochs 55 --device cuda:0
.\.venv\Scripts\python.exe -m quoccv.audit --helmet weights/head_mix.pt --bike weights/bike.pt
~~~

Các lệnh train YOLO lưu lịch sử ở `runs/<tên>/results.csv`, kết quả test ở `runs/<tên>_test/test.json` và sao chép trọng số tốt nhất sang `weights`. Ultralytics thêm hậu tố nếu thư mục đã tồn tại. Thêm `--eval-only` để chỉ đánh giá trọng số hiện tại với đúng tham số tập dữ liệu. `quoccv.audit` đo điểm ở ngưỡng cố định trên EdgeVision và đối chiếu một số vùng ở TP.HCM. Mô hình phụ chỉ tham gia phần TP.HCM trong phép đối chiếu này.

Để đánh giá toàn hệ thống cần thêm video camera đích đã gán nhãn theo lượt xe. Dùng [hướng dẫn gán nhãn](docs/gan-nhan.md) để thu thập trường hợp xe đi sát, người ngồi sau, đầu bị che, đêm và trời mưa.
