# Kiểm tra M-02 trên web ngày 26/12/2026

M-02 còn mở. Ba ảnh lịch sử được chọn trong trang quét đã đăng nhập. Kết quả dưới đây phản ánh giao diện quan sát được trên web triển khai. Chưa xác minh SHA của bản dựng đang phục vụ.

| Ảnh | Từ chọn ảnh đến nút xác nhận | Từ xác nhận đến thẻ trong vùng nhìn | Tổng sau khi trừ chờ xác nhận | Thẻ đầu | Nguồn riêng của cặp | Hộp YOLO khớp trong lượt gọi API riêng |
| --- | ---: | ---: | ---: | --- | --- | --- |
| Gà | 1.978 ms | 406 ms | 2.384 ms | Đậu phụ | Có | Có |
| Gạo | 6.150 ms | 393 ms | 6.543 ms | Gạo súp lơ | Có | Không |
| Chanh | 8.641 ms | 503 ms | 9.144 ms | Chanh xanh | Không thấy | Có |

Mỗi ảnh có một lượt đo giao diện. Đo từ lúc gửi tệp qua hộp chọn đến khi nút xác nhận hiện, sau đó từ lúc gửi thao tác xác nhận đến khi thẻ đầu hiển thị, nằm trong vùng nhìn và không bị che. Thao tác xác nhận được thực hiện ngay, thời gian chờ đo được làm tròn về 0 ms. Số đo gồm chi phí công cụ điều khiển trình duyệt và thời gian chờ bộ định vị. Thời điểm kiểm tra không bảo đảm là khung hình đầu tiên. Chỉ một trong ba lượt dưới 3 giây.

Ảnh gà và gạo mất thẻ khi bỏ xác nhận. Với ảnh bơ ngoài phạm vi, giao diện không chọn được một nguyên liệu đủ tin cậy và cho phép nhập tay. Tra cứu thủ công bơ vẫn liệt kê ghee, đồng thời ghi rõ không có bản ghi FooDB khớp chính xác và không hiển thị nguồn riêng cho cặp. Đây là liên kết đồ thị chưa được xác minh đầy đủ.

Khi bật cờ dị ứng đậu nành trên tài khoản thử, luồng ảnh gà báo giữ lại một phương án do không xác minh được dữ liệu dị ứng hoặc chế độ ăn. Đã khôi phục cờ về trạng thái ban đầu và tải lại trang cài đặt để kiểm tra. Kết quả này chỉ kiểm tra một trường hợp, không bảo đảm an toàn thực phẩm.

[Biên nhận API](web-fixture-lineage-20261226.json) dùng đúng tệp ảnh và kiểm tra hộp YOLO, tên và phương pháp trong `detectorEvidence`. Nhận diện trên giao diện được báo là gợi ý từ ảnh. Lượt API chạy riêng, vì vậy chưa có liên kết cùng mã yêu cầu với lượt giao diện. Gạo được bộ kiểm tra thị giác đề xuất nhưng không có hộp YOLO khớp. Ảnh bơ trả danh sách nhận diện rỗng. Thời gian API trong biên nhận không thay thế thời gian hiển thị trong bảng.

Để lặp lại, đăng nhập tài khoản thử được cấp quyền, bật chế độ một nguyên liệu tại trang quét, chọn các ảnh trong `evidence/m02-baseline-20261214/images`, xác nhận nhãn và kiểm tra thẻ trong vùng nhìn. Bỏ xác nhận để kiểm tra thẻ biến mất. Có thể chạy `probe-web-fixtures-20261226.py` với hai biến môi trường `M02_TEST_USER` và `M02_TEST_PASSWORD` để đối chiếu nhận diện qua API. Không lưu thông tin đăng nhập vào biên nhận.

Các ảnh trên đã được dùng trước đây. Trạm thu thập vẫn chưa có ảnh mới và đánh giá độc lập theo giao thức ngày 10/12. Cần xác minh bản triển khai, xử lý nguồn còn thiếu, kiểm tra lại độ trễ và hoàn tất bộ ảnh mới trước khi đóng M-02.
