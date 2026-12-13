# Dish scanner — nâng luồng bằng chứng và kiểm tra chi tiết

Ngày chạy: 13/12/2026. Trạng thái: đã sửa và kiểm tra local; chưa commit, push hoặc deploy.

## Đã sửa

- Đọc ảnh thật, từ chối ảnh hỏng/ảnh vượt giới hạn số pixel, sửa chiều EXIF điện thoại, bỏ metadata và giới hạn cạnh dài 1600 px. Không phóng to ảnh nhỏ hay tạo chi tiết giả. Pillow được đưa vào runtime chung để production không phụ thuộc bộ detector tùy chọn.
- LLM trả tên, nguồn bằng chứng, mô tả ngoại hình/vị trí, vùng ảnh và dấu hiệu chưa chắc. Bằng chứng vẫn do LLM tạo, không phải xác nhận độc lập của con người.
- Khi có thành phần khó nhìn, gọi tối đa một lượt kiểm tra chi tiết với ảnh gốc và tối đa ba vùng cắt. Không đưa lại gợi ý tên món trong lượt kiểm tra này; các dự đoán ban đầu vẫn chỉ là giả thuyết. Có thể sửa, bỏ hoặc giữ nguyên liệu ở trạng thái chưa chắc.
- Tách nguyên liệu suy luận/chưa chắc vào uncertainIngredients. UI hiển thị riêng và filter trước khi gửi graph để chúng không trở thành đầu vào thay thế tự động. Chuẩn hóa một số tên đồng nghĩa bằng bảng tường minh; không đoán FooDB ID.
- Tối đa hai retry HTTP 408/429/5xx. Giới hạn 40 giây cho phân tích đầu, 12 giây cho kiểm tra chi tiết; kiểm tra chi tiết lỗi thì trả kết quả ban đầu cùng trạng thái chưa kiểm tra được, giữ nguyên liệu mơ hồ ngoài danh sách actionable.
- Chặn bổ sung sau lượt chạy 10 ảnh: bỏ tọa độ không đúng chuẩn thay vì đoán tỷ lệ; sốt trắng/kem không đủ xác định loại sốt/dairy; màu súp xay không chứng minh thành phần bên trong; tên món hoàn chỉnh không được tự coi là nguyên liệu thô đáng tin.

## Kiểm chứng

- 15 test backend pass: ảnh hỏng, EXIF, giới hạn kích thước, crop, ngữ cảnh, hai retry, nguồn bằng chứng, vùng sai, kiểm tra thành công/thất bại/timeout, không phải đồ ăn, suy luận sốt/súp.
- 13 test frontend pass: hiển thị bằng chứng/chưa chắc và lọc đầu vào graph, cùng các ca nối graph hiện có.
- TypeScript pass; kiểm tra flake8/diff và pip check pass. Chưa làm browser walkthrough hoặc đo upload tới UI/graph.

## So sánh 10 ảnh

Ảnh gốc và ngữ cảnh tên món giống lượt context-name-only trước; manifest/hash được đóng băng trước lượt mới. Ảnh gửi model được chuẩn bị lại bằng JPEG chất lượng 95 và sửa chiều nếu cần. Không gửi danh sách nguyên liệu đáp án. Đây vẫn là bộ phát triển đã được xem trước, không phải tập độc lập.

- API: 10/10 HTTP 200; 1 ảnh tự dùng kiểm tra chi tiết (trứng nấm).
- Thời gian endpoint trung vị: 2347 → 3649 ms; dưới 3 giây: 7/10 → 2/10. Lượt mới dao động 2422–7169 ms. Chưa đạt mục tiêu tốc độ.
- Nhận lại nguyên liệu chính trong nhãn visible_core: 24/25 → 24/25. Đây chỉ là recall trên 25 nhãn chính chọn trước, không phải accuracy/precision toàn bộ nguyên liệu. Súp không có nhãn visible_core nên không tạo điểm đúng giả.
- Gà: sửa được nhầm ớt chuông thành cà rốt. Trứng nấm: không còn hành; nhưng lượt kiểm tra trả omelette thay egg nên chấm thiếu egg trong lượt 10 ảnh. Cá hồi: không còn crème fraîche trong danh sách nhìn thấy.

