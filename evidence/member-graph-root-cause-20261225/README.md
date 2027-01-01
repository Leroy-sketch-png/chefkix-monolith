# Bàn giao LEAD — khắc phục ánh xạ ảnh nguyên liệu

### Đính chính sau rà soát PR #65

Giữ nguyên `reproducible-api-audit.json` để lưu kết quả trước sửa; không dùng hàng
`canned tomato → tomato` hoặc kết quả tự thay thế làm tiêu chí nghiệm thu.
Cả `canned tomato` và `canned tomatoes` phải về nút `canned tomatoes`, không có
gợi ý thay chính nó. Nút `tomato` vẫn có cạnh tới `Canned tomatoes`. Khi khởi
động, chỉ gỡ hai bí danh đóng hộp khỏi nút `tomato` duy nhất nếu có; không
chuyển bí danh từ chủ khác. Không ghi đè cạnh đã biên soạn. Chặn cạnh trỏ về
cùng định danh khi đọc, kể cả bí danh cũ `lamb` trên `goat meat`; việc này
không xác nhận hai loại thịt là tương đương.

Kiểm thử cục bộ trên bản phục hồi riêng của 92 nút: 142 nút sau đối soát,
17 nút cũ chỉ thêm bí danh, lần chạy thứ hai không đổi. Đã kiểm tra 435 cách
viết (336 khóa chuẩn hóa) qua dịch vụ Java. Đây không phải lượt nghiệm thu
web hay kết quả mới của detector. Công cụ kiểm tra API hiện yêu cầu đúng
chủ của cả hai tên đóng hộp và báo lỗi nếu gợi ý trùng nguồn.

Ngày 25/12/2026. Bản sửa nằm trong nhánh này và đã được kiểm tra local. **Web chưa cập nhật bản sửa.** Chưa xác minh revision đang phục vụ trên web và chưa thay đổi cơ sở dữ liệu web. LEAD cần duyệt, triển khai và nghiệm thu lại.

## Tài liệu

- [Báo cáo khắc phục gà/gạo và bằng chứng local, web](../../output/pdf/ChefKix_KhacPhucAnhXa_GaGao_Local_Web.pdf)
- [Khóa luận Word](../../output/PhanPhuTho_VoTrungTin_KLTN_ChefKix_CapNhatGVHD.docx) và [PDF A4](../../output/pdf/PhanPhuTho_VoTrungTin_KLTN_ChefKix_CapNhatGVHD.pdf)
- [Báo cáo nghiệm thu web đợt trước](../../output/pdf/ChefKix_NghiemThuWeb_TheoGopYGVHD_AnhWeb.pdf), dùng làm bối cảnh lịch sử.
- [Nghiệm thu local toàn luồng trước sửa](../member-full-local-acceptance-20261223/README.md) và [kiểm tra tích hợp USDA/FooDB](../member-usda-foodb-integration-fix-20261223/README.md).

## Thay đổi và kết quả local

Seeder cũ bỏ toàn bộ phần bổ sung khi cơ sở dữ liệu đã có nút. Bản sửa đối soát từng nút và bí danh còn thiếu, giữ dữ liệu đã biên soạn, bỏ qua xung đột. Tra cứu dùng chung chuẩn hóa Unicode và khoảng trắng, giữ riêng các dạng nguyên liệu và từ chối định danh đa nghĩa. Bổ sung nút tham chiếu không tự tạo quan hệ, tỷ lệ hoặc kết luận dị ứng.

Trên bản sao dữ liệu local, đồ thị tăng từ 92 lên 142 nút. Có 129 cạnh đã lưu, số đích chưa phân giải giảm từ 80 xuống 64. Số nhãn detector có nguồn trả gợi ý tăng từ 10/30 lên 14/30. Có 336/336 khóa tên và bí danh khớp với định danh đã lưu. Kết quả này chỉ xác nhận tính nhất quán tra cứu, chưa xác nhận tương đương ngữ nghĩa.

Maven đạt 1.053/1.071 ca, 18 ca bỏ qua, không có lỗi hoặc thất bại. Năm nhóm kiểm thử FE liên quan đạt 63/63. Đây là các nhóm FE đã chọn, chưa phải toàn bộ bộ kiểm thử FE trong đợt này. Chứng cứ máy đọc được ở [backend-tests.json](backend-tests.json), [frontend-selected-tests.json](frontend-selected-tests.json), [kiểm tra API](reproducible-api-audit.json) và [các lượt UI](current-ui-results.json).

Trong ba lượt UI cuối, ảnh gà được YOLO nhận đúng rồi xác nhận để hiển thị Tofu/Turkey. Với hai ảnh gạo trên UI, một lượt phải sửa nhãn lemon thành rice, một lượt phải nhập gạo thủ công mới thấy cauliflower rice/quinoa. Nhãn gốc và nguồn hiệu chỉnh được giữ rõ. Đây là bằng chứng luồng sửa hoặc nhập tay, không phải hai lượt YOLO nhận đúng. Xem [ảnh local](images/local-rice-corrected-fixed.jpg) và [ảnh gà local](images/local-chicken-fixed.jpg).

