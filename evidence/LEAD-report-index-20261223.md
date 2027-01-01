# Bàn giao LEAD — các báo cáo quan trọng

Đọc [trạng thái sau merge 01/01/2027](member-post-merge-sync-20270101/README.md) và [MEMBER backlog hiện hành](../BACKLOG_MEMBER.md) trước. Các báo cáo trong bảng dưới giữ pin, kết quả lịch sử và nguồn gốc bằng chứng của ngày được ghi; không coi chúng là nghiệm thu release sau merge.

| Thứ tự | Báo cáo | Nội dung và cách sử dụng |
| --- | --- | --- |
| 1 | [Khắc phục và kiểm tra lại tích hợp USDA/FooDB](member-usda-foodb-integration-fix-20261223/README.md) | Bản hiện tại. Hai lỗi USDA đã sửa, có nhãn 100 g; kiểm tra mở rộng 424 thực phẩm USDA, 971 nút FooDB và 360 ánh xạ. Có ảnh toàn vùng trình duyệt, biên nhận và CI. |
| 2 | [Nghiệm thu local toàn luồng trước sửa](member-full-local-acceptance-20261223/README.md) | Đường cơ sở, bộ kiểm thử FE/AI/monolith, M-01/M-02/Graph/Cook Now và các lỗi đã phát hiện. Hai ca USDA từng thất bại là lịch sử; xem báo cáo số 1 để biết trạng thái sau sửa. |
| 3 | [Mở rộng ánh xạ FooDB và kiểm tra M-01 local/web](member-foodb-exact-expansion-20261223/m01-runtime-review.md) | Nguồn gốc 335 ánh xạ bổ sung, bằng chứng cùng thẻ, phân biệt model thật với danh sách cố định và kết quả web ở thời điểm kiểm tra. |
| 4 | [Nghiệm thu web và bàn giao ngày 22/12](MEMBER-nghiem-thu-web-va-ban-giao-LEAD-20261222.md) | Luồng ảnh → xác nhận → Graph, thêm/xóa nguyên liệu, đường sang Cook Now và các cổng cần bằng chứng riêng. Là kết quả của bản triển khai tại thời điểm đó. |

## Mã sửa và bằng chứng cần mở trực tiếp

- [Mã FE đã push — 6fb72ccc](https://github.com/Leroy-sketch-png/chefkix-fe/commit/6fb72ccc77c5eb50b3d44b1c674919ecda4a7c5d).
- [CI của đúng commit FE](https://github.com/Leroy-sketch-png/chefkix-fe/actions/runs/51375186316): hai job kiểm thử/build và tạo/push image staging đều thành công. Đây chưa phải xác nhận phiên bản thực sự đang phục vụ trên web.
- [Tổng hợp kiểm thử và revision](member-usda-foodb-integration-fix-20261223/test-summary.json): 2.102 ca Jest và 5 ca generator đạt, 21 ca Jest bỏ qua. 112 ca liên quan nằm trong tổng Jest, không cộng thêm lần nữa.
- [Kiểm toán nguồn USDA](member-usda-foodb-integration-fix-20261223/usda-source-audit.json), [đối chiếu toàn graph FooDB](member-usda-foodb-integration-fix-20261223/foodb-full-api-audit.json) và [360 ánh xạ tên](member-usda-foodb-integration-fix-20261223/identity-runtime.json).
- [Kiểm tra USDA trên trình duyệt](member-usda-foodb-integration-fix-20261223/usda-browser.json), [M-01](member-usda-foodb-integration-fix-20261223/m01-results.json) và [toàn bộ lượt ảnh M-02](member-usda-foodb-integration-fix-20261223/m02-cohort.json).
- [Ảnh kiểm tra và bản kê tệp](member-usda-foodb-integration-fix-20261223/artifact-manifest.json); ảnh được dẫn ngay trong báo cáo số 1. Không có env, khóa, token, log riêng, trọng số hoặc bảng quan hệ FooDB gốc trong gói bàn giao.

## Những giới hạn phải giữ khi trình bày

USDA hiện là chỉ mục Foundation tĩnh, chọn sáu mã dinh dưỡng; không phải kết nối API FDC trực tuyến hoặc dinh dưỡng đầy đủ cho mọi công thức. Bằng chứng hợp chất FooDB không chứng minh lượng thay thế, phù hợp kỹ thuật nấu hoặc an toàn dị ứng. Lượt model thật và lượt dùng đề xuất cố định được ghi riêng.

M-02 chạy lại 26 ảnh mô tả cũ, có 13 lượt thấy gợi ý, 9 lượt không có ứng viên và 4 lượt sai/ngoài phạm vi; lượt Peanuts từ chối được giữ riêng. Kết quả không đóng đánh giá bộ ảnh mới đủ điều kiện 30 lớp, hiệu chuẩn hoặc demo ngoại tuyến toàn hệ thống.

## LEAD tiếp tục

1. Đối chiếu image và revision thực sự đang phục vụ với commit FE nêu trên, rồi nghiệm thu lại web nếu cần tuyên bố triển khai hoàn tất.
2. Giữ riêng kết quả local, web lịch sử và web sau cập nhật; ghi rõ nguồn phản hồi khi demo M-01 và USDA.
3. Tiếp tục các cổng còn mở theo [backlog MEMBER](../BACKLOG_MEMBER.md) và [backlog LEAD](../BACKLOG_LEAD.md), không đóng chúng chỉ từ số kiểm thử đã đạt.
