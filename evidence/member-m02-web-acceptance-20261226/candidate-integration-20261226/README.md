# M-02 — kiểm tra tổ hợp PR ngày 26/12/2026

**M-02 còn mở.** Đây là phép thử trình duyệt cục bộ trên ba bản dựng ứng viên. Bản này chưa chứng minh phiên bản đang phục vụ trên web, độ trễ thực tế của dịch vụ thị giác riêng hoặc yêu cầu bộ ảnh mới được rà soát độc lập.

## Phạm vi và kết quả

Ba bản dựng lấy từ [AI #45](https://github.com/Leroy-sketch-png/chefkix-ai-service/pull/45), [backend #70](https://github.com/Leroy-sketch-png/chefkix-monolith/pull/70) và [FE #105](https://github.com/Leroy-sketch-png/chefkix-fe/pull/105). Xem `build-receipt.json` để đối chiếu commit và mã băm. Backend chạy kiểm thử Maven với MongoDB tạm. Trình duyệt chạy FE production, backend, YOLO và tài khoản thử trên mạng Docker cô lập. Bộ xác minh thị giác riêng được tắt trong luồng trình duyệt vì môi trường không có dịch vụ và bộ tham chiếu riêng.

| Dữ liệu trong MongoDB tạm | Tình huống đạt | Luồng ảnh đạt đầy đủ | Thời gian máy trung vị của luồng ảnh đạt |
|---|---:|---:|---:|
| Dữ liệu khởi tạo | 5/9 | 3/7 | 756 ms |
| Bổ sung 11 bản ghi nguồn đã quan sát | 6/9 | 4/7 | 687 ms |
| Bổ sung 11 nguồn và 19 đích đã quan sát | 7/9 | 5/7 | 704 ms |

Hai tình huống còn lại trong mẫu gồm hồ sơ có ràng buộc đậu nành và tên sửa thiếu bằng chứng. Cả hai đều không hiển thị thẻ không đủ điều kiện. Năm luồng ảnh đạt ở dòng cuối có hộp YOLO khớp, gợi ý có nguồn trong vùng nhìn và xóa kết quả khi bỏ xác nhận. Không có yêu cầu đồ thị trước xác nhận. Cả 5/5 lượt này dưới 3.000 ms, thời gian chờ xác nhận trung vị 44 ms được ghi riêng. Thời gian dừng khi tiêu đề thẻ hiện trong vùng nhìn. Nguồn được kiểm tra riêng, chưa đo thời điểm bắt đầu hiển thị nguồn. Đây là các lượt đạt đã chọn theo điều kiện, không phải tỷ lệ đạt độ trễ trên mọi lượt hay trên web.

Ảnh gạo trả phương pháp kiểm tra hạt nhưng không có hộp YOLO khớp. Ảnh tỏi trả nhiều nhãn YOLO và phép thử không tìm thấy nút xác nhận trực tiếp trong thời hạn. Giao diện có đường nhập thủ công khi nhận diện chưa chắc chắn, nhưng đường đó không được tính là luồng ảnh đạt. Chưa xác định được ngưỡng hoặc mức chênh điểm cụ thể của ảnh tỏi từ biên bản này.

## Đối chiếu dữ liệu và giới hạn

`live-graph-check.json` ghi lượt đọc API công khai của hệ thống. Tại thời điểm đó API trả 229 nút và 145 cạnh. Cả 11 nguồn và 19 đích được chọn đều khớp các trường tên, bí danh, nhóm, đơn vị, cờ dị ứng và danh sách thay thế. Đây là đối chiếu bản ghi đã chọn, không xác nhận toàn bộ đồ thị hoặc commit đang triển khai. Ba phép thử trên chỉ thay đổi MongoDB tạm. Dòng cuối vẫn dùng dữ liệu khởi tạo cho phần đồ thị còn lại.

`missing-vision-references.json` ghi phép thử AI riêng. Với cùng ảnh gà, YOLO thường trả hộp. Khi bật bộ xác minh riêng mà không có bộ tham chiếu, API trả danh sách rỗng. Phép thử xác nhận hành vi giữ lại kết quả khi thiếu tham chiếu, chưa kiểm tra chất lượng hay độ trễ của mô hình thị giác riêng.

Chưa có bộ ảnh gốc mới và nhãn rà soát độc lập theo giao thức 10/12. Ảnh lưu trữ không thay thế bằng chứng này. Kiểm tra ràng buộc đậu nành chỉ chứng minh hành vi của tình huống thử, không bảo đảm an toàn dị ứng tổng quát.

## Tệp và cách kiểm tra

- `browser-results-seed.json`, `browser-results-snapshot.json`, `browser-results-snapshot-targets.json` lưu từng lượt. `summary.json` được tính từ ba tệp này bằng `summarize.py`.
- `snapshot-comparison*.json` ghi các trường khác dữ liệu khởi tạo. `observed-targets-20261226.json` chỉ chứa siêu dữ liệu đồ thị công khai.
- `build-candidates.py`, `run-candidates.py`, `browser-candidates.mjs` và `prepare-cases.py` dựng và chạy tổ hợp. `probe-missing-vision-references.py` chạy phép thử giữ lại kết quả riêng.
- Môi trường tái chạy cần các checkout sạch đúng commit trong `build-receipt.json`, ảnh nền và bộ nhớ đệm Docker đã ghi trong mã, Playwright, Chrome, ảnh lưu trữ được phép dùng và các tệp cấu hình thử cục bộ. Không đưa khóa, JWT, đường dẫn ảnh riêng hoặc dữ liệu tài khoản vào kho.
- Sao chép thư mục công cụ sang thư mục làm việc riêng và đặt `M02_WORKSPACE_ROOT` trỏ tới workspace. Chạy `build-candidates.py`, rồi `run-candidates.py` với lần lượt không tham số, `--observed-snapshot` và `--observed-targets`. Các tệp kết quả đã tồn tại sẽ được bảo vệ khỏi ghi đè. Phép thử trình duyệt trả mã khác 0 khi còn tình huống không đạt.
- Sau khi LEAD tích hợp và xác minh phiên bản triển khai, MEMBER cần chạy lại luồng ảnh, dị ứng, bỏ xác nhận, thiếu nguồn và đo đến thẻ thực sự hiển thị trên web. [Kết quả web trước tích hợp](../full-test-split-20261226/README.md) được lưu riêng.
