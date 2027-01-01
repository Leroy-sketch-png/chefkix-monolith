# M-02 — nghiệm thu web và đối chiếu YOLO ngày 26/12/2026

Xem [lượt kiểm tra mở rộng 14 ảnh và bằng chứng hộp YOLO](expanded-audit-20261226.md) để đối chiếu kết quả mới hơn.

**M-02 còn mở.** Đã chạy giao diện đã đăng nhập trên web GPD bằng ảnh lịch sử. Giao diện có thể hiện gợi ý sau xác nhận, nhưng chưa chứng minh đầy đủ nguồn nhận diện YOLO hoặc nguồn riêng của từng cặp thay thế. Chưa xác nhận phiên bản đang chạy trùng các PR mới.

## Kết quả trên web

Mỗi ảnh chạy một lượt trên Chrome. Thời gian dưới đây tính từ lúc gửi ảnh đến tên gợi ý nằm trong vùng nhìn, trừ khoảng chờ thao tác xác nhận của bộ kiểm thử. Số đo gồm chi phí điều khiển trình duyệt. Những lượt không hiện gợi ý không có độ trễ hợp lệ.

| Ảnh lịch sử | Kết quả giao diện | Thời gian sau khi trừ chờ xác nhận | Nguồn riêng trong phản hồi |
| --- | --- | ---: | --- |
| Gà 1 | Hiện gợi ý đậu phụ và gà tây, bỏ xác nhận xóa kết quả | 2.252 ms | Có một nguồn cho mỗi cặp |
| Gà 2 | Hiện gợi ý đậu phụ và gà tây, bỏ xác nhận xóa kết quả | 5.487 ms | Có một nguồn cho mỗi cặp |
| Gà 3 | Không đề xuất đúng nhãn, chưa tới bước xác nhận | — | — |
| Gạo 1 | Hiện gợi ý, bỏ xác nhận xóa kết quả | 6.587 ms | Không có cho cả hai cặp |
| Gạo 2 | Hiện gợi ý, bỏ xác nhận xóa kết quả | 7.322 ms | Không có cho cả hai cặp |
| Gạo 3 | Hiện gợi ý, bỏ xác nhận xóa kết quả | 7.066 ms | Không có cho cả hai cặp |

Trong năm lượt hiện gợi ý, một lượt dưới 3 giây. Đây là năm lượt trên ảnh lịch sử, chưa phải kết quả cho toàn bộ 30 lớp. Hai nguồn của gà là liên kết ví dụ công thức trong phản hồi, chưa xác minh độc lập mức phù hợp của từng cặp với mọi món. Một lượt ảnh chanh cũng hiện gợi ý sau 7.908 ms và bỏ xác nhận xóa kết quả.

Xem [biên nhận từng ảnh](deployed-final-audit-20261226.json), [màn hình xác nhận gà](final-web-CHICKEN-01-confirm-marked.jpg), [màn hình gợi ý gà](final-web-CHICKEN-01-suggestion-marked.jpg), [màn hình xác nhận gạo](final-web-RICE-01-confirm-marked.jpg) và [màn hình gợi ý gạo](final-web-RICE-01-suggestion-marked.jpg). Ảnh chụp giữ toàn màn hình, khung đỏ đánh dấu phần kiểm tra.

### Lặp lại hai ảnh để kiểm tra độ trễ

Ba lượt trên cùng ảnh gà 1 lần lượt đạt 2.037, 7.279 và 6.569 ms. Ba lượt trên cùng ảnh gạo 1 đạt 6.338, 6.895 và 7.021 ms. Trung vị tương ứng là 6.569 và 6.895 ms. Cả sáu lượt đều không gửi yêu cầu đồ thị trước xác nhận và xóa kết quả khi bỏ xác nhận. Một trong sáu lượt dưới 3 giây. Các số đo vẫn gồm chi phí điều khiển trình duyệt và chỉ áp dụng cho hai ảnh này. Xem [biên nhận lặp](deployed-repeat-audit-20261226.json).

## Nguồn nhãn và kiểm tra thiếu bằng chứng

- API web trả tên mô hình tổng hợp nhưng không trả phương pháp riêng cho từng nhãn trong các lượt này. Nhãn gà 2 và các nhãn gạo có điểm 0. Không thể tính chúng là bằng chứng hộp YOLO trên web.
- Chạy riêng mô hình YOLO local trên 14 ảnh đã đóng băng, ngưỡng 0,20, cho thấy gà 1 và gà 3 có hộp gà. Gà 2 có hộp thịt bò và tỏi. Cả ba ảnh gạo không có hộp gạo. Đây là chẩn đoán mô hình local trước bước kiểm tra ảnh, chưa chứng minh mô hình hoặc cấu hình trên web giống local. Xem [hộp và mã kiểm tra ảnh](historical-raw-yolo-20261226.json).
- Ảnh bơ không trả nhãn trên web. Nhập bơ thủ công hiện hai thẻ không có nguồn riêng. Ở phép thử giao diện có chủ đích, dùng ảnh gà rồi sửa tên thành bơ, web cũng hiện hai thẻ thiếu nguồn riêng. Phép thử sau chỉ kiểm tra hành vi khi sửa tên, không đo khả năng nhận diện bơ. Xem [nhập thủ công](deployed-constraints-audit-20261226.json), [sửa tên](deployed-synthetic-correction-20261226.json) và [ảnh sau sửa tên](final-web-synthetic-correction.jpg).
- Gửi ràng buộc đậu nành tới API với gà và gạo đều nhận trạng thái thiếu bằng chứng ràng buộc và không có phương án. Lượt này không đổi hồ sơ dị ứng trên tài khoản, nên chưa chứng minh toàn bộ luồng đồng bộ hồ sơ qua giao diện. Không dùng kết quả này làm xác nhận an toàn thực phẩm.
- [Kiểm tra đồ thị](public-graph-check-20261226.json) xác nhận API tìm kiếm và truy vấn gốc gà, gạo trả thành công. Đây là kiểm tra truy vấn nhỏ, chưa phải kiểm kê toàn bộ đồ thị.

