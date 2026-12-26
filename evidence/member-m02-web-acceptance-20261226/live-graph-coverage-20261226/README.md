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
