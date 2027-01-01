# Kiểm tra lại ba ảnh trên web ngày 26/12

[Kết quả chi tiết](deployed-focused-recheck-20261226-v2.json) được ghi từ ba ảnh lịch sử qua trình duyệt đã đăng nhập. Từng lượt gửi ảnh, xác nhận nhãn, đợi thẻ trong vùng nhìn rồi bỏ xác nhận. Không có thay đổi hồ sơ người dùng. Chưa xác minh được phiên bản máy chủ tương ứng với commit nào.

| Ảnh | Từ gửi ảnh đến thẻ, đã trừ chờ xác nhận | Hộp YOLO khớp nhãn | Thẻ đầu có nguồn cặp | Thẻ được xóa khi bỏ xác nhận |
| --- | ---: | --- | --- | --- |
| Chanh | 8.348 ms | Có | Không | Có |
| Gà | 6.365 ms | Có | Có | Có |
| Gạo | 6.853 ms | Không | Có | Có |

Cả ba lượt đều vượt mục tiêu 3.000 ms và không gửi yêu cầu đồ thị trước xác nhận. Thời gian chờ xác nhận lần lượt là 2, 1 và 1 ms do kiểm thử tự thao tác. Đây là kết quả với ảnh lịch sử và một lượt mỗi ảnh, chưa đại diện cho phân bố độ trễ hoặc bộ ảnh mới có rà soát độc lập. Thẻ đã hiển thị trên giao diện hiện tại. Bộ lọc nguồn của FE đề xuất và các nguồn bổ sung chưa được xác nhận triển khai.

Để chạy lại, đặt `M02_TEST_USER`, `M02_TEST_PASSWORD`, `M02_PLAYWRIGHT_PACKAGE_JSON` và `M02_AUDIT_CASES=LEMON-01,CHICKEN-01,RICE-01`. Chạy `node deployed-followup-20261226.mjs` với `M02_AUDIT_OUTPUT` trỏ đến một tệp mới. Không đưa thông tin đăng nhập vào báo cáo.

## Đo từng giai đoạn

[Lượt đo tiếp theo](deployed-stage-timing-20261226.json) ghi thời gian từ yêu cầu nhận diện đến khi nhận tiêu đề phản hồi là 7.288 ms với chanh, 6.120 ms với gà và 6.306 ms với gạo. Yêu cầu đồ thị đến tiêu đề phản hồi lần lượt mất 187, 209 và 237 ms. Tổng thời gian đến thẻ sau khi trừ chờ xác nhận lần lượt là 7.764, 6.559 và 6.963 ms.

Đồng hồ được ghi ở trình duyệt nên các khoảng này gồm cả mạng và xử lý phía máy chủ. Kết quả chưa tách được thời gian xử lý bên trong dịch vụ nhận diện. Cần đối chiếu dấu thời gian phía dịch vụ sau triển khai để xác định nguyên nhân cụ thể. Chạy lại bằng `deployed-stage-timing-20261226.mjs` với cùng biến môi trường và đường dẫn đầu ra mới.
