# Kiểm chứng MEMBER trên ứng dụng local

[Biên nhận tổng hợp](summary.json) ghi kết quả hồi quy, luồng trình duyệt, thời gian và phạm vi cây nguồn. Các phép thử chạy trên bản sao nguồn cô lập. Mã trong workspace đã được đối chiếu với bản kiểm thử.

## Kết quả

- M-01 đã kiểm tra giao diện và API FooDB thật với đề xuất AI cố định. Cặp Butter và Coconut oil hiển thị 17 hợp chất được liệt kê. Cặp chưa phân giải không có so sánh.
- M-02 đã chạy 26 ảnh qua YOLO và graph. Có 13 thẻ khớp nhãn và nguồn, 9 ca không có ứng viên, 4 ca sai hoặc ngoài phạm vi. Lượt hồ sơ thử có đậu phộng giữ lại gợi ý. 8/8 ca hỗ trợ được tính riêng.
- Thời gian tới thẻ trên màn hình trong 13 ca khớp có trung vị 1.012 ms, p95 theo thứ hạng gần nhất 1.649 ms. Phép đo có thao tác xác nhận tự động.
- Scan → Cook Now đạt 45/45 kiểm thử chọn lọc với phản hồi cố định.
- T-03/T-09 đạt trong phạm vi local được duyệt. Sáu nhóm phản hồi ổn định. Trong cửa sổ đọc, 60 collection và các khóa Redis không đổi. Đối chứng ghi và xóa được phát hiện.
- T-06/T-07 đạt 88 kiểm thử, bỏ qua 5. T-08 đạt 4/4 ca API tổng hợp và kiểm tra trình duyệt. T-10 đạt 6/6 lượt phát lại trên desktop và iPhone mô phỏng. Sáu video được lưu riêng trong workspace để rà quyền trước khi chia sẻ.
- T-11 đã tái lập gói nguồn local gồm 119 đường dẫn. Kiểm tra không thấy patch nhị phân, đường dẫn máy cá nhân hoặc mẫu bí mật trong bộ quy tắc đã quét.

## Cổng còn mở

M-01 cần lượt gọi nhà cung cấp thật trên revision, môi trường và ngân sách đã được xác nhận. M-02, T-03 và T-09 cần runtime phát hành được phép. T-06/T-07 cần phương pháp và bundle hiệu chuẩn từ LEAD. T-08 cần bản ghi nhóm dị ứng có đối chứng được phép. M-03 cần quyết định quyền và consumer FDC từ HUMAN/LEAD. H4 cần 12 binding hợp lệ và văn bản xác định của cơ sở cho đúng phiên bản. Nghiên cứu giá trị sản phẩm cần quy trình E3/E4 và đồng thuận phù hợp.

Kết quả local chưa xác nhận runtime phát hành, độ phù hợp thay thế hay an toàn dị ứng. Tài liệu FDC chỉ được rà qua nguồn công khai. Bộ ảnh, nguồn dữ liệu và video cần rà quyền riêng trước khi chia sẻ. Chưa triển khai hoặc công bố gói nguồn.
