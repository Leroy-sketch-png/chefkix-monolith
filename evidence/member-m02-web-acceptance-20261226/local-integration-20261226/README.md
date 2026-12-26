# M-02 — kiểm tra tích hợp Docker cục bộ ngày 26/12/2026

Hai lần chạy riêng của bộ kiểm tra đã hoàn thành bốn tình huống với cùng ảnh lịch sử. Các lượt dùng Chrome, FE production, AI chạy YOLO thật, backend và Mongo trên mạng Docker riêng, cùng bộ cấp danh tính thử. Đây là kiểm tra tích hợp cục bộ. Bộ kiểm tra thị giác riêng tư bị tắt, nên kết quả chưa xác nhận chế độ đang phục vụ trên web.

| Tình huống | Quan sát ở cả hai lượt |
| --- | --- |
| Gà | Có hộp YOLO hợp lệ, xác nhận mới gọi đồ thị, hiện phương án có nguồn riêng và xóa khi bỏ xác nhận. Thời gian ứng dụng sau khi trừ chờ xác nhận là 2.863 và 2.890 ms. |
| Gạo | Dùng bằng chứng hạt khô, không có hộp YOLO khớp trong luồng này. Có thẻ có nguồn riêng và xóa khi bỏ xác nhận. Thời gian tương ứng là 1.203 và 1.133 ms. |
| Hồ sơ thử có đậu nành | Đồ thị trả trạng thái thiếu bằng chứng ràng buộc, giao diện không hiện thẻ thay thế. Đây là một trường hợp kiểm tra, chưa chứng minh an toàn dị ứng trên toàn bộ dữ liệu. |
| Sửa nhãn thành bơ | Không hiển thị thẻ cho các phương án thiếu nguồn riêng. Đây là thao tác sửa tên có chủ đích, không tính là nhận diện đúng ảnh. |

Số đo gồm chi phí điều khiển trình duyệt và thao tác cuộn, dùng hai ảnh lặp lại. Không suy rộng thành kết quả hiệu năng thiết bị thật hoặc kết quả web. [Lượt đầu](container-browser-yolo-integration.json), [lượt chạy lại](replay/container-browser-yolo-integration.json) và [kiểm tra ranh giới xác thực](container-runtime-yolo-integration-diagnostic.json) lưu kết quả chi tiết. Ảnh màn hình toàn cửa sổ có khung đánh dấu nằm cạnh biên bản.

[Biên nhận bản dựng](build-receipt.json) ghi phiên bản FE, AI và backend. Đã đối chiếu 97 tệp nguồn AI trong ảnh Docker với bản Git. Backend được đóng gói từ đúng nhánh, bỏ qua kiểm thử khi đóng gói. CI được kiểm tra riêng và đã thành công cho các PR tại thời điểm trước khi bổ sung biên bản này.

## Giới hạn nghiệm thu

Web chưa được xác minh với các bản sửa đang chờ LEAD tích hợp. Bộ ảnh mới, nhãn rà soát độc lập và bằng chứng YOLO cho gạo vẫn thiếu. Xem [kiểm tra mở rộng trên web](../deployed-recheck-20261226/expanded-audit-20261226.md) để đối chiếu số liệu độ trễ và các trường hợp chưa đạt.

## Chạy lại trong môi trường thử

Đặt `M02_WORKSPACE_ROOT`, `M02_INTEGRATION_OUTPUT_DIR` vào thư mục đầu ra chưa tồn tại, `M02_FE_IMAGE`, `M02_AI_IMAGE`, `M02_BACKEND_JAR`, `M02_RUNTIME_CHECK` và `M02_DETECTOR_ENDPOINT`. Các ảnh, tài khoản thử và bộ cấp danh tính phải thuộc môi trường thử được phép dùng. Có thể đặt `M02_TEST_FIXTURES` và `M02_PLAYWRIGHT_PACKAGE` nếu chúng nằm ngoài đường dẫn mặc định. Chạy `python run-container-yolo-integration.py` từ thư mục này. Chương trình tạo mạng và container có tên riêng, sau đó dọn tài nguyên đã tạo.
