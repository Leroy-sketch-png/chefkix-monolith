# M-02 — kiểm tra mở rộng trên web ngày 26/12/2026

**M-02 còn mở.** Lượt chạy dùng 14 ảnh lịch sử đã đối chiếu SHA-256, trên Chrome đăng nhập bằng tài khoản thử. Có 9 ảnh mục tiêu và 5 ảnh đối chứng hoặc ngoài phạm vi. Đây chưa phải bộ ảnh mới được rà soát độc lập. Chưa xác minh commit máy chủ đang phục vụ.

| Kết quả trên web | Quan sát |
| --- | --- |
| Hiển thị sau xác nhận | 8/9 ảnh mục tiêu có thẻ trong vùng nhìn. Một ảnh gà không được đề xuất đúng nhãn. |
| Nguồn riêng của cặp | 5/8 thẻ đầu tiên có đích đã phân giải và nguồn đúng cấu trúc. Cả ba lượt gạo hiện thẻ nhưng thiếu nguồn riêng. Nguồn đúng cấu trúc chưa chứng minh phù hợp với từng món. |
| Nguồn nhận diện | Phản hồi web không có phương pháp từng nhãn trong các lượt này. Không tính các thẻ là bằng chứng YOLO. |
| Bỏ xác nhận | 8/8 lượt hiện thẻ đã xóa kết quả khi bỏ xác nhận. Không có yêu cầu đồ thị trước xác nhận trong 14 lượt. |
| Đối chứng | Không xác nhận 5 ảnh đối chứng. Ảnh gà đã nấu vẫn được đề xuất là chicken với điểm 0, nên không tính đây là nhận diện đúng dạng hoặc YOLO. |
| Độ trễ | 8 lượt có thẻ mất 5.937–9.489 ms, trung vị 6.920 ms, đã trừ chờ xác nhận tự động. 0/8 lượt dưới 3.000 ms. Lượt không có thẻ vẫn được giữ trong mẫu số 9 ảnh mục tiêu. |

**Đối chiếu ngữ nghĩa ngày 26/12.** Trong 5/8 thẻ đầu có nguồn đúng cấu trúc, 3 thẻ chanh → chanh xanh trỏ tới công thức chỉ thay nước cốt và vỏ. Nguồn này chưa chứng minh thay thế nguyên quả. Hai thẻ gà có ví dụ sử dụng cặp nguyên liệu trong công thức riêng, chưa xác minh món trong ảnh hoặc tỉ lệ. Ba thẻ gạo chưa có nguồn riêng trên web đã kiểm tra. Bản sửa chờ tích hợp bổ sung nguồn giới hạn cho hai cặp gạo và bỏ nguồn chanh không đủ phạm vi. Xem [đối chiếu phạm vi nguồn](source-scope-review-20261226.md).

Số đo gồm chi phí điều khiển trình duyệt. [Biên nhận đầy đủ](deployed-expanded-audit-20261226.json) và [lượt kiểm tra bộ ghi nguồn](deployed-expanded-provenance-smoke-20261226.json) lưu từng trường hợp. Lượt kiểm tra bộ ghi nguồn dùng ba ảnh lịch sử và vẫn chưa thấy hộp YOLO được cung cấp trên web.

## Đối chiếu YOLO cục bộ

Chạy checkpoint đã ghim trong container không có mạng, dùng tên nhãn tham chiếu làm giả thuyết cho bộ lấy hộp. Trong 9 ảnh mục tiêu lịch sử, 5 ảnh có hộp YOLO khớp, gồm 3 ảnh chanh và 2 ảnh gà. Cả 3 ảnh gạo không có hộp khớp. Một ảnh gà có hộp local nhưng web không đề xuất đúng nhãn. Hai môi trường chưa được xác minh cùng bản dựng. Phép đo không chạy bộ kiểm tra ảnh riêng tư và không chứng minh luồng web. Xem [số liệu](local-yolo-box-evidence-20261226.json) và [chương trình](audit-yolo-box-evidence.py).

## Bản sửa chờ tích hợp

[AI #43](https://github.com/Leroy-sketch-png/chefkix-ai-service/pull/43) trả thêm hộp YOLO thực khi khớp nhãn gợi ý, giữ riêng phương pháp kiểm tra ảnh. Không tạo hộp cho nhãn không khớp hoặc hộp rỗng. [FE #104](https://github.com/Leroy-sketch-png/chefkix-fe/pull/104) hiển thị bằng chứng hộp, cảnh báo khi không có, không gán nguồn YOLO cho tên người dùng sửa, và chuyển tiếp thời gian từng bước đã kiểm tra. Thay đổi không huấn luyện lại hoặc điều chỉnh ngưỡng YOLO.

Kiểm thử AI cục bộ đạt 73 ca. FE đạt 45 ca liên quan, kiểm tra kiểu và lint đạt. Các ca hợp đồng dùng dữ liệu mô phỏng. Chưa nghiệm thu bản sửa trên web. [Backend #66](https://github.com/Leroy-sketch-png/chefkix-monolith/pull/66) và [hạ tầng #12](https://github.com/NotTisn/chefkix-infrastructure/pull/12) vẫn cần được LEAD đối chiếu khi tích hợp.

Sau triển khai cần xác minh bản dựng, chạy lại luồng thật, thử ràng buộc dị ứng và thiếu nguồn, kiểm tra hộp YOLO từng nhãn, đo đến thẻ trong vùng nhìn và lưu cả lượt không đạt. Mục tiêu dưới 3 giây chưa đạt. Bộ ảnh mới theo giao thức 10/12 vẫn thiếu.

## Chạy lại

Đặt `M02_TEST_USER`, `M02_TEST_PASSWORD`, `M02_PLAYWRIGHT_PACKAGE_JSON` và tùy chọn `M02_CHROME_PATH`. Chạy `node deployed-expanded-audit-20261226.mjs`. Chọn đường dẫn đầu ra mới qua `M02_AUDIT_OUTPUT` để tránh ghi đè. Có thể chọn một số ID qua `M02_AUDIT_CASES`. Bộ chạy không sửa hồ sơ tài khoản. Bộ đo YOLO cục bộ cần `--ai-router`, `--image` và `--output` mới như hướng dẫn trong chương trình Python.
