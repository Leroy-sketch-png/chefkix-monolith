# M-02 · Nghiệm thu web và chẩn đoán độ trễ ngày 26/12/2026

**M-02 còn mở.** Bản web được kiểm tra đã hiện thẻ gợi ý cho ảnh gà và gạo, nhưng cả sáu lượt đều vượt 3 giây. Ba lượt gạo thiếu hộp YOLO khớp trong chính phản hồi nhận diện. Chưa xác minh được mã phiên bản máy chủ đang phục vụ.

## Luồng trình duyệt

Mười lượt dùng lại các ảnh có sẵn, trình duyệt Chrome ở vùng nhìn 1280 × 900. Script xác nhận bằng thao tác trên giao diện và đo đến khi tiêu đề thẻ nằm trong vùng nhìn. Thời gian máy gồm từ lúc gửi ảnh đến khi nút xác nhận sẵn sàng, cộng thời gian từ lúc nhấn xác nhận đến khi tiêu đề hiển thị. Thời gian chờ xác nhận được ghi riêng.

| Ảnh | Tiêu đề hiện | Hộp YOLO khớp | Nguồn trong vùng nhìn | Trung vị thời gian máy | Dưới 3 giây |
| --- | ---: | ---: | ---: | ---: | ---: |
| Gà | 3/3 | 3/3 | 3/3 | 5.958 ms | 0/3 |
| Gạo | 3/3 | 0/3 | 3/3 | 6.636 ms | 0/3 |

Phép đo ban đầu lấy tâm của hình chữ nhật bao quanh liên kết. Liên kết xuống dòng có thể bị đánh dấu khuất dù chữ vẫn hiển thị. Lượt đo mới kiểm tra từng dòng và thay thế số liệu vùng nhìn của lượt ban đầu. [Lượt ban đầu](live-ui-refresh-20261226.json) được giữ để đối chiếu.

Không có yêu cầu đồ thị trước xác nhận trong 10 lượt. Cả 9 lượt đã xác nhận đều xóa bảng khi bỏ xác nhận. Ba lượt chanh không hiện thẻ khi phản hồi thiếu nguồn phù hợp. Ảnh bơ không trả nhãn bơ trong lượt kiểm tra. Các kết quả này chỉ mô tả những ảnh và lượt chạy đã chọn.

Khi lưu dị ứng đậu nành vào tài khoản thử, web trả trạng thái thiếu bằng chứng, không hiển thị thẻ và xóa bảng khi bỏ xác nhận. Máy chủ áp dụng dị ứng đã lưu dù yêu cầu giao diện không gửi lại trường này. Hồ sơ thử đã được khôi phục và đọc lại. Kết quả không chứng minh an toàn dị ứng trong mọi tình huống.

Xem [kết quả từng lượt đã hiệu chỉnh](live-ui-fragments-20261226.json), [ảnh đầu vào và mã kiểm tra](ui-fixtures.json) và [kiểm tra dị ứng](live-saved-allergy-refresh-20261226.json). Hai nguồn được thấy trong phản hồi là ví dụ công thức, chưa đủ để suy ra mọi trường hợp thay thế đều phù hợp.

## Thời gian nhận diện

Chín yêu cầu API riêng, ba lượt cho mỗi ảnh, ghi lại thời gian máy chủ trả về. Đây không phải chín lượt trình duyệt trong bảng trên.

| Ảnh | YOLO | Đề xuất thị giác | Đối chiếu thị giác | Tổng phía máy chủ |
| --- | ---: | ---: | ---: | ---: |
| Gà | 308 ms | 4.052 ms | 427 ms | 4.778 ms |
| Gạo | 338 ms | 4.458 ms | 414 ms | 5.196 ms |
| Chanh | 309 ms | 5.475 ms | 292 ms | 6.161 ms |

Mỗi ô là trung vị của trường tương ứng. Các bước có thể chạy chồng lấn nên không cộng các trung vị để suy ra tổng. Số liệu chỉ ra bước đề xuất thị giác cần được điều tra trước về độ trễ, chưa xác định thời gian xử lý bên trong dịch vụ riêng. Xem [số liệu gốc](live-stage-profile-20261226.json), [bộ ảnh](live-fixtures.json) và [script đo](profile-live-detection-stages.py).

## Thử nghiệm cục bộ

YOLO chạy trên 23 ảnh có nhãn mục tiêu trong bộ ảnh đã chọn. Kiểm tra toàn ảnh tìm thấy nhãn mục tiêu ở 17/23 ảnh. Bốn vùng chồng lấn tìm thấy ở 21/23 ảnh. Riêng gạo tăng từ 2/5 lên 3/5. Trung vị thời gian lần lượt là 439 ms và 1.547 ms. Đây là số ảnh có nhãn mục tiêu, chưa phải độ chính xác của hộp hoặc độ phủ trên dữ liệu độc lập. Chưa áp dụng cách chạy bốn vùng vào sản phẩm.

