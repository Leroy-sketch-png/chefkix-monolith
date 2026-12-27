# M-02 — kiểm tra tập ảnh lưu trữ và nghiệm thu web mở rộng

## Kết luận

M-02 còn mở. Bản web đã xử lý được một số ảnh có sẵn, nhưng chưa đạt mục tiêu 3 giây và chưa bảo đảm hộp YOLO khớp cho mọi ảnh. Đợt này không thu ảnh mới và không có người rà soát nhãn độc lập. Kết quả dưới đây dùng để chẩn đoán và ưu tiên sửa, chưa thay thế giao thức 10/12.

## Tập ảnh và phép đo cục bộ

Từ 573 tệp trong tập test Roboflow v4, giữ 116 ảnh theo quy tắc cố định. Loại 424 tệp có nhóm tên trùng với train hoặc validation, 30 tệp trùng nhóm hoặc mã băm trong test và 3 tệp có nhãn không hợp lệ. So khớp nhóm tên chỉ là biện pháp sàng lọc bảo thủ, có thể loại cả ảnh không trùng. Chưa xác minh được ảnh có từng xuất hiện trong dữ liệu huấn luyện checkpoint hay không.

Áp dụng bảng ánh xạ hiện có cho 19/30 lớp của checkpoint. Chỉ 14/19 lớp có nhãn dương trong 116 ảnh. Gà, táo, gừng, chanh và đậu phụ không có nhãn dương trong tập đã lọc. Không suy ra độ bao phủ thực tế từ các lớp này. Các nhãn chưa được xác nhận độc lập và nhãn vắng mặt không chứng minh nguyên liệu thực sự vắng mặt.

Ở ngưỡng tin cậy 0,20 và IoU 0,50, tổng trên các lớp có 24 trường hợp đúng, 79 trường hợp dự đoán thêm và 16 trường hợp bỏ sót ở mức ảnh. Ở mức hộp có 38 đúng, 235 dự đoán thêm và 56 bỏ sót. Các số đếm so với nhãn sẵn có, không phải tỷ lệ chính xác trên ảnh thực tế. Với gạo, mức hộp có 2 đúng, 14 dự đoán thêm và 7 bỏ sót trên 4 ảnh có nhãn gạo. Trung vị suy luận thô của 116 ảnh là khoảng 425 ms, chưa bao gồm tải ảnh, xác nhận, đồ thị hoặc hiển thị.

[Số liệu theo lớp](summary.json) và [hộp dự đoán, nhãn và mã băm ảnh](raw.json) cho phép tính lại kết quả. Không có ảnh gốc, đường dẫn máy cá nhân hay thông tin đăng nhập trong gói này. Checkpoint và ảnh phải được cung cấp từ nguồn được phép khi tái chạy.

## Web đã triển khai

Chọn trước ảnh theo mã băm từ các ảnh có một lớp nhãn đã ánh xạ, lấy một ảnh mỗi lớp và toàn bộ ảnh gạo. Không chọn dựa trên dự đoán. Có 16 ảnh thuộc 13 lớp. [Danh sách chọn](web-selection.json), [biên nhận trình duyệt](live-ui-expanded.json) và [tổng hợp](web-summary.json) ghi riêng từng kết quả. Đây là phiên trình duyệt có đăng nhập, dùng ảnh có sẵn và không giả lập API. Chưa xác nhận được mã phiên bản máy chủ đang phục vụ.

- 16/16 phản hồi nhận diện thành công và được báo là nguồn thật. Có 9/16 ảnh có hộp YOLO khớp với nhãn mong đợi trong cùng phản hồi.
- 9/16 lượt có tiêu đề và liên kết nguồn trong vùng nhìn. 7/16 lượt đồng thời có hộp YOLO khớp, nguồn hiển thị và xóa bảng khi bỏ xác nhận. Tổng cộng 11 lượt xóa bảng, gồm 2 lượt không có ứng viên đủ nguồn.
- 5 lượt không trả nhãn mong đợi và hết thời gian chờ nút xác nhận. 2 lượt khác không có ứng viên vừa được phân giải vừa có nguồn sử dụng được. Không tính các lượt này vào trung vị hiển thị.
- Hai lượt thiếu nguồn là ớt chuông và trứng. PR #70 có đề xuất nguồn cho các quan hệ tương ứng theo ngữ cảnh. Cần kiểm tra lại dữ liệu và giao diện sau khi triển khai để xác nhận hiệu quả.
- 9 lượt hiển thị có trung vị thời gian máy 8.561 ms, trung vị chờ xác nhận 47 ms. Cả 9 lượt đều vượt 3.000 ms. Thời gian máy gồm từ thao tác gửi ảnh đến khi sẵn sàng xác nhận và từ xác nhận đến khi tiêu đề gợi ý thực sự xuất hiện trong vùng nhìn. Thời gian chờ xác nhận được ghi riêng. Không có lượt nào đạt toàn bộ tiêu chí.

