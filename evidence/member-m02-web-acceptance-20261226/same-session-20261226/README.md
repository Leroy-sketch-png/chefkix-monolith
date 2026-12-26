# M-02 · Nghiệm thu cùng phiên trên web 26/12/2026

**M-02 còn mở.** [Biên nhận từng lượt](live-lineage-result-20261226.json) được tạo bằng [bộ kiểm tra FE](https://github.com/Leroy-sketch-png/chefkix-fe/blob/49dc6377/scripts/m02-live-acceptance.mjs) trên trang quét đã triển khai, không mô phỏng phản hồi mạng. Bộ kiểm tra ghép nhãn và hộp YOLO từ phản hồi nhận diện với yêu cầu đồ thị, thẻ và liên kết nguồn của chính phiên đó. Bản dựng đang phục vụ chưa được xác nhận bằng SHA.

| Ảnh lịch sử | Hộp YOLO khớp | Kết quả thẻ | Thời gian xử lý sau khi trừ chờ xác nhận |
| --- | --- | --- | --- |
| Gà | Có | Đậu phụ, có liên kết nguồn trong vùng nhìn | 5.979 ms, gồm 5.663 ms đến nút xác nhận và 316 ms từ xác nhận đến thẻ |
| Gạo | Không | Gạo súp lơ, liên kết được kết xuất nhưng ngoài vùng nhìn lúc kiểm tra | 7.404 ms, gồm 7.011 ms đến nút xác nhận và 392 ms từ xác nhận đến thẻ |
| Chanh | Có | API trả hai đích nhưng không có nguồn riêng đủ điều kiện; không tính là gợi ý đạt | Không ghi thời gian thẻ đạt |
| Bơ | Không có nhãn bơ | Không gửi yêu cầu đồ thị khi chưa xác nhận | Không đo thời gian thẻ |

Ba lượt đã xác nhận đều mất bảng gợi ý sau khi bỏ xác nhận. Thời gian chờ xác nhận là 58 ms với gà và 54 ms với gạo, đã loại khỏi tổng. Cả hai tổng đều vượt 3.000 ms. Đây là một lượt cho mỗi ảnh lịch sử, có chi phí điều khiển trình duyệt. Thời điểm hiển thị được kiểm tra sau một khung hình khi tiêu đề nằm trong vùng nhìn và không bị che. Nguồn được kiểm tra trong thẻ riêng, vị trí của liên kết được ghi riêng. Kết quả không chứng minh độ ổn định hoặc độ an toàn thực phẩm.

[Đối chiếu API bổ sung](allergen-constraints-20261226.json) chạy gà và gạo với ba ràng buộc đậu nành, đậu phộng và sữa. Cả sáu yêu cầu có ràng buộc trả `constraint_evidence_incomplete` và không trả ứng viên. Hai lượt không truyền ràng buộc trả đề xuất. [Bộ kiểm tra](probe-allergen-constraints.py) chỉ đọc, không đổi hồ sơ. Một lượt kiểm tra giao diện với cờ dị ứng của tài khoản thử đã được ghi trong [biên bản trước](../web-session-20261226/README.md). Kết quả xác minh cách hệ thống giữ lại gợi ý trong các ca này, chưa chứng minh an toàn thực phẩm hoặc bao phủ mọi dị ứng.

Đối soát lại hai API đồ thị công khai cho cùng danh sách như lần trước, gồm 229 nguyên liệu, 145 liên kết thay thế gốc, 144 cạnh API và một liên kết tự thay thế. 144 cạnh suy ra khớp API. Các số này thuộc hai API công khai tại thời điểm đọc riêng, không xác nhận phiên bản máy chủ hoặc thay thế số liệu 142 nút, 129 cạnh và 64 đích chưa giải quyết do LEAD báo ở bản triển khai trước. 123 nguyên liệu không có cạnh đi ra đã giải quyết trong phạm vi ảnh chụp API này, không đồng nghĩa 123 lỗi ánh xạ.

LEAD cần xem xét [FE #104](https://github.com/Leroy-sketch-png/chefkix-fe/pull/104), [AI #45](https://github.com/Leroy-sketch-png/chefkix-ai-service/pull/45) và [nguồn bổ sung #70](https://github.com/Leroy-sketch-png/chefkix-monolith/pull/70) theo chuỗi phụ thuộc. Chưa xác minh các bản này đang chạy trên web. Cần đo lại sau triển khai, giải quyết hộp YOLO cho gạo, kiểm tra nguồn và độ trễ, hoàn tất bộ ảnh mới cùng rà soát độc lập theo giao thức 10/12. Không dùng ảnh lịch sử để điền chỉ tiêu ảnh mới.
