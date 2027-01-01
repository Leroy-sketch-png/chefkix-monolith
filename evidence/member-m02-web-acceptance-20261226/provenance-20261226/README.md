# M-02 — kiểm tra nguồn nhận diện và luồng thay thế

Ngày 26/12/2026. **M-02 còn mở.** Bản dựng thử đã qua bốn tình huống trên Docker local. Chưa xác minh được bản vá mới trên web đã triển khai và chưa có bộ ảnh mới được rà soát độc lập.

## Kết quả local

Chạy FE production có bật đo thời gian, AI thật, backend và MongoDB trên mạng Docker tách biệt. Dùng phiên đăng nhập thử và ảnh lịch sử. Đây không phải phép đo trên web triển khai hay bộ đánh giá mới.

| Tình huống | Kết quả quan sát |
| --- | --- |
| Gà | YOLO trả hộp cho nhãn gà. Giao diện hiển thị nguồn nhận diện, chờ xác nhận rồi hiện hai phương án có đích và nguồn. Bỏ xác nhận xóa kết quả. |
| Gạo | Nhãn đến từ bộ kiểm tra hạt khô. Không ghi nhận hộp YOLO cho nhãn này. Sau xác nhận có hai phương án có đích và nguồn. Bỏ xác nhận xóa kết quả. |
| Hồ sơ dị ứng đậu nành | Backend giữ lại phương án vì bằng chứng về ràng buộc chưa đầy đủ. Giao diện không hiện thẻ thay thế. Đây là kiểm tra hành vi phần mềm, chưa xác nhận an toàn y khoa. |
| Sửa nhãn thành bơ | Ảnh ban đầu được nhận thành đậu phụ. Backend trả ba phương án không có nguồn riêng cho cặp. FE hiển thị 0 thẻ. Nhãn người dùng sửa không được tính là kết quả mô hình. |

Mỗi trường hợp chạy một lượt. Xem [biên nhận chi tiết](container-browser-provenance.json), [kiểm tra kết nối](container-runtime-provenance-diagnostic.json) và [phiên bản bản dựng](local-build-receipt.json). Hai ảnh gà và gạo có [nhận diện gà](provenance-chicken-1-detection.jpg), [gợi ý gà](provenance-chicken-1-suggestion.jpg), [nhận diện gạo](provenance-rice-1-detection.jpg) và [gợi ý gạo](provenance-rice-1-suggestion.jpg). Khung đỏ đánh dấu nội dung được kiểm tra. Ảnh có thể chứa thông báo khôi phục phiên nấu ăn thất bại trong môi trường thử. Luồng đó nằm ngoài phạm vi lần kiểm tra này và chưa xác định nguyên nhân.

## Độ trễ đến tên gợi ý trong vùng nhìn

| Ảnh | Gửi ảnh đến hiển thị | Chờ xác nhận | Thời gian ứng dụng sau khi trừ chờ xác nhận | Chờ mở đồ thị | Từ yêu cầu đồ thị đến hiển thị |
| --- | ---: | ---: | ---: | ---: | ---: |
| Gà | 3.052 ms | 402 ms | 2.650 ms | 10 ms | 248 ms |
| Gạo | 1.417 ms | 272 ms | 1.145 ms | 9 ms | 149 ms |

Thời gian ứng dụng sau phép trừ vẫn gồm thời gian chờ mở đồ thị. Phép đo độc lập của trình duyệt lần lượt là 2.725 ms và 1.205 ms sau khi trừ chờ xác nhận. Phép đo này gồm thao tác cuộn tự động. Các số liệu chỉ mô tả hai lượt local, chưa chứng minh đạt ngưỡng trên web hoặc trên toàn bộ lớp.

## Phạm vi bản sửa

AI trả phương pháp cho từng nhãn. FE chỉ ghi nhận YOLO khi phản hồi chỉ rõ nhãn đến từ hộp YOLO. Kết quả kiểm tra hạt và kiểm tra ảnh cục bộ được phân biệt. Khi phản hồi cũ thiếu thông tin, giao diện giữ mô tả chung.

Kiểm thử cục bộ đã qua 20 ca hợp đồng AI và 42 ca FE liên quan. Kiểm tra kiểu, lint và bản dựng production FE đều đạt. Kiểm thử hợp đồng dùng suy luận giả lập, còn bốn tình huống Docker dùng mô hình thật.

Lần dựng thử đầu dùng Dockerfile cũ nên không bật đo thời gian. [Biên nhận lỗi](container-browser-provenance-instrumentation-disabled.json) vẫn được lưu. Sau khi dùng Dockerfile của nhánh FE, bốn tình huống đều đạt. Bộ chạy bổ sung kiểm tra cấu hình bật đo trước khi khởi động.

## Bàn giao LEAD

- [FE #104](https://github.com/Leroy-sketch-png/chefkix-fe/pull/104) và [AI #43](https://github.com/Leroy-sketch-png/chefkix-ai-service/pull/43) cần được tích hợp cùng nhau để giao diện hiển thị nguồn theo từng nhãn.
- [Backend #66](https://github.com/Leroy-sketch-png/chefkix-monolith/pull/66) chứa sửa ánh xạ và kiểm tra nguồn. [Hạ tầng #12](https://github.com/NotTisn/chefkix-infrastructure/pull/12) chứa kiểm tra cấu hình chạy.
- [Trạng thái CI lúc kiểm tra](pr-provenance-status-20261226.json) cho thấy các lượt kiểm tra bắt buộc đã thành công. Bước xuất image staging FE và các bước phát hành AI được bỏ qua trong các lượt PR này. Các PR còn mở tại thời điểm ghi nhận.
- Sau triển khai, đối chiếu phiên bản FE, AI, backend và cấu hình, rồi kiểm tra ảnh gà, gạo, xác nhận, bỏ xác nhận, dị ứng, sửa nhãn và thiếu nguồn trên web. Gạo chỉ được tính là YOLO khi có bằng chứng hộp từ YOLO. Đo đến thẻ thực sự hiển thị và tách thời gian chờ xác nhận.
- [Bộ chạy kiểm tra](audit/README.md) ghi lại điều kiện để tái hiện trong môi trường thử tách biệt.

Web đã từng được kiểm tra trong [biên bản trước](../web-acceptance-20261226/README.md). Lượt thử mới trên một trình duyệt khác đăng nhập được nhưng không mở được bộ chọn tệp. Vì vậy chưa có bằng chứng bản sửa này hoạt động trên web.

## Bộ ảnh mới

Trạm thu thập chưa có ảnh mới, danh mục xuất hoặc biên bản rà soát. Camera Windows vẫn hiện yêu cầu quyền truy cập. Cần ảnh gốc có quyền sử dụng, nhóm chụp độc lập, nhãn được ghi trước khi xem dự đoán và người khác rà soát. Theo giao thức ngày 10/12, mỗi lớp cần tối thiểu 50 dương, 50 âm đã xác minh và 50 dự đoán dương có nhãn, cùng tối thiểu 60 ảnh chỉ ngoài phạm vi. Chưa có kết quả chấm đủ 30 lớp hoặc khảo sát người dùng. Không dùng ảnh lịch sử làm mẫu mới.
