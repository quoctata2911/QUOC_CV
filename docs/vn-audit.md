# Kiểm tra trực quan trên đường phố TP.HCM

[Tệp nhãn](vn-audit.json) khoanh 9 cụm xe máy và người ngồi trên xe trong 2 ảnh và 6 khung hình. Có 9 vùng đầu nhìn rõ mũ bảo hiểm, 1 vùng bị che cần xem lại và 8 vùng biển số. Các nhãn do trợ lý đánh dấu sau khi quan sát ảnh gốc, độc lập với dự đoán của mô hình. Chưa có người kiểm tra chéo.

**Không có trường hợp nào đủ rõ để gán nhãn không đội mũ.** Có thể dùng các mẫu này để tìm lỗi báo nhầm, bỏ sót mũ hoặc ghép biển số sang xe bên cạnh. Chưa thể dùng chúng để đo tỷ lệ phát hiện người không đội mũ hay độ chính xác OCR.

## Cách đối chiếu

Mỗi mục trong `samples` nêu đường dẫn `path` tính từ thư mục dự án. Với video, đếm `frame` từ 0 ở tốc độ gốc 30 khung hình/giây. Ảnh tĩnh có `frame` bằng `null`. Trường `size` ghi chiều rộng và chiều cao ảnh gốc theo pixel.

Các khung `roi`, `box` và `plates` dùng tọa độ `[x1, y1, x2, y2]` trên toàn ảnh, gốc ở góc trên trái. Biên phải và biên dưới nằm ngoài vùng chọn. Nếu chạy trên ảnh cắt `roi`, cộng lại tọa độ góc trên trái của `roi` vào kết quả trước khi đối chiếu.

1. Xem đúng cụm xe trong `groups`. Khung ngoài bao phần nhìn thấy của xe và người ngồi trên xe. Cờ `occluded` chỉ ra trường hợp bị che. Khung có thể chạm biên ảnh.
2. So sánh từng vùng `heads` với dự đoán. Nhãn `with_helmet` ghi nhận hình ảnh chiếc mũ. Nhãn `uncertain` cần người xem lại và nên bỏ qua khi đếm lỗi. Không thể xác nhận chất lượng mũ hoặc cách cài quai từ các góc quay này.
3. Kiểm tra xem vùng biển số có thuộc cùng xe với người được đánh dấu hay không. Trường `plates` chỉ lưu tọa độ. Danh sách rỗng nghĩa là không thấy đủ biển số để khoanh vùng.

| Ảnh hoặc khung hình | Điểm đáng kiểm tra |
|---|---|
| `hcmc.jpg` | Người mặc áo đỏ và một vùng đầu bị che phía trước. Biển số nằm lệch trái so với người mặc áo đỏ. |
| `smile.jpg` | Chiếc mũ vàng có hình mặt cười nổi bật. Phần dưới xe khuất sau người đi đường và nằm ngoài ảnh. |
| 60 | Xe chở thùng hàng sát lan can. Người phía trước máy quay che một phần xe. |
| 455 | Hai xe gần nhau có biển nhỏ, dễ bị ghép nhầm. |
| 600 | Người đeo ba lô đen, đội mũ sáng màu, xe máy nghiêng nhẹ. |
| 805 | Người mặc áo sáng màu. Xe ở phía sau che một phần bánh xe. |
| 1040 | Mũ xanh trắng, xe chạy giữa dòng đông, một phần thân xe bị che bên phải. |
| 1335 | Người mặc áo đỏ và đeo ba lô ở mép trái. Xe gần máy quay che một phần xe được chọn. |

Chỉ các đối tượng được chọn có nhãn, kể cả trong `roi`. Đối tượng chưa được khoanh có thể vẫn là xe hoặc mũ thật. Các khung hình cùng video có thể chứa cùng một xe nhiều lần. Giữ riêng các mẫu này khỏi dữ liệu huấn luyện và không tính mAP hay tỷ lệ vi phạm từ chúng. Để đánh giá định lượng, cần gán nhãn đầy đủ theo lượt xe từ nhiều camera, có cả trường hợp không đội mũ rõ ràng và điều kiện ban đêm.

## Nguồn và giấy phép

| Tệp gốc trên Wikimedia Commons | Tác giả | Ngày ghi hình |
|---|---|---|
| [Motorcycles in Ho Chi Minh City](https://commons.wikimedia.org/wiki/File:Motorcycles_in_Ho_Chi_Minh_City.jpg) | Christophe95 | 17/07/2018 |
| [Smile in Traffic](https://commons.wikimedia.org/wiki/File:Smile_in_Traffic.jpg) | Jay.Jarosz | 19/02/2014 |
| [Saigon traffic, Gò Vấp](https://commons.wikimedia.org/wiki/File:Saigon_traffic-oVbn3HeLDA0.webm) | Karel Bilek | 29/05/2019 |

Cả ba nguồn được công bố theo [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Nhóm dự án giữ nguyên ảnh và video gốc, bổ sung tọa độ cùng ghi chú vào tệp JSON riêng theo cùng giấy phép. Trường `sha256` trong `sources` dùng để kiểm tra đúng phiên bản tệp trước khi đối chiếu.
