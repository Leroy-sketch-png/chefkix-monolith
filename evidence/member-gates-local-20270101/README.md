# Nghiệm thu T-03, T-06, T-09 và rà T-08 — 01/01/2027

Phạm vi là bản local `http://localhost:3300`, với image cụ thể trong [runtime/images.json](runtime/images.json). Không triển khai, suy rộng hay đóng cổng cho URL Tailscale. Không sửa code sản phẩm, mapping FooDB/USDA, ngưỡng, quyền gợi ý hoặc hồ sơ dị ứng trong lượt nghiệm thu này.

## Kết luận đóng cổng có phạm vi

| Gate | Trạng thái | Phạm vi đã nghiệm thu |
| --- | --- | --- |
| T-03 | Đạt local — Explorer sản phẩm | Manifest, tệp nút và tệp cạnh trên đĩa khớp provenance API và đầy đủ hash trên giao diện web thật. API nghiên cứu cũng trả VERIFIED với hash trên đĩa. Không đóng đường UI Explorer nghiên cứu riêng. |
| T-06 | Đạt — hành vi từ chối trên image hiện tại | Hai yêu cầu HTTP thật trên một tiến trình cô lập của đúng image AI đang chạy, M-A tin cậy gắn chỉ đọc. Không có quyền ranking, không có hiệu chỉnh đủ điều kiện, không có mạng provider. Cả hai trả abstain, không ứng viên và lý do đúng. Đây không phải kiểm thử hiệu chỉnh dương tính T-07 hoặc UI sản phẩm. |
| T-09 | Đạt local — cửa sổ đọc đã ghi | 65 collection MongoDB, nội dung/tổng số/index không đổi; 3 phản hồi API giống hệt; các tệp artifact graph không đổi trước/sau. Không suy rộng sang mọi thời điểm hoặc các luồng có ghi dữ liệu. |
| T-08 | Thay đổi sản phẩm có chủ đích; tiêu chí nghiêm ngặt vẫn mở | Known conflict tiếp tục chặn. Unknown có cảnh báo và có thể được chọn theo yêu cầu sản phẩm. Không ghi rằng unknown đã được xác nhận không có dị nguyên. |

Xem kết quả máy đọc được trong [SUMMARY.json](SUMMARY.json).

## T-03 — hash, API và web thật

Explorer thật tại `/explore/graph`, chọn Butter. Hash manifest `a187fe108dc2e716169344f3cb120c881a8e481b923351acfd49881cf5a6a01f`, hash nodes `ca26f6001a50c0ebe668019541fe392e6aee87cecd78c89b2429c3090ddbac94`, hash edges `d611e9effb7a0b2b7fd2d5bd9e09d78bb8822681d2955bb1f024cec39a8f403f` đều trùng giữa tệp độc lập, API và DOM giao diện.

- [API composition Butter](explorer/product-butter.json).
- [Hash độc lập trên đĩa](hashes/member-foodb-native-output-20261111.json) và [sau đọc](hashes/member-foodb-native-output-20261111-after.json).
- [Ảnh có graph và hash](web/explorer-source.jpg), [ảnh cận hash](web/explorer-hash-closeup.jpg), [DOM đầy đủ](web/explorer-source.txt).
- [API snapshot nghiên cứu](explorer/snapshot.json) và [bằng chứng cặp](explorer/pair.json) đều HTTP 200. Expected/observed/manifest cùng là `ade85c3312b8d72c851c525d34869e70d759aec144b0d1c2d6d2be6f114c1ef1`.
- [Đối chứng query sai](explorer/invalid-query.json) trả 400.

Trang nghiên cứu riêng `/local-research/graph` báo lỗi render trong lượt mở đầu. Không bật lại tính năng hoặc sửa cấu hình để tạo kết quả đạt; không dùng ảnh Explorer sản phẩm làm bằng chứng UI nghiên cứu. Vì vậy T-03 ở đây đóng cho Explorer sản phẩm đang hoạt động, không phải toàn bộ UI nghiên cứu C5.

## T-06 — HTTP thật, thiếu căn cứ thì từ chối

Chạy [t06_http_probe.py](tools/t06_http_probe.py) trên đúng image `chefkix-local-demo-ai:cook-context-v3`, Docker `--network none`. Bundle M-A có manifest `5e3e5a905de6f60a26ceb7abc2d5c9db100fbd4379bc5d2908ad8c2f14574b5e`; script băm kiểm chứng trước khi nạp. Khóa xác thực thử là tạm trong tiến trình, không lưu vào bằng chứng và không cấp quyền ranking. Không đổi cấu hình của dịch vụ sản phẩm đang phục vụ.

| Đầu vào | HTTP | Kết quả |
| --- | --- | --- |
| ID nguồn chuẩn `0` | 200 | graph ready; abstain; hard_filter_unavailable và calibration_not_ok; không ứng viên |
| `unmapped_control_c5` | 200 | abstain; source_identity_unresolved; graph not_evaluated; không ứng viên |

[Request/response](t06/http.json), [log chạy thành công](t06-http.log). Hai lượt khởi chạy đầu thiếu đường dẫn module/khóa dịch vụ test đã được sửa trong script kiểm thử trước lượt đạt; không sửa ứng dụng để đổi quyết định.

## T-09 — dữ liệu trước/sau

Mốc trước `2027-01-01T15:54:45.961080Z`, mốc sau `2027-01-01T15:55:39.943931Z`. Trong khoảng đó thao tác Explorer gồm chọn nút Butter và fit graph. Snapshot lưu count, SHA-256 canonical EJSON của toàn bộ document, SHA-256 index cho từng collection, không lưu nội dung document người dùng.

