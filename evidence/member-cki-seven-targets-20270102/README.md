# Báo cáo LEAD — sửa định danh 7 cạnh CKI

**Ngày:** 02/01/2027
**Phạm vi:** sửa định danh đích của 7 cạnh trong product knowledge graph; kiểm tra Scan và Cook Now trên app local. Không ghi dữ liệu lên database production.

## Kết quả

Lần backfill trước đã gán CKI quá rộng hoặc sai cho bảy đích. Các cạnh bị khóa để tránh gợi ý ghép nhầm. Đợt này mỗi đích được gán CKI riêng và cả bảy đã trở lại trong kết quả graph:

| Cạnh | CKI đích | Loại identity | Nguyên liệu gốc nếu là dạng |
| --- | --- | --- | --- |
| goat meat → Lamb | CKI-0229 | ingredient | — |
| salt → lemon juice | CKI-0230 | ingredient_form: juice | lemon, CKI-0039 |
| lemongrass → Lemon zest | CKI-0231 | ingredient_form: zest | lemon, CKI-0039 |
| shallot → Red onion | CKI-0232 | ingredient_form: red cultivar | onion, CKI-0050 |
| tipo 00 flour → All-purpose flour | CKI-0233 | ingredient_form: all-purpose wheat flour | flour, CKI-0026 |
| rock sugar → White sugar | CKI-0234 | ingredient_form: white sugar | sugar, CKI-0066 |
| doenjang → Red miso | CKI-0235 | ingredient_form: red fermented paste | miso paste, CKI-0162 |

“Nguyên liệu gốc” ở bảng trên chỉ mô tả dạng của node. Backend không suy ra rằng dạng đó có cùng thành phần, lượng, dinh dưỡng, Food.id hay FDC record với nguyên liệu gốc.

Graph revision sau sửa là <code>0fe04ddfb2e45c6d5be4b3344bdeab21127d7d813b5f7c97706c7f038a94106e</code>. Database local có **236 node, 284 cạnh, 284 cạnh có alternative CKI khớp đúng node và 0 cạnh cần rà**. Bảy term thành phần đã được chuyển thành bảy node; số hồ sơ ingredient/term tổng thể không tăng. Các cạnh giữ nguyên chiều, context, ratio, culinaryUses và evidence. Tên đích cụ thể được gỡ khỏi alias node cha; nhãn node cha <code>flour</code> được đổi thành <code>Flour</code> để không trùng <code>All-purpose flour</code>.

## Bằng chứng không làm đổi feature hiện có

- API trả <code>200</code> với CKI mới đúng cho cả bảy đích và <code>400</code> với CKI cha/cũ từng bị gán nhầm.
- Các kết quả đối chiếu nguồn qua API của 229 tên graph cũ giống hệt trước sửa: **229 kiểm, 0 khác biệt**.
- Hồ sơ dị ứng của bảy mục được chuyển nguyên trạng, không tạo kết luận an toàn mới. Đối chứng dị ứng vẫn chặn bột mì với wheat, miso đỏ với soy và ghee với milk. Với miso đỏ khi chưa rõ ngũ cốc trên nhãn, kết quả vẫn là unknown.
- Bảy ca Scan và bảy ca Cook Now trả đúng CKI đích, trạng thái policy cho phép có giới hạn; lượng dùng vẫn báo cần căn cứ khi thiếu bằng chứng.
- Bài hồi quy web 9/9 nhóm giữ các ca YOLO ảnh tỏi, ghee bị chặn theo dị ứng sữa, chicken/rice, API CKI đúng/sai/thiếu và Cook Now hiện có. Không ghi nhận page error. Hồ sơ người dùng thử giữ nguyên.

Cook Now dùng một recipe fixture tạm để đi qua UI thật với đủ bảy tên nguồn. Fixture đã xóa sau chạy; các phiên test được hủy. Đây là kiểm tra tích hợp UI/API/policy, không phải xác nhận kết quả nấu ngoài đời.

## Phạm vi FooDB và USDA sau sửa

Các resolver cho 229 tên cũ giữ nguyên kết quả. Bảy đích mới chưa được tự gán FooDB <code>Food.id</code>; API trả null cho cả bảy. Bảng lookup USDA frontend hiện có 77 binding <code>food</code>, 7 binding <code>recipe</code>, 152 <code>unmapped</code> trên tổng 236 CKI. Hai đích dùng lại rule USDA hẹp sẵn có (flour và lemon juice); năm đích còn lại chưa có rule. Có rule lookup không đồng nghĩa mọi dạng/sản phẩm đều có hồ sơ dinh dưỡng phù hợp. Không kế thừa mapping của parent CKI.

## Kiểm thử

- Web local: **18/18 nhóm** cho bảy cặp và policy liên quan; thêm **9/9 nhóm hồi quy**.
- Java: **464 tests, 461 passed, 3 skipped, 0 failed**.
- Python: **83 passed**.
- Frontend CKI/USDA: **51 passed**.

Kết quả máy đọc được nằm trong [xác minh graph](data-verification.json), [API đúng/sai](negative-api.json), [so sánh nguồn 229 tên](source-regression.json), [18 nhóm web cho bảy cặp](seven-web.json), [9 nhóm hồi quy](web-regression.json), và log kiểm thử. Ảnh Scan và Cook Now từng cặp được đính kèm theo CKI.

## Giới hạn và triển khai

CKI mới nhận diện node trong graph; không chứng minh tính thay thế cho mọi ngữ cảnh, không tự tạo lượng/cách dùng và không xác nhận an toàn sản phẩm cụ thể. Năm rule USDA còn thiếu và bảy FooDB Food.id chưa có là việc riêng cần nguồn đối chiếu. Push code không cập nhật MongoDB ở máy khác; runtime production chỉ thay đổi sau khi một migration được phê duyệt và chạy riêng.