## Thử nghiệm cắt ảnh

Đã thử toàn ảnh kết hợp bốn vùng cắt chồng lấn trên đúng 116 ảnh, giữ ngưỡng 0,20 và gộp hộp cùng lớp khi IoU lớn hơn 0,50. So với toàn ảnh, số hộp khớp tăng từ 38 lên 43, số hộp dự đoán thêm tăng từ 235 lên 800. Với gạo, hộp khớp tăng từ 2 lên 3, dự đoán thêm tăng từ 14 lên 70. Trung vị suy luận tăng từ 423 ms lên 2.106 ms. Đây là kết quả đối chiếu với nhãn sẵn có, không phải độ chính xác đã xác nhận độc lập.

Chưa áp dụng phương án cắt ảnh vì chi phí và số dự đoán thêm tăng đáng kể. [Kết quả so sánh](tiles-run-01/comparison.json) cùng [toàn ảnh](tiles-run-01/full.json) và [kết hợp vùng cắt](tiles-run-01/combined.json) lưu số liệu để kiểm tra. Chạy `python compare-m02-tiles.py --reference-run . --tiles-run tiles-run-01` để tính lại.

## Thử nghiệm chọn trực tiếp theo điểm YOLO

Để kiểm tra khả năng giảm thời gian bằng cách bỏ bước xác minh thị giác, đã thử chọn lớp có điểm cao nhất với chênh lệch tối thiểu 0,12 so với lớp kế tiếp. Ở ngưỡng 0,55, có 42 ảnh mà lớp chọn nằm trong bảng ánh xạ, 15 ảnh khớp nhãn và 10 ảnh khớp hộp ở IoU 0,50. Ở ngưỡng 0,80, các số tương ứng là 19, 9 và 6. Lớp đứng đầu không có trong bảng ánh xạ được ghi riêng. Kết quả chưa đủ để cho phép bỏ bước xác minh. Nhãn có thể thiếu và chưa được rà soát độc lập. Phép thử chưa so sánh trực tiếp với bộ xác minh hoặc đo thời gian giao diện.

[Số liệu](yolo-fastpath-comparison.json) có thể tính lại bằng `python score-m02-yolo-fastpath.py .`.

[Thử nghiệm embedding theo lô](batch-embedding/README.md) trên 116 ảnh không giảm thời gian trung vị và làm thay đổi 5/460 quyết định với bộ tham chiếu giả lập. Chưa áp dụng vào sản phẩm.

## Cần LEAD phối hợp

Kiểm tra các thay đổi về độ trễ ở [AI #45](https://github.com/Leroy-sketch-png/chefkix-ai-service/pull/45), nguồn theo ngữ cảnh ở [#70](https://github.com/Leroy-sketch-png/chefkix-monolith/pull/70) và bố cục liên kết nguồn ở [FE #105](https://github.com/Leroy-sketch-png/chefkix-fe/pull/105). Sau khi tích hợp và xác nhận phiên bản đang chạy, MEMBER sẽ đo lại luồng trên web. Chưa có bằng chứng các thay đổi này đã được triển khai.

Các commit của #68 và #69 đã nằm trong #70. LEAD nên rà soát PR tổng hợp và cách hợp nhất để tránh áp dụng trùng thay đổi.

Nếu tiếp tục dùng ảnh lưu trữ, LEAD cần xác nhận một giao thức nghiệm thu thay thế với phạm vi lớp, tiêu chí nhãn, cách kiểm tra trùng huấn luyện và người rà soát. Giao thức 10/12 vẫn chưa hoàn tất. Không suy ra an toàn dị ứng tổng quát từ các lượt kiểm tra ứng dụng.

## Tái kiểm tra

Từ thư mục này, chạy `python verify-m02-full-test.py .` để đối chiếu số đếm và `python summarize-m02-web.py --selection web-selection.json --receipt live-ui-expanded.json` để tổng hợp lại web. Để chạy suy luận mới, dùng `run-m02-full-test.py --dataset <thu-muc-du-lieu> --mapping <tep-anh-xa> --output-dir <thu-muc-moi>`. Cần Docker và image đã ghim trong script. Các tệp có tên `private-*` được tạo cục bộ để chạy web và không được đưa lên Git.
