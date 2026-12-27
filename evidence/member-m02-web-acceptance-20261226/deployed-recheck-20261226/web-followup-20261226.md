# M-02 — kiểm tra lại trên web và hồ sơ dị ứng đã lưu

M-02 còn mở. Các lượt dưới đây dùng ảnh lịch sử, không phải bộ đánh giá độc lập theo giao thức 10/12. Chưa có xác nhận SHA đang phục vụ.

## Lượt đầy đủ lúc 03:57 UTC

Trong 14 ảnh có 9 ảnh mục tiêu và 5 ảnh đối chứng. Tám trong chín ảnh mục tiêu hiển thị thẻ sau xác nhận. Bốn ảnh có hộp YOLO khớp trong phản hồi API. Chỉ ảnh gà 01 đồng thời có hộp khớp và nguồn gắn với cặp của thẻ đầu tiên. Ảnh gà 03 không được đề xuất. Ba ảnh gạo có thẻ mang nguồn nhưng không có hộp YOLO khớp. Ba thẻ chanh đầu tiên thiếu nguồn cho cặp.

Cả tám lượt xóa kết quả khi bỏ xác nhận. Không ghi nhận yêu cầu đồ thị trước xác nhận trong 14 lượt. Thời gian đến thẻ trong vùng nhìn, sau khi trừ chờ xác nhận tự động, là 7.213–12.417 ms, trung vị 8.732 ms. Có 0/8 lượt dưới 3 giây và 0/5 lượt có nguồn cho thẻ đầu tiên dưới 3 giây. Các ảnh đối chứng không được người kiểm tra xác nhận. Kết quả này chưa chứng minh ứng dụng tự từ chối mọi đối chứng.

[Dữ liệu lượt đầy đủ](deployed-followup-0357-20261226.json) ghi từng ảnh, nguồn và thời gian. Các nguồn được đối chiếu theo cấu trúc phản hồi, tên cặp và đích đã phân giải. Ví dụ công thức chưa chứng minh việc thay thế phù hợp với món trong ảnh.

## Kiểm tra hồ sơ dị ứng trên giao diện lúc 04:01 UTC

Trên tài khoản thử được cung cấp, hai danh sách dị ứng ban đầu đều rỗng. Nhóm lưu tạm đậu nành, xác minh cả hồ sơ và cài đặt, rồi quét ảnh gà và xác nhận trên giao diện. Yêu cầu giao diện không gửi thêm ràng buộc đậu nành. Phản hồi máy chủ áp dụng hồ sơ đã lưu, trả trạng thái thiếu bằng chứng và không có ứng viên. Giao diện hiển thị trạng thái, không có thẻ; bỏ xác nhận xóa trạng thái. Hai danh sách đã được khôi phục và đọc lại. Lượt này kiểm tra một ràng buộc cụ thể, chưa xác nhận an toàn dị ứng tổng quát.

[Kết quả không chứa thông tin hồ sơ hoặc token](deployed-saved-allergy-20261226.json) và [mã kiểm tra](deployed-saved-allergy-audit-20261226.mjs) ghi điều kiện khôi phục.

## Hai lượt đo tập trung

Lượt lúc 04:02 UTC dùng ba ảnh gà, gạo và chanh. Gà 01 có hộp YOLO và thẻ đầu tiên có nguồn sau 2.453 ms. Gạo 01 mất 8.233 ms và thiếu hộp YOLO. Chanh 01 mất 8.974 ms và thẻ đầu tiên thiếu nguồn. Đây là một lượt riêng trên ảnh đã biết. Lượt lúc 04:03 dùng lại ba ảnh, lần lượt mất 8.663, 8.312 và 9.284 ms. Gà 01 lại vượt 3 giây. Cần đo thêm trên bộ ảnh mới và môi trường triển khai đã xác minh.

[Dữ liệu 04:02](deployed-screens-0402-20261226.json), [dữ liệu 04:03](deployed-screens-0403-20261226.json) và [ảnh toàn vùng trình duyệt có khung đánh dấu](web-screens-0403/) được lưu riêng. Hộp YOLO được xác minh từ phản hồi API. Giao diện đang phục vụ chưa hiển thị rõ nguồn nhận diện trên màn hình xác nhận.

## Việc còn mở

