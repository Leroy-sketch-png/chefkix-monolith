# Bàn giao CKI cho LEAD ngày 02/01/2027

Đã triển khai trên app local và kiểm tra Scan, Cook Now với graph 229 nút, 284 cạnh. Phần bổ sung CKI và tương thích API đã có bằng chứng kiểm thử. Tích hợp còn mở vì 7 cạnh chưa có định danh đích đủ chính xác và mapping nguồn ngoài còn thiếu. Báo cáo này ghi nhận bản local trước khi đồng bộ Git, không phải biên bản triển khai production.

Code được ghi tại [code-commits.json](code-commits.json), gồm monolith d05d75fd, AI 2e196b6 và frontend be9f50f6. Sau commit đã pull origin/master của monolith và origin/main của AI/frontend, cả ba đều báo đã cập nhật và không có conflict. Biên bản này và cấu hình giữ nguyên byte bằng chứng được bổ sung bằng commit tài liệu tiếp theo. Các thay đổi provider credential fallback có trong commit AI riêng 7ca0a9d.

## Đối chiếu yêu cầu của LEAD

| Yêu cầu | Hiện trạng | Giới hạn |
| --- | --- | --- |
| CKI xuyên suốt graph và nguồn ngoài | 229/229 nút có CKI, 277/284 cạnh có CKI đích khớp nút. FooDB và USDA nhận CKI để kiểm tra đối chiếu. | 7 cạnh khóa chờ rà. CKI của 109 mục đề xuất mới, 40 mục dành chỗ và 1 alias vẫn có trạng thái tạm. Chưa xác minh đủ nguồn cho toàn bộ graph. |
| Giữ object substitution | Giữ tên, context, ratio, culinaryUses, evidence; thêm alternativeCkiId và alternativeCkiStatus. | Tên field thực tế là alternativeCkiId. Không chuyển cạnh thành mảng ID. |
| Fallback tên cho dữ liệu cũ | Cạnh không có CKI dùng tên nếu phân giải duy nhất. Tên và alias phục vụ tìm kiếm và tương thích API cũ. | Cạnh có trạng thái needs_review vẫn khóa dù đã gỡ CKI sai. |
| CKI sai phải báo lỗi, không tự fallback | API tra nguồn bằng CKI trả HTTP 400 khi ID không tồn tại hoặc mâu thuẫn. Scan và policy khóa cạnh lỗi. | API danh sách substitution lọc cạnh không giải được khỏi kết quả, chưa trả một hàng có lý do cho từng cạnh bị loại. |
| Phân biệt ingredient và ingredient form | USDA giữ điều kiện dạng, bộ phận, đơn vị và bản ghi đã ghim. Công thức basmati rice nhận graphCkiId riêng thay vì dùng CKI rice chung để tra. | Chưa xây phân cấp sâu. Không dùng CKI chung để tự khẳng định dữ liệu cho mọi dạng. |
| Đối soát backfill | 229 nút và 284 cạnh trước/sau. Kiểm tra dữ liệu MongoDB với backup xác nhận ngoài các trường CKI và binding phục vụ phát hành, dữ liệu cũ được giữ. | Số cạnh còn trong DB khác số cạnh được trả làm gợi ý. |
| Giữ mapping FooDB/USDA | Kiểm thử đối chiếu 229 tên với resolver cũ, không đổi kết quả. Đối chiếu FooDB qua API cho 79 tên không có chênh lệch, 30 tên có Food.id trong tập đó. | Không thể dùng kết quả không regression để khẳng định full coverage. Bảng nối USDA có 75 khóa food, 7 khóa recipe, 147 tên chưa có khóa quy tắc. |
| Tương thích API và chicken/rice | Giữ endpoint cũ, thêm endpoint query nhận name và ckiId. Đã thử Scan chicken/rice, Cook Now chicken/basmati rice. | Sáu gợi ý từng tra được qua tên/alias bị ẩn sau khi áp dụng kiểm tra CKI chặt hơn. |

## Làm rõ lỗi backfill và tác động hành vi

DB ban đầu chưa có ckiId hoặc alternativeCkiId. Lượt backfill local gán CKI cho 229 nút và 284 cạnh. Khi kiểm tra phát hiện 7 đích bị gán quá rộng hoặc sai, đã gỡ CKI đích đó và đánh dấu needs_review. Đây là vấn đề phát sinh ở bước backfill, không phải CKI sai có sẵn trong DB gốc.

| Cạnh giữ nguyên trong DB | CKI đã gán trong lần backfill đầu | Danh tính ứng với CKI đó | Vấn đề |
| --- | --- | --- | --- |
| goat meat → Lamb | CKI-0139 | goat meat | Ghép cừu vào dê. |
| salt → lemon juice | CKI-0039 | lemon | Ghép nước chanh với quả chanh. |
| lemongrass → Lemon zest | CKI-0039 | lemon | Ghép vỏ chanh với quả chanh. |
| shallot → Red onion | CKI-0050 | onion | Tên đích cụ thể bị ghép vào loại chung. |
| tipo 00 flour → All-purpose flour | CKI-0026 | flour | Tên đích cụ thể bị ghép vào loại chung. |
| rock sugar → White sugar | CKI-0066 | sugar | Tên đích cụ thể bị ghép vào loại chung. |
| doenjang → Red miso | CKI-0162 | miso paste | Chưa xác nhận loại tương cụ thể. |

