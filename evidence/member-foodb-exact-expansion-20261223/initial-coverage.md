# Độ phủ ánh xạ FooDB và ChefKix

Báo cáo này ghi nhận đường cơ sở trước thay đổi. Xem [báo cáo mở rộng](README.md) để biết các liên kết đã bổ sung và kết quả kiểm thử.

Đối chiếu bản FooDB 1.0 ngày 07/04/2020 với các danh mục trong [monolith](https://github.com/Leroy-sketch-png/chefkix-monolith/commit/82402c66f63f0ca1fa1b1109f590a28a6d7bc42e), ngày 22/12/2026 theo UTC.

## Kết quả

| Phạm vi | Tên khác nhau | Trùng tên duy nhất trong FooDB | Tên có trong ánh xạ v1 đã rà soát |
| --- | ---: | ---: | ---: |
| Danh mục hạt giống ChefKix | 79 | 25 | 25 |
| Nguyên liệu trong bộ công thức duy trì | 180 | 44 | 16 |
| Danh mục đồ thị GISMo bản 4 | 6.632 | 365 | 24 |
| Hợp các phạm vi đã kiểm tra, gồm từ vựng cục bộ | 6.721 | 367 | 25 |

Bộ công thức có 264 lượt tên, tương ứng 180 tên khác nhau. Các phạm vi có phần giao nhau nên không cộng các dòng. Danh mục GISMo là từ vựng đồ thị mà ChefKix có thể tra cứu, chưa đại diện cho toàn bộ nguyên liệu trong ứng dụng.

FooDB có 992 bản ghi thực phẩm trong bản đã đối chiếu. Trong 367 tên trùng ở hợp các phạm vi, 362 tên có ít nhất một liên kết hợp chất trong hồ sơ FooDB được kiểm tra. Còn 342 tên trùng chưa có ánh xạ v1 được rà soát. Các con số này chưa xác nhận từng dạng nguyên liệu hoặc khả năng thay thế.

## Cách đếm

- Đọc tên thực phẩm từ bản FooDB 1.0 đã ghim, kiểm tra nguồn và mã công khai của các ánh xạ v1.
- So tên sau khi chuyển chữ thường, đổi dấu gạch dưới thành khoảng trắng và gộp khoảng trắng. Mỗi tên chỉ tính một lần. Không gộp từ đồng nghĩa, biến thể số nhiều hoặc dạng chế biến.
- Kiểm tra liên kết hợp chất bằng mã thực phẩm công khai trong hồ sơ FooDB. Một liên kết có mặt chưa chứng minh hai nguyên liệu có hợp chất chung hay phù hợp để thay thế.
- Đối chiếu danh mục ánh xạ [v1](https://github.com/Leroy-sketch-png/chefkix-monolith/blob/master/culinary/src/main/resources/knowledge/chefkix-ingredient-identities-v1.json), [danh mục GISMo](https://github.com/Leroy-sketch-png/chefkix-monolith/blob/master/culinary/src/main/resources/knowledge/native-ingredient-catalog-v4.jsonl) và [tên nguyên liệu công thức](https://github.com/Leroy-sketch-png/chefkix-monolith/blob/master/culinary/src/test/resources/maintained-recipe-ingredient-names-v1.txt).

## Đề xuất

Ưu tiên rà 28 tên trùng trong bộ công thức chưa có ánh xạ v1, gồm cucumber, avocado và cabbage. LEAD xác định phạm vi cần mở rộng. MEMBER kiểm tra từng định danh và dạng nguyên liệu trước khi cập nhật danh mục. Với phạm vi GISMo rộng hơn, cần xem xét quyền sử dụng và bằng chứng cho từng bản ghi.

Nguồn FooDB được ghi tại [biên bản nguồn và giấy phép](https://github.com/Leroy-sketch-png/chefkix-monolith/blob/master/evidence/member-foodb-source-20261114/README.md). Bản dữ liệu dùng giấy phép CC BY-NC 4.0. Quyền sử dụng thương mại cần được xác nhận riêng.