LEAD cần tích hợp và triển khai các bản sửa giao diện, hạ tầng và hiệu năng. MEMBER cần nghiệm thu lại sau triển khai. Bộ ảnh gốc mới với nhãn được rà soát độc lập theo giao thức 10/12 vẫn chưa có. Trạm thu thập hiện có 0 ảnh.

[Trạm thu thập cục bộ](capture-workstation/README.md) có bảng tiến độ theo lớp và kiểm tra nhãn độc lập trước khi xuất. Kiểm thử trạm dùng camera giả lập trong thư mục tạm. Dữ liệu này không được tính vào bộ ảnh thật. Người chụp cần xác nhận quyền sử dụng và người khác cần rà soát nhãn.

## Chẩn đoán cục bộ với vùng giữa ảnh

Trên 14 ảnh lịch sử, thử YOLO với ảnh đầy đủ và vùng giữa chiếm 60% mỗi chiều. Hai cách lần lượt nhận đúng nhãn mục tiêu ở 5/9 và 6/9 ảnh. Hợp kết quả đạt 7/9, thêm gà 02 và gạo 03. Đây là đối chiếu nhãn ở mức ảnh, chưa có hộp chuẩn để chấm vị trí.

Trong chín ảnh mục tiêu, số cặp ảnh và nhãn dự đoán được ghi là vắng mặt lần lượt là 5, 7 và 10 khi dùng ảnh đầy đủ, vùng giữa và hợp hai cách. Năm ảnh đối chứng có 3, 4 và 5 cặp tương ứng. Vùng giữa còn nhận chanh trên một ảnh đối chứng. Trung vị thời gian suy luận CPU riêng từng cách là 2.005 và 2.215 ms. Chạy cả hai sẽ phát sinh thêm chi phí. Chi phí này chưa được đo trên web.

Thử nghiệm dùng cùng ảnh lịch sử, không tạo ảnh mới cho bộ đánh giá. Chưa có bằng chứng độc lập để bật cách xử lý này trong sản phẩm. [Kết quả từng ảnh](yolo-center-crop-20261226.json) và [mã chẩn đoán](diagnose-yolo-center-crop.py) dùng mô hình YOLO cố định, ngưỡng 0,20 và đầu vào 640. Mã chạy trong môi trường AI với manifest và ảnh lịch sử đặt tại `/tmp/m02-cases.json` và `/tmp/m02-images`.

## Chẩn đoán ngưỡng nhận diện

Trên cùng bộ ảnh lịch sử, lọc dự đoán sau bước loại hộp trùng của một lượt suy luận ở ngưỡng 0,05 cho thấy ảnh đầy đủ nhận đúng nhãn mục tiêu ở 5/9 ảnh với ngưỡng 0,20 và 7/9 ảnh với ngưỡng 0,10. Số cặp ảnh và nhãn được ghi là vắng mặt tăng từ 5 lên 9 ở ảnh mục tiêu và từ 3 lên 6 ở ảnh đối chứng. Hai ảnh gạo vẫn không có dự đoán gạo ở cả hai ngưỡng. Ảnh gạo 03 có điểm 0,114 với ảnh đầy đủ.

Kết quả chỉ mô tả nhãn ở mức ảnh. Việc lọc sau bước loại hộp trùng có thể khác khi chạy riêng ở từng ngưỡng. Giao thức nghiệm thu vẫn cố định ngưỡng 0,20. Chưa có cơ sở độc lập để đổi ngưỡng hay công bố mức cải thiện trên web. [Kết quả](yolo-threshold-20261226.json) và [mã chẩn đoán](diagnose-yolo-threshold.py) dùng cùng mô hình và đầu vào 640.

Ở ảnh gạo 01, YOLO nhận nhầm chanh với điểm 0,705 trên ảnh đầy đủ. Ở ảnh gạo 02, vùng giữa nhận nhầm đậu phụ với điểm 0,575. Cả hai ảnh không có dự đoán gạo từ 0,05 trở lên trong lượt này. Đây là dấu hiệu nhầm lớp của bộ dò trên hai ảnh đã biết. Chưa đủ bằng chứng xác định nguyên nhân trong dữ liệu huấn luyện hoặc suy rộng cho mọi ảnh gạo.
