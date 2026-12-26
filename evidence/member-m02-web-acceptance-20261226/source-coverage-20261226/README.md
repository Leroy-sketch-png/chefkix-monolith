# Nguồn cho quan hệ thay thế đã quan sát trên web

## Phạm vi

Đề xuất gắn nguồn cho 10 quan hệ hiện có thuộc 9 lớp gồm ớt chuông, trứng, gừng, nấm, hành tây, cá hồi, tôm, cải bó xôi và đậu phụ. PR #68 xử lý riêng chanh và chanh xanh. Không sửa dữ liệu đồ thị, trọng số, mô hình hoặc quy tắc lọc dị ứng.

Mỗi nguồn chỉ gắn khi tên chính, bí danh, nhóm, đơn vị, cờ dị ứng, trạng thái phổ biến, đích, ngữ cảnh và tỉ lệ của bản ghi khớp dữ liệu đã quan sát. Quan hệ bị sửa, trùng, có nguồn từ danh mục khác hoặc có bằng chứng kỹ thuật riêng sẽ không tự nhận nguồn này. Nguồn công thức chỉ áp dụng cho ví dụ được dẫn. Tỉ lệ và món trong ảnh chưa được xác minh.

## Kết quả và giới hạn

- Lượt tra cứu web ngày 26/12 ghi nhận 20/30 lớp có ít nhất một ứng viên đạt bộ lọc nguồn của FE #104. Có 22/41 ứng viên đã phân giải đạt bộ lọc. Xem [đối chiếu và dữ liệu](https://github.com/Leroy-sketch-png/chefkix-monolith/tree/member/m02-web-recheck-evidence-20261226/evidence/member-m02-web-acceptance-20261226/live-graph-coverage-20261226) trong PR bàn giao #67.
- Kiểm thử cục bộ đối chiếu nguồn với bản chụp trường dữ liệu công khai của 10 nguyên liệu, gồm chanh từ PR #68. Nếu dữ liệu và kết quả phân giải giữ nguyên, hai PR sẽ có nguồn cho ít nhất một ứng viên của cả 30 lớp, dự kiến 33/41 ứng viên. Đây là dự kiến theo bản chụp, chưa xác nhận sau triển khai.
- Tám ứng viên còn lại chưa được gắn nguồn trong đề xuất. Chúng gồm tỏi và hành tím, gừng và riềng, chanh và giấm gạo, nấm và cà tím, hành tây và tỏi tây, cá hồi và cá hồi Bắc Cực, cải bó xôi và cải cầu vồng, đậu phụ và paneer. Cần nguồn đúng chiều và ngữ cảnh trước khi bổ sung.
- Việc có nguồn không chứng minh món trong ảnh phù hợp, tỉ lệ đúng hoặc an toàn dị ứng. Vẫn cần nghiệm thu ảnh, YOLO, xác nhận, hiển thị và độ trễ trên web sau triển khai.

## Tái lập

Chạy `python verify-source-coverage.py` từ thư mục này để kiểm thử commit hiện tại bằng Maven trong container không có mạng. [Biên nhận kiểm thử](maven-test-receipt.json) ghi commit, số ca và kết quả. [Bản chụp](../../../culinary/src/test/resources/m02/observed-ingredients-20261226.json) chứa các trường công khai dùng trong kiểm thử. Công cụ `capture-observed-ingredients.py <đường-dẫn-mới>` tạo bản chụp mới từ API công khai mà không ghi đè tệp có sẵn.