Tra theo tên với chính sách alias cũ giải được 283/284 cạnh. Cạnh dê → Lamb đã không giải được do quy tắc phân biệt dê/cừu. Khi dùng CKI, 277 cạnh xác định được đích, sáu cạnh còn lại từng giải qua tên/alias nay bị loại khỏi gợi ý graph. Không kết luận thay đổi hoàn toàn không ảnh hưởng hành vi. Cần xác minh từng đích trước khi mở lại.

229 tên dùng 228 CKI do shallot và shallots dùng chung CKI-0062. Catalog có 79 binding existing_v1, 109 proposed_new, 40 reserved_needs_review và 1 proposed_alias. CKI tạm chỉ giúp giữ định danh bản ghi trong graph, không xác nhận tương đương FooDB/USDA hoặc an toàn dị ứng.

## Kiểm thử và môi trường

- Java có 463 phép thử, 460 đạt, 3 bỏ qua. Bao gồm fixture 229 nút/284 cạnh và đối chiếu FooDB. Xem java-test-summary.txt.
- Python có 82 phép thử đạt, gồm graph, CKI, policy dị ứng và hướng dẫn thay thế. Xem python-test-summary.txt.
- TypeScript kiểm tra thành công. Frontend có 50 phép thử CKI/USDA đạt và bộ Cook Now/search có 160 đạt, 2 bỏ qua. Không cộng trùng các lần chạy.
- Có 11 nhóm kiểm tra trên web local đạt, không ghi nhận page error. Scan dùng ảnh tỏi qua YOLO thật, kiểm tra ghee bị chặn với hồ sơ sữa và mở bảng USDA. Cook Now thử chicken và basmati rice, kiểm tra CKI đúng/sai/không tồn tại và bảy cạnh cần rà. Xem web-regression-summary.json và ảnh kèm theo.
- Không đổi hồ sơ dị ứng của tài khoản thử. Các phiên Cook Now mới dùng cho thử nghiệm được hủy, có thể còn trong lịch sử tài khoản demo.
- Image local khi nghiệm thu gồm backend 20270102-cki6, frontend 20270102-cki6, AI 20270102-cki7. Đây là tag image trên máy local, không phải image đã được phát hành công khai.
- Graph revision là 772c2a431add3dcf511e2ab8c59af41025850d5f76be17f09b48f1779ceb9ee3. Catalog SHA-256 sau chuẩn hóa LF là beffd18aaac86266449edc80773bb1b3bd2cf83006d8e7ae7b34ec826794f9e2.

## Dựng lại và phần còn mở

JSON catalog nằm trong culinary/src/main/resources/knowledge/chefkix-ingredient-identities-v2-draft.json. Schema vẫn ghi draft.v2, trạng thái đã đổi thành active_graph_bindings_provisional để phản ánh việc runtime dùng binding nhưng nhiều ID còn tạm. Frontend tạo bảng nối bằng scripts/build-graph-usda-cki.cjs, chế độ CHEFKIX_CHECK_CKI_BINDINGS=1 kiểm tra bảng đã cập nhật.

Graph MongoDB có phiên bản và hash được ghim. Commit/pull không tự nâng DB. Startup backfill mặc định tắt và từ chối sửa khi có release active. AI có tools/upgrade_graph_cki_local.py, tools/refresh_graph_cki_catalog_local.py và tools/verify_graph_cki_local.py, giới hạn cho MongoDB local cô lập. Khi áp dụng cần preview, backup và đúng revision. Backup có dữ liệu DB được giữ private trên máy local.

Fixture graph-node-cki-fixture.json chỉ chứa tên, alias, CKI và đích cạnh để chạy GraphCkiSnapshotTest bằng biến CKI_GRAPH_SNAPSHOT trỏ đến đường dẫn tuyệt đối. Fixture này không đủ để dựng lại toàn bộ nguồn, dị ứng hoặc hướng dẫn của MongoDB local. T-10 cho toàn bộ release còn mở.

Ưu tiên tiếp theo là rà đúng định danh bảy đích, bổ sung lý do loại cạnh qua API, và rà mapping USDA còn thiếu theo dữ liệu nguồn phù hợp. Đợt CKI này chưa chạy lại benchmark 624 hoặc 89 lượt chuyển trạng thái và không đóng thêm T-08. Các chỉ số 442/624 lịch sử không được thay bằng số nút có CKI. Các bằng chứng hash và cửa sổ đọc của T-03/T-09 cũ vẫn thuộc release cũ.

Các file bằng chứng được kiểm tra SHA-256 trong artifact-hashes.json. Tài liệu này được bàn giao qua repo theo yêu cầu người dùng.
