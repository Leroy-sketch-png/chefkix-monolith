# M-02 — kế hoạch cải thiện

Ngày lập: 2026-12-14 (Asia/Saigon). Đây là roadmap; chưa phải kết quả chạy mới hay tuyên bố M-02 đã đạt.

## Trạng thái để lập kế hoạch

- FE có luồng quét một nguyên liệu, người dùng xác nhận riêng, và danh sách nguyên liệu quét được tách khỏi nhập tay. FE revision `212b6283076f43e6bef675a3c22645ba0eba2a67` đang là commit local.
- Backend đã fail-closed khi hồ sơ dị ứng thiếu hoặc có phần tử rỗng/không hợp lệ; thay đổi ở monolith `4522d18`. Compile-only đã chạy thành công offline bằng Maven 3.9.9 / Java 21 với mvn -q -o -pl identity -am -DskipTests compile; không chạy test suite.
- Rerun 13 ảnh cũ: chế độ một nguyên liệu có 7 ứng viên, 5 nhãn khớp và 2 sai (muối → rice; bơ → tofu). Đây là bộ chẩn đoán cũ, không phải cohort độc lập.
- Graph từng trả lựa chọn cho Lemon, Garlic, Tofu và Onion; Chicken/Rice cùng một số nhãn khác trả `source_not_in_graph`. Các kết quả này là quan sát local cũ, không bảo đảm cặp thay thế phù hợp hoặc an toàn.
- Đã chuẩn bị bộ 14 ảnh và phiếu 42 lượt trong [run plan](member-m02-integrated-pipeline-run-plan-20261214.md). Chưa chạy cohort đó.
- LEAD đã xác nhận (2026-12-14): chưa có multipart CLIP image endpoint bên ngoài repos để MEMBER dùng; CROSS_MODAL_RETRIEVAL_BACKEND_URL chưa được thiết lập ở local và staging; phần CLIP/artifacts do LEAD sở hữu. MEMBER không chờ hoặc tự xây lại phần này. M-02 của MEMBER tiếp tục theo ảnh → YOLO nhận diện → người dùng xác nhận → graph gợi ý thay thế đến khi gợi ý thật sự hiển thị. Tìm công thức bằng ảnh là luồng riêng; không tính recipe card vào đường M-02 và không trỏ URL sang vector endpoint.

## Thứ tự cải thiện

### 1. Khóa đúng vai trò từng model và đường đi

1. Giữ hợp đồng hiện có: chỉ nguyên liệu được người dùng xác nhận mới được gửi tới graph; nhập tay vẫn tách riêng.
2. Giữ CLIP và tìm công thức bằng ảnh ở luồng riêng do LEAD sở hữu; không đưa chúng thành điều kiện chạy hay đo latency của M-02 MEMBER.
3. Đo thời gian từ submit ảnh tới gợi ý thay thế của graph hiển thị thật trên UI. Detection, confirmation, recipe card hoặc API response chưa render không phải timestamp kết thúc.
4. Giữ nguyên contract: chỉ nguyên liệu người dùng xác nhận mới được gửi tới graph; manual entries tách riêng. Ghi miss, reject, no-suggestion, withheld, lỗi và timeout; không biến chúng thành pass.

**Đầu ra:** bằng chứng cho photo → YOLO → xác nhận → identity → graph → allergen disposition/abstention → gợi ý hiển thị; đánh dấu từng cạnh code-traced hoặc runtime-observed. Luồng CLIP/photo-to-recipe được ghi chú riêng và nằm ngoài phạm vi đo M-02 MEMBER.

### 2. Thu hẹp ingredient để có positive path thật

| Mức | Ingredient | Cách dùng |
| --- | --- | --- |
| Primary scan target | **Lemon** | Dùng Lemon làm target scan đầu tiên vì đã có ảnh và lịch sử quan sát đường graph. Đây là lựa chọn target để kiểm tra luồng, không tự xác nhận cặp thay thế. Ba ảnh Lemon trong bộ đóng băng vẫn chỉ là 3 ảnh riêng; chạy lặp lại không tạo ảnh độc lập mới. |
| Candidate pair to verify | **Lemon → Lime** | Backlog nêu đây là ví dụ hợp lệ cho câu hỏi scan-target exploration, không phải quyết định Lime thay thế Lemon. Chỉ ghi nhận positive path nếu phiên chạy hiện tại hiển thị đúng identity, graph suggestion và evidence cho đúng cặp; không mặc định Rice vinegar hợp lệ. Giữ riêng chiều nấu ăn: thiếu lime + có lemon không cho phép hệ thống đảo chiều hay tự áp dụng swap. |
| Tiếp theo, chỉ sau khi qua gate | **Garlic** | Có lịch sử graph Garlic powder/Shallot. Chỉ mở rộng sau khi xác minh exact identity, ngữ cảnh cặp, evidence, allergen disposition và ảnh được phép có nhãn kiểm tra được. |
| Hard-negative/control | **Tofu** | Dùng để kiểm tra false accept vì model từng nhầm sữa đậu nành/bơ thành tofu. Không tính Tofu là positive đại diện cho đến khi được nhận diện đúng trên ảnh mới và có đường thay thế được xác minh. |
| Để sau | **Onion** | Lịch sử graph có Shallot/Leek nhưng ảnh cũ chưa có truth label đủ tốt. Chỉ thêm sau khi có ảnh gốc được phép, nhãn độc lập và cặp có provenance. |
| Kiểm tra ranh giới | **Chicken, Rice** | Giữ trong bộ hiện tại để xem nhận diện và trạng thái thiếu graph. Nếu graph vẫn trả `source_not_in_graph`, tính là no-suggestion, không tính là positive substitution hay latency pass. |

