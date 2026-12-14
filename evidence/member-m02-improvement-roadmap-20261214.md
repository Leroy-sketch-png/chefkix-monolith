# M-02 — kế hoạch cải thiện

Ngày lập: 2026-12-14 (Asia/Saigon). Đây là roadmap; chưa phải kết quả chạy mới hay tuyên bố M-02 đã đạt.

## Trạng thái để lập kế hoạch

- FE có luồng quét một nguyên liệu, người dùng xác nhận riêng, và danh sách nguyên liệu quét được tách khỏi nhập tay. FE revision `212b6283076f43e6bef675a3c22645ba0eba2a67` đang là commit local.
- Backend đã fail-closed khi hồ sơ dị ứng thiếu hoặc có phần tử rỗng/không hợp lệ; thay đổi ở monolith `4522d18`. Compile-only đã chạy thành công offline bằng Maven 3.9.9 / Java 21 với mvn -q -o -pl identity -am -DskipTests compile; không chạy test suite.
- Rerun 13 ảnh cũ: chế độ một nguyên liệu có 7 ứng viên, 5 nhãn khớp và 2 sai (muối → rice; bơ → tofu). Đây là bộ chẩn đoán cũ, không phải cohort độc lập.
- Graph từng trả lựa chọn cho Lemon, Garlic, Tofu và Onion; Chicken/Rice cùng một số nhãn khác trả `source_not_in_graph`. Các kết quả này là quan sát local cũ, không bảo đảm cặp thay thế phù hợp hoặc an toàn.
- Đã chuẩn bị bộ 14 ảnh và phiếu 42 lượt trong [run plan](member-m02-integrated-pipeline-run-plan-20261214.md). Chưa chạy cohort đó.
- Đường hiện tại thấy trong code là YOLO → người dùng xác nhận → graph; CLIP chưa được gọi trong đường đó. Adapter retrieveRecipesFromDishPhoto chưa có call site. DishPhotoRetrievalPanel gọi analyzeDishPhoto qua food-image-analysis endpoint; đây là adapter khác. CLIP route hiện có dùng CROSS_MODAL_RETRIEVAL_BACKEND_URL và trả 503 INTEGRATION_PENDING nếu upstream trống. FE .env.local có key này, nhưng giá trị không parse được thành absolute HTTP(S) URL (có whitespace, không có scheme/colon). AI service hiện chỉ có vector search nhận JSON 512-D vector và text search; không có image-to-CLIP route tương thích FE multipart adapter, còn food-image-analysis dùng Gemini. Dockerfile production cũng không đóng gói FAISS/CLIP artifacts. Không dùng nhầm vector route làm photo endpoint; không in giá trị và không phát sinh model call.

## Thứ tự cải thiện

### 1. Khóa đúng vai trò từng model và đường đi

1. Giữ hợp đồng hiện có: chỉ nguyên liệu được người dùng xác nhận mới được gửi tới graph; nhập tay vẫn tách riêng.
2. Ghi lại vai trò mong muốn của CLIP trong M-02 trước khi nối code. CLIP hiện truy xuất món/công thức từ ảnh; kết quả công thức không phải đề xuất thay thế nguyên liệu.
3. Nếu yêu cầu là YOLO và CLIP cùng xuất hiện trong một hành trình, dùng đường adapter hiện có nếu đáp ứng được; hiển thị rõ nguồn từng kết quả và không cho CLIP tự thêm nguyên liệu đã xác nhận. Không tạo endpoint mới. Nếu yêu cầu là CLIP phải ảnh hưởng trực tiếp tới lựa chọn thay thế, cần chốt hợp đồng và bằng chứng cần thiết trước khi sửa.
4. Cho tới khi CLIP thực sự chạy trong luồng được trình diễn, ghi M-02 là còn thiếu tích hợp; không mô tả panel ảnh món ăn riêng như bằng chứng YOLO/CLIP fusion.

