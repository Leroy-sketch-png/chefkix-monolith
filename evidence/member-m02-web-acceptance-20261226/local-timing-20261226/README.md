# Kiểm tra bổ sung M-02 trên Docker local ngày 26/12/2026

## Phạm vi

Chạy bản FE production có bật đo thời gian cùng dịch vụ AI và backend trên mạng Docker tách biệt. Backend dùng MongoDB thử nghiệm và phiên đăng nhập do bộ cấp phiên thử tạo. Ba ảnh gà, gạo và bơ là ảnh lịch sử. Không dùng các ảnh này để tính kết quả bộ ảnh mới. Không triển khai bản này lên web.

## Kết quả

| Trường hợp | Quan sát | Thời gian ứng dụng sau khi trừ thời gian chờ |
| --- | --- | ---: |
| Gà, một nguyên liệu | Có gợi ý đầu tiên và nguồn cho cặp, bỏ xác nhận xóa thẻ. | 2.412 ms |
| Gà, chế độ chuẩn | Có gợi ý đầu tiên và nguồn cho cặp sau khi chọn và mở đồ thị, bỏ xác nhận xóa thẻ. | 985 ms |
| Gạo, một nguyên liệu | Có gợi ý đầu tiên, bỏ xác nhận xóa thẻ. Nhãn gạo dùng bước đối chiếu hạt trong lượt này. | 1.011 ms |
| Dị ứng đậu nành | Backend giữ lại phương án do thiếu bằng chứng phù hợp. | Không tính |
| Sửa nhãn bơ | AI nhận nhầm thành đậu phụ. Sau sửa nhãn, backend trả ba phương án thiếu nguồn cho cặp và FE không hiển thị thẻ. | Không tính |

Mỗi dòng có thời gian chỉ gồm một lượt. Đo từ lúc gửi ảnh đến khi tên thẻ đầu tiên xuất hiện trong vùng nhìn. Phép trừ gồm thời gian chờ xác nhận và chờ mở đồ thị. Các lượt không chứng minh đạt ngưỡng trên web, trên thiết bị thật hoặc trên toàn bộ lớp nguyên liệu. Tên mô hình trả về ở cấp phản hồi không tự chứng minh nguồn của từng nhãn.

Xem [số đo và kết quả từng lượt](container-browser-timing.json), [kiểm tra kết nối](container-runtime-timing-diagnostic.json), [bản dựng FE](container-timing-build-receipt.json), [gà chuẩn](container-timing-chicken-standard-marked.jpg), [gà một nguyên liệu](container-timing-chicken-marked.jpg) và [gạo](container-timing-rice-marked.jpg). M-02 vẫn mở vì chưa xác minh bản sửa trên web và chưa có bộ ảnh mới được rà soát độc lập.