| Món | Trước | Sau trong lượt 10 ảnh | Kiểm tra chi tiết | ms |
|---|---|---|---|---:|
| beef_mushroom_greens | beef; mushroom; greens; rice | beef; mushroom; greens; rice | not_needed | 4118 |
| chicken_stir_fry | noodles; chicken; bell pepper; sesame seeds; cilantro | chicken; noodle; carrot; sesame seed; coriander | not_needed | 4456 |
| coleslaw | cabbage; carrot; red onion; dill; paprika | cabbage; carrot; red onion; dill; paprika | not_needed | 3621 |
| egg_fried_rice | rice; egg; scallion | rice; egg; green onion | not_needed | 3101 |
| mushroom_omelette | egg; mushroom; onion; herbs | omelette; mushroom | completed | 7169 |
| potato_salad | potato; parsley; mayonnaise | potato; parsley; mayonnaise | not_needed | 2774 |
| prawn_stir_fry | prawn; noodle; bok choy; bean sprout; baby corn; chili pepper; carrot; black pepper | shrimp; noodle; bok choy; bean sprout; baby corn; chili pepper; carrot | not_needed | 4469 |
| salmon_lemon | salmon; lemon; dill; crème fraîche | salmon; lemon; dill | not_needed | 3422 |
| tofu_stir_fry | tofu; broccoli; carrot; bell pepper; rice; sesame seeds; scallion; cilantro | tofu; broccoli; bell pepper; carrot; white rice; sesame seeds; green onion; coriander | not_needed | 3677 |
| tomato_soup | tomato | tomato | not_needed | 2422 |

## Ba ca kiểm tra cuối sau khi thêm chốt xử lý

Lượt 10 ảnh được giữ nguyên, không ghi đè bởi kết quả tốt hơn. Các chốt tọa độ/sốt/súp và yêu cầu tên thành phần được thêm sau khi phát hiện vấn đề trong lượt 10 ảnh. Chỉ ba ca bị ảnh hưởng được chạy lại với code cuối; các ca khác không chạy lại toàn bộ. Vì vậy không ghép lượt cuối vào lượt 10 ảnh để tuyên bố một accuracy mới.

| Món | HTTP | Nguyên liệu dùng được | Chưa chắc/suy luận | ms |
|---|---:|---|---|---:|
| mushroom_omelette | 200 | egg, mushroom | herb | 4978 |
| potato_salad | 200 | potato, parsley, onion, capers | mayonnaise | 3110 |
| tomato_soup | 200 | — | tomato soup | 2191 |

## Còn hạn chế

- Độ chính xác toàn bộ nguyên liệu chưa được đo đủ: danh sách công thức có nguyên liệu ẩn và lựa chọn tùy ý; tên ở ảnh mì/tôm có thành phần rau trộn chưa liệt kê riêng. Chưa có nhãn visual đầy đủ đã review nên không báo precision hoặc F1 giả.
- Không khẳng định đạt 90%. Core recall không đổi trong lượt 10 ảnh. Các ca cụ thể tốt hơn, nhưng thêm bằng chứng và lượt kiểm tra làm độ trễ tăng đáng kể. Không được coi HTTP 200 hay mô tả có vẻ hợp lý là bằng chứng chính xác.
- Các mô tả bằng chứng vẫn có thể sai. Mayonnaise và súp đã được hạn chế bằng quy tắc bảo thủ, nhưng không thể bao phủ mọi sốt hoặc nguyên liệu ẩn. Súp ở ca cuối không có đầu vào chắc chắn để tra graph: đây là abstention hợp lệ.
- Lượt cuối súp vẫn có nhãn suy luận tomato soup (tên món, không phải raw ingredient); nhãn này được để riêng và không vào graph.
- 8 ảnh có kích thước 440×230. Không tải ảnh lớn hơn trong phép so sánh này để giữ bộ ảnh cố định. Cần ảnh đủ chi tiết và nhãn đầy đủ đã review cho đánh giá tiếp theo.

## Artifacts

- frozen-manifest.json: 10 ảnh, hash, ngữ cảnh, nhãn chính và công thức tham chiếu trước lượt chạy.
- predictions.json: nguyên vẹn kết quả 10 ảnh, trước các chốt xử lý cuối.
- final-policy-smoke.json: ba ca chạy với code cuối.
- comparison.csv: so sánh tên nguyên liệu, thời gian, nhãn chính trúng/thiếu.
- receipt.json: checksum code cuối và tình trạng kiểm tra. Không chứa khóa API.
