# Đối soát đồ thị trên web ngày 26/12/2026

## Phạm vi

Hai yêu cầu GET công khai đọc danh sách nguyên liệu và đồ thị với giới hạn 500 nút. API trả đủ 229 nút và báo không còn trang tiếp theo. Chưa xác minh phiên bản máy chủ hoặc bản sao cơ sở dữ liệu tương ứng. Không có thao tác ghi dữ liệu.

## Kết quả

- Danh sách nguyên liệu có 145 quan hệ thay thế. Trong đó 144 quan hệ được API đồ thị trả về và một quan hệ bị lọc do trùng định danh.
- Đối chiếu từng nguồn, đích, ngữ cảnh và tỉ lệ cho kết quả trùng khớp hoàn toàn với 144 cạnh từ API. Không có đích thiếu hoặc mơ hồ trong 145 quan hệ đã đọc theo quy tắc đối chiếu hiện tại.
- Có 107 nút chứa quan hệ đã lưu. Sau khi bỏ quan hệ trùng định danh, 123/229 nút không có cạnh đi ra. Một số nút có thể không cần quan hệ thay thế. Kết quả này chưa đánh giá tính phù hợp trong món ăn hoặc an toàn dị ứng.
- Gà và gạo đều có hai đích phân giải được. Ảnh và thời gian hiển thị được ghi trong các lượt nghiệm thu web riêng.

Số 142 nút, 129 cạnh và 64 đích chưa phân giải trong bàn giao trước thuộc mốc khác. Chưa có bản sao và phiên bản triển khai tương ứng để đối soát từng bản ghi. Không thể dùng chênh lệch số lượng để kết luận 64 đích đã được sửa trên web.

## Lỗi ngữ nghĩa còn thấy

Nút `goat meat` vẫn có bí danh `mutton` và `lamb`. Quan hệ đã lưu từ `goat meat` tới `Lamb` vì vậy bị coi là trùng định danh và không xuất hiện trong API đồ thị. Đây là vấn đề đã ghi trong [bàn giao trước](../../detector-graph-20261225/README.md), nay quan sát lại trên web. [Tài liệu USDA FSIS](https://fsistraining.fsis.usda.gov/pluginfile.php/34610/mod_resource/content/9/Food%20Safety%20and%20Labeling%20Policy%20Book.pdf#page=187) phân biệt thịt cừu và thịt dê trong cách gọi theo loài.

Nhờ LEAD rà soát chủ sở hữu bí danh và quyết định cách tách định danh. Chỉ giữ hoặc bổ sung quan hệ thay thế khi có nguồn phù hợp với ngữ cảnh. Kiểm tra tra cứu `lamb`, `mutton`, `goat meat` sau sửa, gồm cả trường hợp không đủ bằng chứng. Không gán tỉ lệ hay kết luận dị ứng từ tên gọi.

## Tái lập

[Bản chụp kết quả](live-graph-coverage-20261226.json) gồm danh sách nút và từng quan hệ. Chạy `python audit-live-graph-coverage-20261226.py` để đọc lại web. Kết quả mới có thể khác nếu dữ liệu thay đổi. Bộ kiểm tra so khớp tên chính xác sau chuẩn hóa khoảng trắng, chữ hoa và Unicode. Nó đối chiếu riêng quy tắc ưu tiên tên chính của đồ thị và quy tắc định danh duy nhất của luồng ảnh. Hai lần GET không tạo một giao dịch cơ sở dữ liệu nguyên tử.

## Đối chiếu hợp đồng gợi ý ảnh theo 30 lớp

Ngày 26/12, API đã triển khai trả trạng thái `recommendations` và ít nhất một đích phân giải được cho cả 30 tên lớp. Có 41 ứng viên phân giải được, trong đó 22 ứng viên thuộc 20 lớp có nguồn HTTPS hợp lệ theo bộ lọc FE của PR #104. Mười lớp chưa có ứng viên đạt bộ lọc nguồn gồm ớt chuông, trứng, gừng, chanh, nấm, hành tây, cá hồi, tôm, cải bó xôi và đậu phụ.

Đây là lượt tra cứu API có xác thực, mỗi yêu cầu dùng một tên nguyên liệu, không gửi ảnh và không khai báo thêm ràng buộc dị ứng. Hồ sơ đã lưu của tài khoản kiểm thử vẫn có thể ảnh hưởng kết quả. Bộ lọc nguồn là quy tắc của PR #104 đang chờ triển khai. Số liệu không chứng minh YOLO nhận đúng, thẻ đã hiển thị, món phù hợp hay an toàn dị ứng.

[Kết quả từng lớp và ứng viên](photo-contract-20261226.json) được tạo bằng [công cụ đối chiếu](audit-photo-contract-20261226.py). Để chạy lại, đặt `M02_TEST_USER` và `M02_TEST_PASSWORD` trong môi trường rồi chạy `python audit-photo-contract-20261226.py`. Công cụ không lưu thông tin đăng nhập. Dữ liệu hiện tại có thể thay đổi.

[PR #68](https://github.com/Leroy-sketch-png/chefkix-monolith/pull/68) đề xuất nguồn cho chanh và chanh xanh. [PR #69](https://github.com/Leroy-sketch-png/chefkix-monolith/pull/69) đề xuất nguồn cho các quan hệ còn thiếu, gồm nấm và nấm hương, với điều kiện định danh và ngữ cảnh chính xác. Hai đề xuất này chưa được xác nhận trên web. Theo bản chụp, nếu dữ liệu không đổi, dự kiến 30/30 lớp và 33/41 ứng viên có nguồn phù hợp bộ lọc. Kết quả này cần được kiểm chứng sau triển khai.