### Đối chiếu hợp đồng đang phục vụ

[Kiểm tra API](deployed-contract-audit-20261226.json) cho thấy trường `method` thực sự vắng mặt ở cả hai nhãn đã kiểm tra. Trường `contextSources` có mặt trong phản hồi đồ thị, có một nguồn cho mỗi cặp của gà và danh sách rỗng cho mỗi cặp của gạo.

[Bản ghi công khai](public-identities-20261226.json) cho thấy tên, nhóm, đơn vị và nội dung cạnh gạo khớp các điều kiện đối chiếu tĩnh trong bản vá. Mã tại commit triển khai được LEAD thông báo trước đó chưa có nhánh xử lý nguồn gạo. Kết quả phù hợp với khả năng bản vá chưa được triển khai. Chưa có thông tin phiên bản đang chạy để khẳng định commit hay nguyên nhân duy nhất.

[Đối chiếu bốn tài liệu](source-verification-20261226.md) ghi rõ phạm vi sử dụng của từng nguồn, không xác nhận tỉ lệ hay độ phù hợp với mọi món.

## Bản triển khai và việc cần làm

Kiểm tra [dấu hiệu bản dựng](public-deployment-markers-20261226.json) trên các tài nguyên JavaScript công khai chưa tìm thấy dấu hiệu đo thời gian và nguồn từng nhãn của bản FE đề xuất. Việc này không xác định chính xác commit đang chạy và không bao phủ mọi phần tải động.

1. LEAD tích hợp [FE #104](https://github.com/Leroy-sketch-png/chefkix-fe/pull/104), [AI #43](https://github.com/Leroy-sketch-png/chefkix-ai-service/pull/43), [backend #66](https://github.com/Leroy-sketch-png/chefkix-monolith/pull/66) và [hạ tầng #12](https://github.com/NotTisn/chefkix-infrastructure/pull/12). Đối chiếu commit và cấu hình thực chạy trước khi nghiệm thu lại.
2. MEMBER chạy lại trên web sau triển khai. Xác minh nguồn từng nhãn, hiển thị có nguồn riêng, bỏ xác nhận, sửa tên, hồ sơ dị ứng và trạng thái thiếu bằng chứng. Đo tới thẻ thực sự hiển thị và lưu cả lượt không đạt.
3. Chưa có ảnh mới và rà soát độc lập theo giao thức 10/12. Cần ảnh có quyền sử dụng, nhãn ghi trước khi xem dự đoán, người rà soát độc lập và đủ số mẫu cho từng lớp. Không dùng ảnh lịch sử làm dữ liệu mới. Xem [điều kiện và số lượng mẫu](../../member-m02-cohort-feasibility-20261212.md).

## Tái hiện

Các tệp chạy trong thư mục này dùng tài khoản thử do người vận hành cấp qua biến môi trường `M02_TEST_USER` và `M02_TEST_PASSWORD`. Không lưu thông tin đăng nhập trong biên bản. Bộ chạy trình duyệt cần Node, Playwright, Sharp và Chrome. Có thể đặt `M02_PLAYWRIGHT_PACKAGE_JSON` thành đường dẫn tuyệt đối tới package.json của thư mục đã cài các thư viện, và `M02_CHROME_PATH` thành đường dẫn Chrome. Ảnh lấy từ [bộ lịch sử](../../m02-baseline-20261214/README.md) và được đối chiếu mã kiểm tra với [danh mục](historical-cases.json).

Chạy `node deployed-final-audit.mjs` để kiểm tra ảnh, `node deployed-repeat-audit.mjs` để lặp hai ảnh, hoặc `node deployed-constraints-audit.mjs --synthetic-correction` để kiểm tra thao tác sửa tên có chủ đích. Bỏ tùy chọn cuối để kiểm tra ảnh bơ và luồng nhập thủ công khi không có nhãn. Các lệnh ghi đè biên nhận cùng tên trong thư mục chạy, vì vậy hãy sao lưu biên nhận cũ trước khi chạy lại. Bộ chẩn đoán YOLO chạy trong Docker tách mạng với tệp CSV và thư mục ảnh đặt tại các đường dẫn trong script. Xem [biên bản local](../provenance-20261226/README.md) về bản dựng mô hình.