Tiêu chí nhận thêm ingredient: nhãn nằm trong vocabulary của checkpoint đang pin; graph có ứng viên với exact identity và provenance; cặp có ngữ cảnh phù hợp nhưng vẫn là ứng viên cho tới khi luồng thật hiển thị; có đường allergen disposition/abstention; và có ảnh được phép, truth label, biến thiên hình ảnh. Không mở rộng cả 30 lớp chỉ để tăng số lượng. Benchmark 30 lớp là việc bổ sung, không phải acceptance gate M-02.

### Resource checklist theo ingredient

Mỗi target/control chỉ được đưa vào cohort khi có một hàng trong ingredient ledger với các trường sau:

1. **Model fit:** tên lớp chính xác theo vocabulary của checkpoint; revision và SHA-256 checkpoint; ngưỡng đang dùng; dạng ingredient trong ảnh. Không đổi tên lớp để ép khớp graph.
2. **Ảnh và quyền sử dụng:** file gốc; URL trang nguồn; tác giả; license/điều kiện attribution; ngày lấy; SHA-256; nhãn hiện diện/vắng mặt cho vocabulary đã pin; ghi chú dạng nguyên/cắt/chế biến, góc chụp, ánh sáng và nền. Dùng nguồn được phép và đa dạng; không bắt buộc ảnh điện thoại hay nguồn hoàn toàn sau thời điểm train. Không dùng ảnh riêng tư mới. Giữ nguyên manifest đã freeze; ảnh mới nằm trong cohort phát triển riêng cho tới khi được review và freeze độc lập.
3. **Identity và graph:** identity/source ID hai đầu; hướng cặp; trạng thái response thực tế; provenance/version; lý do ghi nhận no-suggestion/abstain/error. Không suy ra cặp từ tên gần giống hoặc recipe match.
4. **Pair evidence:** ghi FooDB ID/snapshot và evidence đúng cặp khi UI cung cấp; shared compounds chỉ là evidence được trích dẫn, không tự chứng minh suitability hay safety. Không tạo identity join với FDC/T395 trong M-02.
5. **Allergen disposition:** profile test tổng hợp được lưu rõ; restriction được kiểm tra; candidate visible/withheld/abstained; bằng chứng khôi phục profile. Đây là kiểm tra hành vi fail-closed, không phải cam kết an toàn.
6. **Run provenance:** FE/monolith/AI revisions và image digests; running model hash; browser/host; profile state; timestamp submit → detection/abstention → user decision → graph → visible result/evidence. Lưu cả failure, timeout và no-suggestion.

### 3. Bổ sung ảnh đúng cách, không làm nhiễm cohort

- Với baseline đến 24/12, dùng bộ 14 ảnh đã đóng băng và attribution trong manifest; đây là kiểm tra tích hợp giới hạn, không phải benchmark chất lượng.
- Để tăng bằng chứng cho acceptance, bổ sung ảnh riêng cho các ingredient có positive graph path. Trộn nguyên quả/nguyên liệu cắt, góc chụp, ánh sáng, nền và dụng cụ khác nhau; giữ cùng phạm vi dạng thực phẩm đã định nghĩa.
- Ưu tiên nguồn có trang gốc, tác giả, license và điều kiện attribution ghi được (ví dụ Wikimedia Commons từng ảnh một). Chỉ dùng Open Images hay nguồn khác sau khi kiểm tra quyền sử dụng và nhãn của từng ảnh; không dùng hàng chờ candidate chưa qua review làm truth.
- Đóng băng SHA-256, nhãn hiện diện/vắng mặt cho toàn bộ 30 lớp, dạng thực phẩm, nguồn/license và nhóm ảnh trùng/na ná trước inference. Không đưa lại ảnh đã dùng để chỉnh ngưỡng hoặc chọn fix vào cohort xác nhận.

### 4. Sửa lỗi có căn cứ

- Giữ các ngưỡng hiện tại trong baseline: YOLO `0.20`, UI `0.55`, minimum lead `0.12`. Không chỉnh chúng trên bộ ảnh đang dùng để đo.
- Tập trung chẩn đoán hai false accept đã thấy (muối → rice, bơ → tofu). Ghi raw detections, score, trạng thái UI và quyết định người dùng; không tự thay bằng ground truth trong luồng.
- Nếu sửa detector/UI, dùng cohort phát triển riêng để tìm nguyên nhân và giữ lại trước/sau. Chỉ đánh giá lại trên ảnh đã đóng băng, chưa dùng để chọn sửa đổi.
- Giữ abstain khi thiếu ảnh rõ, identity, graph edge hoặc allergen evidence. Thiếu dữ liệu graph phải hiện là không có đề xuất, không biến thành ứng viên suy đoán.

