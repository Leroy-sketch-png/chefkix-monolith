# Kiểm tra gửi lại bài đăng nấu ăn (cục bộ)

Cần Windows PowerShell, JDK 21, Maven (`mvn`), MongoDB (`mongod`) trên PATH,
cache Maven đầy đủ cho chế độ offline và cổng 127.0.0.1:37230 còn trống.
Chạy một lệnh từ thư mục monolith:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File tools/verify-cooking-replay.ps1
```

Script chỉ khởi động MongoDB riêng trên loopback, dừng khi xong và giữ lại
thư mục tạm để xem log. Không dùng dữ liệu thật, dịch vụ triển khai hay Kafka.
Test dùng controller, service, repository và bộ xử lý XP thật; chỉ thay thế
vận chuyển Kafka, kiểm duyệt và thông tin hiển thị. Hai yêu cầu tạo bài cùng
lúc phải cho một 201 và một 409; bỏ qua phần thân của 201 để mô phỏng mất
phản hồi sau khi ghi. Tra cứu đúng chủ sở hữu và phiên nấu, sau đó liên kết
đồng thời và gửi lại. Test chuyển chính sự kiện đã phát hai lần vào bộ xử lý XP.

Kỳ vọng: một bài đăng, phiên POSTED, pending XP = 0, XP liên kết = 35;
người nấu 100 -> 135, tác giả 10 -> 14. Hai lần liên kết đồng thời tạo hai
sự kiện LINKING_POST và hai CREATOR_BONUS; lần gửi lại không tạo thêm.
Mỗi sự kiện được giao hai lần vào bộ xử lý XP, tổng cộng 8 lượt, nhưng mỗi
người chỉ có một biên nhận XP tương ứng trong MongoDB. Test đọc lại bài đăng,
phiên và hồ sơ từ MongoDB. Ở chế độ trình duyệt tùy chọn, trình duyệt bỏ phản
hồi sau khi API tạo bài thành công; máy chủ không tự ngắt phản hồi. Đây là bằng
chứng tích hợp cục bộ, không phải bằng chứng về hệ thống đang chạy hay Kafka thực.
