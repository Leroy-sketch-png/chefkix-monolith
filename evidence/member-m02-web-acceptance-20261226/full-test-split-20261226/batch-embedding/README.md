# Thử nghiệm xử lý các góc nhìn theo lô

Trên cùng 116 ảnh đã lọc, mô hình ONNX thực nhận hai hoặc ba góc nhìn. So sánh cách chạy từng góc với một lần chạy theo lô, xen kẽ thứ tự sau bước làm nóng. Container không có mạng, giới hạn hai CPU. Dùng mã AI tại commit `6208d148f732419b2f6bde0d24bbe1c94b2f5498` và image ghim trong script.

Trung vị thời gian embedding lần lượt là 523,85 ms và 527,71 ms. Trong 460 phép so sánh quyết định, 5 phép thay đổi kết quả. Sai khác tuyệt đối lớn nhất của embedding là 0,0522. Vì không thấy lợi ích thời gian và có thay đổi quyết định, chưa đề xuất đưa cách chạy theo lô vào sản phẩm.

Mô hình embedding là mô hình thật, nhưng bộ tham chiếu dùng để so sánh quyết định là dữ liệu giả lập. Chỉ kiểm tra các nhãn đã chọn trong script. Phép thử không gọi mô hình đề xuất riêng, không đo giao diện và không xác nhận tương đương với bộ tham chiếu riêng khi triển khai. Xem [số liệu](result.json).

Để chạy lại, cung cấp thư mục dữ liệu đã được phép sử dụng, thư mục kết quả `full-test-split-20261226` và bản checkout AI đúng commit. Từ thư mục này, chạy `python run-m02-batch-benchmark.py --reference-run <ket-qua-full-test> --dataset <du-lieu> --ai-repo <checkout-ai> --output <tep-moi>`. Cần Docker và image đã ghim sẵn. `--limit` chỉ dùng chạy thử, không thay thế phép đo đủ 116 ảnh.
