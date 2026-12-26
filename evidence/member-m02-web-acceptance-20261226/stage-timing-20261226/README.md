# M-02 — xác định thời gian theo giai đoạn

**M-02 còn mở.** Sáu lượt trên web dùng lại hai ảnh lịch sử. Đây là số đo trình duyệt, chưa xác nhận commit máy chủ hoặc nguồn của từng nhãn. Không dùng các lượt này làm bộ ảnh mới.

| Giai đoạn | Số lượt | Khoảng | Trung vị |
| --- | ---: | ---: | ---: |
| Yêu cầu nhận diện đến khi tải xong phản hồi | 6 | 5.653–6.517 ms | 6.038,5 ms |
| Yêu cầu đồ thị đến khi tải xong phản hồi | 6 | 220–368 ms | 230 ms |

Thời gian đến tên gợi ý trong vùng nhìn được ghi riêng từng lượt, có tách chờ xác nhận. Xem [sáu lượt](deployed-stage-timing-20261226.json) và [hai lượt đọc thêm thời gian mô hình](deployed-stage-metadata-20261226.json). Trên hai lượt sau, API báo tổng thời gian xử lý 5.216,41 và 5.427,02 ms, trong đó suy luận YOLO báo 340,51 và 359,63 ms. Phần chênh lệch chưa được đo theo từng bước trên máy chủ. Không thể quy toàn bộ phần này cho bộ kiểm tra ảnh.

## Bản sửa đo thời gian

[AI #43](https://github.com/Leroy-sketch-png/chefkix-ai-service/pull/43) bổ sung thời gian đọc bộ tham chiếu, đề xuất tên, đối chiếu bằng chứng và xác nhận bổ sung vào `meta.speed` khi có bước tương ứng. Số đo chỉ là thời lượng theo yêu cầu. Không lưu ảnh, văn bản mô hình hoặc nội dung lỗi. Các ngưỡng, quyết định nhận diện và giới hạn thời gian giữ nguyên.

Đã chạy 69 kiểm thử AI liên quan trong Docker, gồm kiểm tra ghi thời gian khi thành công và lỗi, cùng kiểm tra trường thời gian qua API. Xem [kết quả kiểm thử](vision-timing-tests-20261226.txt). Đây là kiểm thử cục bộ, chưa đo hiệu năng bản sửa trên web.

## Đo thành phần cục bộ

Trên cùng hai ảnh lịch sử, chạy ba lượt mỗi ảnh trong container không có mạng. Hai góc nhìn mỗi lượt mất khoảng 484–541 ms để tạo biểu diễn ảnh sau lượt khởi động đầu tiên. Lượt đầu của gà mất 1.137 ms do bao gồm nạp mô hình. Đây là phép đo riêng của mô hình SigLIP, chưa gồm YOLO, đối chiếu bộ tham chiếu, dịch vụ đề xuất và xác nhận riêng tư, mạng hoặc giao diện. Luồng thực tế có thể dùng thêm góc nhìn thứ ba.

Xem [số đo từng lượt](local-vision-embeddings-20261226.json) và [chương trình đo](profile-local-vision-embeddings.py). Phép đo này không đủ để xác định phần chậm trên web. Cần số đo theo giai đoạn từ bản triển khai có đầy đủ dịch vụ.

LEAD cần triển khai AI cùng FE, backend và hạ tầng liên quan, xác minh phiên bản đang chạy rồi đo lại đến thẻ hiển thị. Dùng các trường thời gian mới để xác định bước cần tối ưu, đồng thời giữ phép kiểm tra nhận diện và an toàn. Mục tiêu dưới 3 giây chưa đạt trong các lượt trên.

Để chạy lại phép đo trình duyệt, cần Playwright, Chrome và tài khoản thử qua biến môi trường như [hướng dẫn](../deployed-recheck-20261226/README.md). Chạy `node deployed-stage-timing.mjs`, hoặc đặt `M02_STAGE_SHORT=1` để chạy một lượt mỗi ảnh. Sao lưu kết quả trước khi chạy vì tên tệp đầu ra cố định.