Một thử nghiệm khác tạo đặc trưng ảnh song song. Cả 24 ảnh giữ nguyên cấu trúc và đặc trưng, không có khác biệt trong 720 quyết định được so với bộ tham chiếu giả lập. Với đề xuất giả lập 2 giây, trung vị thời gian toàn lượt không giảm ở ba ảnh gà, gạo và chanh. Vì vậy bản thử không được đưa vào nhánh sản phẩm. Xem [số liệu vùng ảnh](tiled-yolo-exploratory-20261226.json), [số liệu xử lý song song](parallel-production-verification-20261226.json) và [bản thử](parallel-views-experiment.patch).

Các thử nghiệm chạy với checkpoint đã ghi trong JSON, trong container cô lập mạng. [Script chạy](run-tiled-yolo-diagnostic.py) nhận đường dẫn các bộ ảnh đã có và image Docker cục bộ được ghim theo mã. Chế độ `production` cần bản sao dùng riêng của nhánh AI, có áp dụng bản thử và bài kiểm tra đi kèm. Không dùng bản thử trong môi trường đang phục vụ.

## Kiểm tra bản sửa giao diện cục bộ

Ảnh production FE dựng từ commit 0a4fd171 đã chạy trong mạng Docker cô lập với AI, backend và MongoDB cục bộ. Bốn tình huống đều qua kiểm tra gồm gà, gạo, hồ sơ thử dị ứng đậu nành và sửa tên bơ. Gà và gạo đều có tiêu đề cùng liên kết nguồn trong vùng nhìn mà không cần script cuộn trước khi đo. AI cục bộ tắt bộ kiểm tra thị giác riêng, nên kết quả này không chứng minh độ trễ hay hộp YOLO của web đã triển khai.

[Biên nhận trình duyệt](container-browser-source-layout.json) · [Ảnh gà](source-layout-chicken-1-source.jpg) · [Ảnh gạo](source-layout-rice-1-source.jpg). Ảnh chụp toàn vùng nhìn, khung đỏ đánh dấu liên kết nguồn. Thông báo phụ trong ảnh thuộc môi trường thử cô lập.

## Việc cần làm

- LEAD xem xét [FE #105](https://github.com/Leroy-sketch-png/chefkix-fe/pull/105) để đặt liên kết nguồn gần tiêu đề. Bản sửa đưa liên kết lên trước phần mô tả, đồng thời sửa phép đo liên kết xuống dòng. Đã qua 23 kiểm thử giao diện, 3 kiểm thử công cụ đo và kiểm tra TypeScript. Đã kiểm tra bố cục trong trình duyệt cục bộ. Chưa xác minh trên web đã triển khai.
- LEAD đối chiếu [AI #45](https://github.com/Leroy-sketch-png/chefkix-ai-service/pull/45) và [backend #70](https://github.com/Leroy-sketch-png/chefkix-monolith/pull/70), xác nhận phiên bản thực chạy và điều tra bước đề xuất thị giác. Bản đo cục bộ của #45 dùng đề xuất giả lập.
- Sau triển khai, MEMBER kiểm tra lại hộp YOLO cùng phản hồi, nguồn trong vùng nhìn, dị ứng, bỏ xác nhận và thời gian đến thẻ. Cần giải pháp được kiểm chứng cho ảnh gạo còn thiếu hộp, cùng kết quả trên dữ liệu độc lập.
- Ảnh hiện có phục vụ chẩn đoán. Giao thức ngày 10/12 yêu cầu bộ ảnh mới và người rà soát độc lập. Theo yêu cầu dùng ảnh có sẵn, chưa thực hiện thu thập bằng camera và chưa thể xác nhận đã đạt giao thức đó. LEAD có thể thống nhất lại tiêu chí nghiệm thu nếu dùng bộ ảnh hiện có.

## Chạy lại

Sử dụng script `scripts/m02-live-acceptance.mjs` của FE với `ui-fixtures.json`, đường dẫn tệp kết quả mới và các biến môi trường `M02_LIVE_URL`, `M02_TEST_USER`, `M02_TEST_PASSWORD`. Cài Playwright theo dự án FE. Nếu cần, đặt `M02_BROWSER_EXECUTABLE` trỏ đến Chrome. Script đo giai đoạn dùng `python profile-live-detection-stages.py --output <tệp-mới.json>` với cùng biến môi trường và `live-fixtures.json`. Chỉ dùng tài khoản thử được cấp quyền.