### 5. Chạy baseline và đo toàn luồng

Trước lượt đầu, pin FE/monolith/AI-service revisions, image digests, running model hash, thiết bị/trình duyệt và profile test có allergen list được lưu rõ ràng. Dùng [run sheet](m02-baseline-20261214/m02-integrated-pipeline-run-template-20261214.csv): warm-up tách riêng, 3 lượt trên 14 ca (42 hàng), và một kiểm tra allergen riêng. Giữ đúng thứ tự, không đổi threshold hoặc ảnh giữa lượt.

Mỗi lượt ghi submit, detection/abstention visible, confirm/reject, graph request, kết quả terminal visible và pair evidence. Báo riêng:

- **Processing-only:** thời gian máy/UI từ submit tới kết quả thay thế nhìn thấy, loại thời gian người dùng cân nhắc.
- **User-inclusive:** có thời gian quyết định/xác nhận của người dùng; nếu không đo thì ghi `NOT_CAPTURED`.
- Mỗi miss, sai nhãn, abstain, thiếu graph, withheld, lỗi và timeout giữ nguyên trong mẫu số. Positive latency chỉ gồm cặp được nhận diện đúng, graph thực sự trả đề xuất và evidence cho cặp được hiển thị. Mốc **<3,000 ms** là nghiêm ngặt; đúng 3,000 ms không đạt. Báo từng lượt cùng median/p95/max và số lượt đạt, không chỉ báo trung bình.
- Kiểm tra dị ứng bằng profile test có Milk, ghi việc candidate bị withheld/abstain, rồi khôi phục profile và xác nhận trạng thái ban đầu.

### 6. Cổng kết luận

Baseline 14 ảnh chỉ trả lời “đường tích hợp hiện tại hoạt động ra sao trên bộ đã đóng băng”; 9 lượt Lemon lặp lại vẫn chỉ là 3 ảnh riêng biệt. Không gọi đó là xác nhận rộng hoặc đóng M-02.

M-02 chỉ được đề xuất đóng khi có: (1) ảnh → YOLO → xác nhận → identity → graph gợi ý thay thế được quan sát trên đúng UI; (2) ảnh được phép, đa dạng, nhãn và hash đóng băng; (3) allergen disposition/abstention cùng evidence cặp khi UI cung cấp; (4) latency từ submit ảnh đến gợi ý thay thế thật sự hiển thị dưới 3 giây, báo cả kết quả không thành công; và (5) build/runtime được pin để tái lập. CLIP/photo-to-recipe là luồng riêng do LEAD sở hữu, không phải điều kiện chặn acceptance của MEMBER. Nếu runner/path scan-to-graph còn thiếu, ghi chính xác thao tác chưa chạy và để acceptance mở.

## Mốc đề xuất

- **14–19/12:** hoàn tất handoff receipt, pin runtime và chuẩn bị baseline M-02 scan-to-graph.
- **20–24/12:** chạy baseline giới hạn trên bộ 14 ảnh, cập nhật run sheet và báo các ca lỗi.
- **25/12–08/01:** khắc phục failure đã xác nhận bằng cohort phát triển tách biệt, rồi thu bằng chứng evaluation trên bộ đã freeze; giữ benchmark 30 lớp ở trạng thái tùy chọn như backlog quy định.

## Ràng buộc

Theo backlog MEMBER hiện tại: không thêm endpoint, không retrain, không sửa Cook Now; không dùng ảnh riêng tư mới. CLIP endpoint/artifacts thuộc LEAD và không phải phần MEMBER phải chờ hoặc dựng lại. Thay đổi contract scan/confirmed list phải được báo LEAD trước.



## Việc kế tiếp

1. **Handoff receipt trên remote default:** dùng evidence sẵn có hoặc fixed response; ghi rõ nguồn/revision FE. Cho thấy confirmed list trước xác nhận, sau xác nhận và sau khi gỡ; kèm một detection chưa xác nhận vẫn bị loại khỏi danh sách. Ghi rõ control nào còn thiếu. Không cần model call mới hay ảnh riêng tư.
2. **Pin và chuẩn bị runtime scan-to-graph:** dùng FE/monolith/AI revisions và image digests mới nhất cùng model hash; cấu hình luồng scan hiện có. Không cần CROSS_MODAL_RETRIEVAL_BACKEND_URL hoặc CLIP upstream cho lượt M-02 này.
3. **Baseline 14 ảnh:** chạy phiếu 42 lượt sau khi runtime FE/monolith/AI và model hash được pin; đo submit ảnh → graph suggestion hiển thị. Không tính detection/recipe card/API response chưa render là hoàn tất. Báo riêng miss, wrong label, no-suggestion, withheld, error và timeout.
4. **Sửa và mở rộng:** dùng cohort phát triển riêng để chẩn đoán lỗi đã xác nhận; chỉ mở Garlic/Onion hoặc thêm positive target sau khi ingredient ledger đủ model fit, ảnh/quyền, graph identity, pair evidence và allergen disposition.