**Đầu ra:** sơ đồ photo → YOLO/CLIP → xác nhận → identity → graph → allergen disposition → đề xuất nhìn thấy được, kèm trạng thái từng cạnh: code-traced, runtime-observed hoặc chưa có.

### 2. Thu hẹp ingredient để có positive path thật

| Mức | Ingredient | Cách dùng |
| --- | --- | --- |
| Primary | **Lemon → Lime** | Ưu tiên làm positive path đầu tiên: đã có 3 ảnh Lemon được đóng băng và có lịch sử trả Lime. Chỉ tính Lime là positive khi identity và evidence cho đúng cặp hiển thị; không mặc định Rice vinegar là thay thế hợp lệ. |
| Tiếp theo | **Garlic** | Có lịch sử graph Garlic powder/Shallot. Chỉ thêm vào cohort sau khi có ảnh được phép, nhãn kiểm tra được và xác nhận cặp/evidence trong phiên chạy mới. |
| Thử thách | **Tofu** | Giữ như hard case vì model từng nhầm sữa đậu nành và bơ thành tofu. Dùng để bắt lỗi dương tính; chưa dùng làm positive đại diện cho đến khi nhận diện được kiểm tra trên ảnh mới. |
| Chưa vào positive | **Onion** | Lịch sử graph có Shallot/Leek nhưng các ảnh camera cũ chưa có truth label và nguồn không đủ để làm cohort. Chỉ thêm sau khi có ảnh gốc được phép và nhãn độc lập. |
| Kiểm tra ranh giới | **Chicken, Rice** | Giữ trong bộ hiện tại để xem nhận diện và trạng thái thiếu graph. Nếu graph vẫn trả `source_not_in_graph`, tính là no-suggestion, không tính là positive substitution hay latency pass. |

Tiêu chí nhận thêm ingredient: model có nhãn tương ứng; graph có ít nhất một cặp với identity và provenance rõ; cặp có ngữ cảnh phù hợp; có đường xử lý allergen; và tìm được ảnh có quyền sử dụng, truth label và biến thiên hình ảnh. Không mở rộng cả 30 lớp chỉ để tăng số lượng.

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

M-02 chỉ được đề xuất đóng khi có: (1) vai trò YOLO/CLIP được chứng minh đúng phạm vi; (2) ảnh được phép, đa dạng, nhãn và hash đóng băng; (3) đường xác nhận → identity → thay thế thực tế → allergen disposition/abstention → evidence cặp; (4) latency end-to-end dưới 3 giây được báo trên nhiều ảnh riêng, cùng toàn bộ kết quả không thành công; và (5) build/runtime được pin để tái lập. Nếu runner hoặc integration còn thiếu, ghi chính xác thao tác chưa chạy và để acceptance mở.

## Mốc đề xuất

- **14–19/12:** chốt vai trò CLIP, ingredient ledger, nguồn ảnh và runtime pin.
- **20–24/12:** chạy baseline giới hạn trên bộ 14 ảnh, cập nhật run sheet và báo các ca lỗi.
- **25/12–08/01:** khắc phục failure đã xác nhận bằng cohort phát triển tách biệt, rồi thu bằng chứng evaluation trên bộ đã freeze; giữ benchmark 30 lớp ở trạng thái tùy chọn như backlog quy định.

## Ràng buộc

Theo backlog MEMBER hiện tại: không thêm endpoint, không retrain, không sửa Cook Now; không dùng ảnh riêng tư mới. Thay đổi hợp đồng scan/confirmed list phải được báo LEAD trước. Kế hoạch này không thay thế quyền sử dụng nguồn ảnh hay quyết định về integration CLIP.



For the next handoff receipt, use existing evidence or a fixed response, name its origin, and show the confirmed-list state before confirmation, after confirmation, and after removal, including one unconfirmed detection. No new model call or private photos are needed for that receipt.
