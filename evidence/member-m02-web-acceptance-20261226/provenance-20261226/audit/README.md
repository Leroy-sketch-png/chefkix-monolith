# Tái hiện kiểm tra local

Hai script ghi lại luồng kiểm tra đã dùng với Docker, Chrome và Playwright. Script tạo mạng và container thử riêng, sau đó dọn các tài nguyên do nó tạo. Chỉ chạy với dữ liệu và thông tin xác thực tổng hợp trong môi trường thử. Sao chép thư mục này sang vị trí tạm trước khi chạy vì kết quả và ảnh được ghi cạnh script.

Chuẩn bị các image FE, AI và backend, JAR backend, ảnh kiểm thử được phép dùng và bộ cấp phiên thử. Thư mục fixture cần có `TestIssuer.java`, `backend-test.env` và `detector-test.env` với khóa thử tương ứng. Không đưa tệp môi trường hoặc khóa thật vào kho mã. FE phải được build với `NEXT_PUBLIC_M02_TIMING_ENABLED=true` và hai cờ đồ thị đã bật.

Đặt các biến môi trường sau cho đường dẫn và image của máy thử

- `M02_FE_IMAGE`, `M02_AI_IMAGE`, `M02_BACKEND_IMAGE` trỏ đến image local.
- `M02_BACKEND_JAR` trỏ đến JAR backend đã build.
- `M02_TEST_FIXTURES` trỏ đến thư mục fixture thử.
- `M02_RUNTIME_CHECK` trỏ đến `scripts/check-m02-runtime.mjs` của hạ tầng.
- `M02_DETECTOR_ENDPOINT` đặt thành `http://ai-service:8000/api/v1/ingredient-detection` trong mạng thử.
- `M02_IMAGES_DIR` trỏ đến thư mục ảnh lịch sử đã được phép sử dụng.
- `M02_PLAYWRIGHT_PACKAGE` trỏ đến `package.json` của thư mục đã cài Playwright và Sharp.
- `M02_CHROME` trỏ đến tệp thực thi Chrome trên máy thử.

Chạy `python run-container-provenance.py`. Phép đo ứng dụng ghi thời gian đến khi tên gợi ý nằm trong vùng nhìn sau khi vẽ. Phép đo trình duyệt ghi thêm chi phí cuộn tự động. Cả hai đều không thay thế nghiệm thu trên web hoặc đánh giá bộ ảnh mới.
