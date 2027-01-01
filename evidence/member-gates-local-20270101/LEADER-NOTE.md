# LEADER — kết quả local và thay đổi T-08

Ngày 01/01/2027. Đọc README.md và SUMMARY.json cùng packet này trước khi cập nhật acceptance matrix.

- T-03: PASS_LOCAL_PRODUCT_EXPLORER. Đủ hash manifest/nodes/edges độc lập → API → UI web thật. API graph nghiên cứu cũng khớp hash; UI nghiên cứu riêng báo lỗi, không coi đã đóng toàn bộ đường nghiên cứu.
- T-06: PASS_CURRENT_IMAGE_ISOLATED_HTTP, 2/2 ca abstain, 0 ứng viên, đúng lý do. Dùng image đang phục vụ, bundle M-A tin cậy chỉ đọc, mạng provider bị tắt; không đổi cấu hình production hoặc tạo quyền ranking. Không đồng nghĩa T-07 đã hiệu chỉnh đạt.
- T-09: PASS_LOCAL_READ_WINDOW. 65 collection không đổi count/content/index; 3 API nghiệp vụ bằng nhau; artifact graph giữ nguyên. Cửa sổ thử và giới hạn được lưu trong SUMMARY.json. Không đo Redis/telemetry.
- T-08: **PRODUCT_POLICY_CHANGED / STRICT_GATE_OPEN**. Người dùng chủ động yêu cầu unknown hiện vàng, giải thích thiếu thành phần và cho phép chọn. Known conflict vẫn chặn, trước lưu có kiểm tra backend. Không gọi thay đổi này là tăng độ phủ đã xác minh hoặc chứng nhận an toàn.
- Đã rà đủ 89 lượt blocked → unknown bằng code container hiện tại và catalog Mongo active. 89/89 vẫn unknown. Bảng từng lượt kèm assessment/source ở allergy/review89.json và CSV.
- Bốn tên mâu thuẫn cần giải quyết danh tính: tofu certified soy-free; cottage cheese labeled dairy-free; vital wheat gluten-free seitan base; Dijon mustard mustard-free brand. Chúng chưa được xử lý dứt điểm trong lượt nghiệm thu này. Không hợp thức hóa chúng chỉ bằng quyết định cho chọn unknown.
- Smoke test web thật: ảnh chuối → YOLO banana 0.78 → mở gợi ý apple; Cook Now bơ → ghee bị chặn Sữa, dầu dừa có lượng/cách dùng từ nguồn và AI bị xám. Không lưu lựa chọn mới. Không tuyên bố đây là 20 ca mới.

Phạm vi triển khai là localhost:3300. Không suy rộng kết quả sang host Tailscale hoặc checkout sạch. Source sản phẩm không đổi trong lượt này. Đây là biên bản bàn giao trong repo, không phải leader đã duyệt hay đã nhận qua một kênh từ xa.
