# M-02 — kiểm tra tích hợp sau đối chiếu nhánh LEAD

Biên bản này ghi phép thử cục bộ trước triển khai. [Lượt web sau khi merge backend và AI](../deployed-recheck-20261226/web-post-backend-20261226.md) có kết quả và điều kiện còn thiếu mới nhất.

**Trạng thái còn mở.** Hai lượt Docker riêng dùng cùng ảnh lịch sử. FE production, AI, backend và Mongo chạy thật trong mạng thử riêng. Bộ kiểm tra thị giác riêng tư bị tắt trong phép thử này. Các số dưới đây chưa đại diện cho web đã triển khai hoặc thiết bị người dùng.

| Trường hợp | Kết quả quan sát |
| --- | --- |
| Gà | Có hộp YOLO khớp nhãn. Sau xác nhận hiện phương án có nguồn riêng, bỏ xác nhận xóa kết quả. |
| Gạo | Bằng chứng hạt khô, không có hộp YOLO khớp. Sau xác nhận hiện phương án có nguồn riêng, bỏ xác nhận xóa kết quả. |
| Hồ sơ thử có đậu nành | API giữ lại phương án do bằng chứng ràng buộc chưa đủ. Không hiện thẻ. Một trường hợp không chứng minh an toàn dị ứng toàn diện. |
| Sửa tên thành bơ | API trả các cạnh thiếu nguồn riêng. Giao diện không hiện thẻ. Đây là thao tác sửa tên có chủ đích. |

Không gọi đồ thị trước xác nhận trong các lượt thử. [Lượt đầu](first/container-browser-yolo-integration.json) và [lượt lặp](replay/container-browser-yolo-integration.json) lưu kết quả, số đo và ảnh toàn cửa sổ có khung đánh dấu. Hai lượt đều qua kiểm tra ranh giới xác thực của môi trường thử.

| Ảnh | Thời gian ứng dụng, đã trừ chờ xác nhận | Từ tải ảnh đến thẻ, gồm chờ xác nhận và thao tác trình duyệt |
| --- | --- | --- |
| Gà | 2.688 / 2.413 ms | 3.112 / 2.841 ms |
| Gạo | 1.208 / 1.051 ms | 1.551 / 1.383 ms |

Có 4/4 lượt có thẻ dưới 3 giây theo thời gian ứng dụng đã trừ chờ xác nhận. Có 3/4 lượt dưới 3 giây theo thời gian trình duyệt gồm chờ xác nhận. Đây chỉ là hai ảnh lặp lại trong môi trường cục bộ. [Biên bản web trước triển khai](../deployed-recheck-20261226/expanded-audit-20261226.md) ghi 0/8 lượt có thẻ dưới 3 giây sau khi trừ chờ xác nhận và một ảnh mục tiêu không có thẻ.

## Phạm vi bản dựng và kiểm thử

[Biên nhận bản dựng](build-receipt.json) ghi SHA FE, AI và backend cùng mã băm JAR. Backend giữ các thay đổi ánh xạ trên `origin/master` tại `7f303559`. Bản đề xuất thêm nguồn giới hạn cho hai cạnh gạo và bỏ nguồn chanh nguyên quả chưa đủ phạm vi. [Đối chiếu nguồn](../deployed-recheck-20261226/source-scope-review-20261226.md) nêu rõ giới hạn công thức.

Maven offline hoàn tất với 1.076 ca được liệt kê, 0 lỗi, 18 ca bỏ qua theo điều kiện, 1.058 ca đạt. Trong đó kiểm thử Mongo cho luồng ảnh và đối soát đồ thị đã chạy với Mongo dùng một lần. [Biên nhận Maven](reconciled-backend-build.json) ghi mã băm bản dựng và nhật ký. Bốn kiểm thử công cụ tổng hợp kết quả giao diện cũng đạt.

## Các điều kiện còn thiếu

LEAD cần tích hợp các PR FE, AI, backend và hạ tầng, xác minh đúng bản dựng và cấu hình riêng tư đang chạy. MEMBER sẽ chạy lại luồng web, kiểm tra nguồn từng nhãn, ràng buộc dị ứng, bỏ xác nhận, thiếu nguồn và đo đến thẻ trong vùng nhìn. Kết quả cục bộ chưa xác nhận độ trễ của bộ kiểm tra thị giác đang chạy trên web. Không dùng bằng chứng hạt khô để tuyên bố YOLO nhận diện gạo.

Theo [giao thức 10/12](../../lead-m02-yolo-lineage-and-collection-plan-20261210.md), vẫn cần ảnh gốc mới được phép sử dụng, nhãn mù rà soát độc lập, nhóm ảnh không trùng và bản kê được khóa trước suy luận. Hiện có 0 ảnh mới đủ điều kiện và 0 lượt rà soát độc lập. Mỗi lớp cần tối thiểu 50 quan sát dương, 50 âm đã xác minh và 50 dự đoán dương có nhãn biết trước. Cần thêm 60 ảnh chỉ chứa đối tượng ngoài phạm vi. Chưa thể kết luận hiệu năng đủ 30 lớp hoặc đóng M-02.
