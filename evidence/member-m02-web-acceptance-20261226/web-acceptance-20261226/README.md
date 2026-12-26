# Nghiệm thu M-02 trên web ngày 26/12/2026

## Kết luận

M-02 còn mở. Trang quét đã hoàn thành một số lượt ảnh đến gợi ý, nhưng chưa đủ bằng chứng để đóng. Phiên bản đang phục vụ chưa được xác minh. Trường hợp sửa nhãn bơ vẫn hiển thị phương án không có nguồn riêng cho cặp thay thế trong giao diện. Bộ ảnh mới và rà soát độc lập theo giao thức ngày 10/12 chưa có.

## Phạm vi và kết quả

Kiểm tra trên [trang quét ChefKix](https://desktop-buiavs5.tail3c6ec8.ts.net/scan) bằng tài khoản thử nghiệm đã được cấp. Dùng ba ảnh lịch sử có trong hồ sơ M-02. Các ảnh này không thuộc bộ đánh giá mới. Phiên thử không thu được phiên bản triển khai, mã HTTP hay log máy chủ.

| Trường hợp | Quan sát trên web | Kết quả |
| --- | --- | --- |
| Gà | Chế độ quét chuẩn hiển thị nhãn chicken, điểm 0,75. Sau khi chọn nhãn và mở đồ thị, thẻ tofu và turkey có ví dụ nguồn cho từng cặp. Ví dụ thuộc món khác, chưa xác nhận phù hợp với món đang nấu. Chế độ một nguyên liệu có một lượt báo không đủ tin cậy. | Đạt luồng giao diện ở chế độ chuẩn. Giao diện không xác nhận rõ hộp phát hiện YOLO. |
| Gạo | Chế độ một nguyên liệu cho xác nhận rice và mở thẻ cauliflower rice, quinoa. Thẻ hiển thị đối chiếu FooDB, nhưng không thấy nguồn riêng cho cặp trong các lượt quan sát. | Luồng có thẻ. Chưa đạt điều kiện nguồn thay thế. Không xác nhận nhãn gạo đến từ YOLO. |
| Bỏ xác nhận | Bỏ chọn rice làm danh sách xác nhận và thẻ gợi ý biến mất. | Đạt với lượt đã thử. |
| Dị ứng | Bật đậu nành trên tài khoản thử, quét và xác nhận chicken. Giao diện giữ lại một phương án do chưa xác minh được dữ liệu dị ứng hoặc chế độ ăn. Không thấy thẻ thay thế trong lượt này. Đã khôi phục và kiểm tra lại thiết lập ban đầu. | Đạt kiểm tra giữ lại phương án trong trường hợp này. Không bảo đảm an toàn dị ứng. |
| Ảnh ngoài phạm vi | Ảnh bơ ở chế độ một nguyên liệu báo không đủ tin cậy. Chế độ chuẩn lại hiện hai nhãn tofu, điểm 0,81 và 0,21. | Chưa đạt nhận diện ổn định với ảnh này. Không dùng điểm mô hình như độ chính xác. |
| Sửa nhãn và thiếu nguồn | Sau khi sửa tofu thành butter, web hiện Ghee với trạng thái không có bản ghi FooDB khớp chính xác, cùng Coconut oil. Không thấy nguồn riêng cho cặp thay thế trong phần thẻ đã kiểm tra. | Chưa đạt yêu cầu chỉ hiển thị gợi ý ảnh có nguồn cho cặp. Cần đối chiếu dữ liệu và phiên bản FE/backend đang chạy. |
| Tự thay thế | Nhập tay canned tomato trả thông báo chưa có liên kết thay thế. Không thấy thẻ tự thay thế trong lượt này. | Đạt kiểm tra giao diện cho đầu vào này. Chưa chứng minh ánh xạ chuẩn phía máy chủ. |

Thông tin FooDB khớp tên hoặc hợp chất chung chưa chứng minh khả năng thay thế khi nấu. Nhãn “Model detected” và thông số PyTorch trên giao diện không xác nhận loại mô hình của từng lượt. Kết quả local trước đây có dấu vết hộp YOLO cho gà và nhãn kiểm tra hạt cho gạo, không thể áp kết luận đó cho web.

## Thời gian hiển thị

Đo bằng đồng hồ công cụ từ lúc bắt đầu gửi tệp qua bộ chọn đến khi thấy tên thẻ trong vùng nhìn của trình duyệt. Kiểm tra vị trí phần tử so với vùng nhìn 720 pixel. Tên thẻ có thể chỉ vừa xuất hiện ở mép dưới. Gà dùng chế độ chuẩn và có thêm thao tác mở đồ thị. Gạo dùng chế độ một nguyên liệu. Không có người dùng chờ trong các lượt tự động.

| Ảnh | Lượt | Tổng quan sát | Thao tác xác nhận tự động | Sau khi trừ thao tác xác nhận |
| --- | ---: | ---: | ---: | ---: |
| Gà | 1 | 7.507 ms | 320 ms | 7.187 ms |
| Gà | 2 | 5.577 ms | 317 ms | 5.260 ms |
| Gà | 3 | 6.610 ms | 317 ms | 6.293 ms |
| Gạo | 1 | 2.515 ms | 310 ms | 2.205 ms |
| Gạo | 2 | 2.539 ms | 293 ms | 2.246 ms |
| Gạo | 3 | 2.655 ms | 299 ms | 2.356 ms |

Trung vị sau phép trừ là 6.293 ms cho gà và 2.246 ms cho gạo. Có 0/3 và 3/3 lượt tương ứng dưới mốc 3.000 ms theo phép đo này. Thời gian gồm độ trễ điều khiển trình duyệt và thời gian quan sát. Việc trừ cả thao tác xác nhận có thể loại cả phần xử lý diễn ra đồng thời. Đây là ước lượng, chưa thay thế phép đo trong ứng dụng đến thẻ có nguồn. Các lượt gạo không đạt điều kiện nguồn nên không tính là nghiệm thu hiệu năng đầy đủ. Kết quả JSON chi tiết ở [biên nhận vùng nhìn](web-20261226-viewport-latency.json).

## Bằng chứng và bước tiếp theo

Ảnh chụp vùng nội dung thực tế gồm [nhãn gà](web-20261226-chicken-detection.jpg), [nguồn gà](web-20261226-chicken-source.jpg), [ánh xạ gạo](web-20261226-rice-mapping.jpg), [bỏ xác nhận](web-20261226-rice-unconfirmed.jpg), [lọc dị ứng](web-20261226-allergy-withheld.jpg), [bơ không đủ tin cậy](web-20261226-butter-no-confidence.jpg), [bơ sau sửa nhãn](web-20261226-butter-corrected-unsupported.jpg) và [cà chua đóng hộp](web-20261226-canned-tomato-no-link.jpg). [Các lượt đo DOM bổ sung](web-20261226-repeated-latency.json) không kiểm tra vùng nhìn và được lưu riêng.

Để đối chiếu với bố cục trang, xem ảnh toàn vùng trình duyệt có khung đánh dấu [nguồn gà](web-20261226-chicken-context.jpg) và [thẻ bơ sau sửa nhãn](web-20261226-butter-context.jpg). Ảnh gốc chưa đánh dấu được lưu riêng cho [gà](web-20261226-chicken-full.jpg) và [bơ](web-20261226-butter-full.jpg).

FE [PR 104](https://github.com/Leroy-sketch-png/chefkix-fe/pull/104) đã có điều kiện giữ lại thẻ ảnh khi đích chưa phân giải hoặc thiếu nguồn hợp lệ cho cặp. Bổ sung kiểm thử qua toàn bộ màn hình sửa tofu thành butter cho cả hai chế độ. 19 ca kiểm thử liên quan đã đạt trong môi trường local. Nguồn thử trong kiểm thử là dữ liệu giả lập. Không suy ra bản sửa đã triển khai.

Phép đo trước chỉ bao phủ chế độ quét một nguyên liệu. Bản FE mới theo dõi cả chế độ chuẩn, ghi riêng thời gian chờ xác nhận, chờ mở đồ thị và từ lúc mở đến khi tên gợi ý xuất hiện trong vùng nhìn. Chỉ ghi lần hiển thị đầu tiên của mỗi lượt quét. 23 ca Jest, kiểm tra kiểu, lint và build production đã đạt tại local. Bốn ca Playwright trên kích thước desktop và mobile đã đạt với dữ liệu giả lập. Xem [biên nhận kiểm thử](fe-timing-verification-20261226.json). Các số này không chứng minh độ trễ trên web đã triển khai.

Năm trường hợp bổ sung đã chạy trên Docker local với dịch vụ AI và backend. Xem [kết quả và số đo local](../local-timing-20261226/README.md). Ba lượt có gợi ý chỉ dùng hai ảnh lịch sử.

LEAD cần đối chiếu phiên bản FE, backend và bộ nhận diện đang phục vụ, tích hợp các PR liên quan, rồi kiểm tra vì sao web còn hiện thẻ thiếu nguồn. Sau triển khai, MEMBER cần kiểm tra lại gà, gạo, sửa nhãn, dị ứng và thẻ không có nguồn. Đo bằng mốc thời gian trong ứng dụng đến thẻ có nguồn thực sự xuất hiện và ghi riêng thời gian xác nhận.

Trạm thu thập tại máy chưa có tệp ảnh mới hoặc lượt rà soát độc lập. Lần mở camera không có khung hình dùng được. Cần ảnh gốc có quyền sử dụng và người rà soát độc lập theo giao thức ngày 10/12. Không dùng ảnh lịch sử hoặc ảnh tổng hợp thay thế. Chưa có kết quả khảo sát người dùng hay phép đo trên thiết bị thật.