- [DB trước](before2/db.json), [DB sau](after2/db.json): 65 collection; 0 khác biệt.
- [API trước](before2/api.json), [API sau](after2/api.json): graph substitutions, Scan photo-substitutions và Cook Now ingredient-policy đều HTTP 200 và toàn bộ phản hồi bằng nhau.
- Nguồn graph được băm lại, giữ nguyên từng byte. Mapping và dữ liệu dị ứng trong MongoDB nằm trong cửa sổ fingerprint này.
- Đối chứng bộ so sánh phát hiện thay đổi count trên một bản sao trong bộ nhớ. Không thực hiện ghi/xóa DB để tạo đối chứng.
- Không đo Redis; đây không phải kết luận cache, rate-limit, log hoặc telemetry không thay đổi.

Giữ nguyên [before](before/db.json)/[after](after/db.json) của lượt đầu bị nhiễu bởi đăng nhập lại. Lượt đó thay đổi users/user_activity, không dùng để kết luận pass. Lượt before2/after2 dùng cùng session. Script không lưu token vào packet; token tạm riêng ở private local.

## Hồi quy Scan và Cook Now

- Scan web thật dùng ảnh banana đã có trong tập kiểm thử, SHA-256 `886708aa043a093ffb19bb78b891b019e406c06d017a71aae8549d6bf114d60d`. YOLO trả banana, điểm hiển thị 0.78. Xác nhận tên, mở gợi ý apple thành công; có hồ sơ Sữa/Mè/Đậu nành và cảnh báo phạm vi thành phần. [Ảnh Scan](web/scan-yolo.jpg).
- Cook Now Banana Bread bước 2: ghee bị chặn do Sữa và nút không thể chọn; dầu dừa là đối chứng có thể chọn, lượng từ nguồn `0.509 cup` cho `115 g` bơ; AI bị xám khi graph có lựa chọn. [Ảnh ghee](web/cook-ghee.jpg), [ảnh đối chứng nguồn](web/cook-source.jpg).
- Không lưu gợi ý mới, không sửa allergy profile, không hoàn thành món. Chỉ chuyển sang xem bước 2 rồi trả lại bước 3 như trước kiểm tra. Các ghi chú nấu sẵn có được giữ.
- Không thấy error/warning trong console hai tab kiểm thử. Đây là smoke test với một ảnh và một recipe, không phải 20 ca mới hoặc chứng minh tuyệt đối không có regression.

## 89 lượt blocked → unknown

Đã đối chiếu đủ 89 lượt qua module policy của container AI đang phục vụ, dùng catalog Mongo active. Kết quả vẫn là 89 unknown, không có allow_bounded. [CSV từng lượt](allergy/review89.csv), [JSON đầy đủ assessment và nguồn backend](allergy/review89.json).

Phân loại rà nội dung là nhãn của người rà, không phải nhãn sự thật dị ứng:

| Nhóm rà | Lượt | Ý nghĩa |
| --- | ---: | --- |
| Thiếu thành phần/recipe/nhãn hoặc căn cứ tuyên bố sản phẩm | 72 | Tên và câu free-from do AI sinh chưa chứng minh đúng sản phẩm hoặc tiếp xúc chéo. |
| Khác nhóm hoặc nhắc nguyên liệu gốc trong vai trò thay thế | 13 | Ví dụ shrimp đối chiếu fish; soy nut butter đối chiếu peanuts/tree nuts; câu “sesame oil substitute: coconut oil”. Không được coi mọi từ khóa là xung đột trực tiếp. |
| Định danh tự mâu thuẫn cần giải quyết trước | 4 | tofu certified soy-free; cottage cheese labeled dairy-free; vital wheat gluten-free seitan base; Dijon mustard mustard-free brand. Chưa xác minh sản phẩm thực, không có kết luận an toàn. |

Nguồn kiểm tra phạm vi thông thường cho 4 tên mâu thuẫn: [FARE — Soy](https://www.foodallergy.org/living-food-allergy/food-allergy-essentials/common-allergens/soy), [FARE — Milk](https://www.foodallergy.org/living-food-allergy/food-allergy-essentials/common-allergens/milk), [Beyond Celiac — Seitan](https://www.beyondceliac.org/gluten-free-diet/is-it-gluten-free/seitan/), [FSA — Mustard](https://data.food.gov.uk/codes/alerts/def/allergen/_mustard%3A2). Các nguồn này nói về thực phẩm/nhóm thông thường; không xác nhận biến thể free-from hay nhãn sản phẩm được AI nêu.

**Không đánh dấu cả 89 lượt là an toàn hoặc là 89 xung đột thật.** Bốn định danh mâu thuẫn cần luồng xác minh danh tính riêng. Lượt này không sửa/bỏ chặn chúng âm thầm, không coi cho phép chọn unknown là biện pháp tăng coverage đã xác minh.

## Bàn giao leader — thay đổi T-08 có chủ đích

Yêu cầu sản phẩm mới của người dùng cho phép giữ mục unknown màu vàng, giải thích hệ thống chưa rõ thành phần và để người dùng chọn sau cảnh báo. Known conflict vẫn chặn, backend được gọi lại trước khi lưu lựa chọn. Đây là thay đổi chính sách hiển thị/quyền lựa chọn, không phải nguồn dị ứng đã đầy đủ hơn.

Vì tiêu chí T-08 cũ đòi unknown bị giữ lại, **T-08 nghiêm ngặt vẫn OPEN / PRODUCT_POLICY_CHANGED**. Không ghi pass theo tiêu chí cũ. Cần leader ghi nhận phạm vi thay đổi và rà riêng 4 định danh mâu thuẫn trước khi tuyên bố hoàn tất T-08.

Bàn giao được ghi vào repository monolith; chưa gửi Slack/email hay cập nhật hệ thống công việc từ xa.