## Các phần chưa đạt

| Hạng mục | Bằng chứng và giới hạn | Việc tiếp theo |
| --- | --- | --- |
| Web | Hai lượt web vẫn thiếu nguồn đồ thị cho gà và gạo sau hiệu chỉnh. [Ảnh gà](images/web-chicken-still-missing.jpg), [ảnh gạo](images/web-rice-still-missing.jpg). | LEAD triển khai, ghi revision thực phục vụ và chạy lại trên web. |
| Nhận diện | Trong 9 ảnh đích gà/gạo/chanh cũ, 5 ảnh có nhãn đích, một ảnh có thêm nhãn mango. Cả 3 ảnh gạo và 1 ảnh gà nhận sai hoặc không có nhãn. Không có bằng chứng xác định nguyên nhân huấn luyện cụ thể. | Đánh giá trên bộ ảnh độc lập theo giao thức đã chốt. Không tính sửa tay hoặc kết quả food-vision riêng thành YOLO đúng. |
| Độ phủ đồ thị | 16/30 nhãn chưa có nguồn trả gợi ý, 64/129 cạnh chưa phân giải đích. Các nhãn thiếu gồm apple, banana, beef, cabbage, carrot, chili, crab, eggplant, jalapeno, kiwi, lettuce, mango, oyster, pea, pork và potato. | Duyệt nguồn và quan hệ theo từng trường hợp. Không tự tạo cạnh để tăng độ phủ. |
| Ngữ nghĩa và an toàn | Một số bí danh cũ như goat meat/lamb, sweet potato/yam, cornstarch/corn flour cần đối chiếu nguồn. Nút tham chiếu chưa có bằng chứng âm tính dị ứng. Tỷ lệ chưa được xác minh theo món. | Rà từng nguồn, dạng chế biến và điều kiện sử dụng. Không suy luận an toàn từ dữ liệu thiếu. |
| FooDB | Bí danh đồ thị không tự kế thừa ID FooDB. Ca nhập gạo và ứng viên cauliflower rice còn có thể không so sánh hợp chất vì thiếu định danh chính xác. | Bổ sung đối chiếu có nguồn cho từng cặp chính xác. |
| Nghiệm thu M-02 | Chưa đo lại thời gian từ gửi ảnh đến khi gợi ý hiển thị trên web. Chưa có đánh giá độc lập đủ 30 lớp hoặc kết quả khảo sát đã xác minh. | Giữ các cổng nghiệm thu mở cho đến khi có bằng chứng tương ứng. |

## Hướng dẫn triển khai và kiểm tra

1. Duyệt diff và chạy CI của nhánh. Bản nền và các phiên bản FE/AI/hạ tầng nằm trong [source-revisions.json](source-revisions.json).
2. Sao lưu DB đồ thị và thử trên bản sao của DB web. Bản sao local có 92 nút trước sửa, chưa biết số nút web. Kiểm tra log xung đột, đích chưa phân giải và dữ liệu đã biên soạn.
3. Triển khai backend đã duyệt, đối chiếu hợp đồng FE/AI và ghi revision thực phục vụ. Không có thay đổi checkpoint hay ngưỡng YOLO trong bản sửa này.
4. Chạy lại ảnh gà, ảnh gạo hiệu chỉnh, ảnh gạo nhập tay. Xác nhận và bỏ xác nhận phải cập nhật thẻ. Kiểm tra cả hồ sơ chưa biết và giới hạn dị ứng, không ghi token vào bằng chứng.
5. Chạy `tools/member_graph_mapping_audit.py` bằng tài khoản thử được phép. Đặt JWT vào biến môi trường `MEMBER_GRAPH_TEST_TOKEN`, không truyền giá trị token vào dòng lệnh hoặc lưu trong báo cáo. Đối chiếu theo dữ liệu thực của DB web, không mặc định 336 khóa.
6. Ghi thời gian gửi ảnh đến khi gợi ý thực sự hiển thị, chụp toàn viewport và ghi mọi ca không có kết quả. Phục hồi trạng thái thử sau nghiệm thu.

## Phạm vi bằng chứng

Hai giai đoạn chẩn đoán dùng lại cùng 14 ảnh và mỗi giai đoạn có 14 lượt YOLO, 4 lượt food-vision. Không tính thành 28 ảnh độc lập. Các lượt food-vision chạy riêng, chưa tích hợp thành fallback cho scanner. [Kết quả YOLO](local-detector-results.json), [kết quả food-vision](local-vision-diagnostic.json), [giao thức](photo-protocol.json) và [nguồn ảnh](source-attribution.csv). Không có khóa API, JWT hoặc file env trong hồ sơ.
