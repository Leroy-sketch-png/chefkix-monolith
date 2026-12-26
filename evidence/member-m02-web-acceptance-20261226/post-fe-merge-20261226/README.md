# M-02 · Kiểm tra web sau khi FE #104 được merge

[FE #104](https://github.com/Leroy-sketch-png/chefkix-fe/pull/104) được merge vào `main` tại `1d1c71f4` lúc 07:18 UTC ngày 26/12/2026. [CI trên main](https://github.com/Leroy-sketch-png/chefkix-fe/actions/runs/51914526502) đã hoàn tất cả kiểm tra và xuất ảnh staging. [Biên nhận registry](fe-image-receipt-20261226.json) xác minh tag của commit và digest của image index có bản `linux/amd64`. Việc merge và xuất ảnh không xác nhận máy chủ web đã chạy ảnh đó.

## Kết quả trên web

[Biên nhận cùng phiên](live-lineage-after-104-20261226.json) dùng ba ảnh lịch sử và một ảnh đối chứng bơ. Gà có hộp YOLO khớp và thẻ đậu phụ có nguồn trong vùng nhìn. Tổng thời gian 6.225 ms, đã trừ 58 ms chờ xác nhận. Gạo có thẻ gạo súp lơ nhưng thiếu hộp YOLO khớp. Tổng thời gian 5.977 ms, đã trừ 45 ms chờ xác nhận. Liên kết nguồn của thẻ gạo nằm ngoài vùng nhìn khi kiểm tra. Cả ba lượt xác nhận đều xóa bảng khi bỏ xác nhận. Ảnh bơ không trả nhãn bơ.

[Phép thử giữ lại gợi ý thiếu nguồn](live-withheld-after-104-20261226.json) chưa đạt. Với ảnh chanh, API trả hai đích không có nguồn riêng và giao diện vẫn hiển thị hai thẻ. [Quan sát giao diện và tài nguyên đã tải](fe-release-observation-final-20261226.json) ghi nhận ba lượt đều chưa thấy nhãn hộp YOLO mới. Mỗi lượt đọc 48 tài nguyên JavaScript không lỗi, không tìm thấy các dấu hiệu đã chọn của bản FE mới. Đây là dấu hiệu web chưa phục vụ hành vi của #104 hoặc còn lỗi triển khai/tích hợp. Chưa có xác nhận SHA từ máy chủ để phân biệt nguyên nhân.

[Bộ quan sát](probe-fe-release-104.mjs) chạy với tài khoản thử được phép và manifest ảnh có SHA-256. Không thay đổi hồ sơ. Phép đo đến tiêu đề thẻ gồm chi phí điều khiển trình duyệt, thời gian chờ xác nhận được tách riêng. Mốc dưới 3.000 ms chưa đạt trong hai lượt có thẻ được đo. Các ảnh lịch sử không thay thế bộ ảnh gốc mới theo giao thức 10/12.

## Việc còn thiếu

LEAD cần xác nhận bản ảnh FE đang phục vụ và triển khai bản đã merge khi sẵn sàng. Ảnh có thể tham chiếu bằng `ghcr.io/leroy-sketch-png/chefkix-fe@sha256:37ce7c16c2aef857d8361ee7baee4f11c29d0d7173c574033c05f7d66c042c00`. [Nguồn #70](https://github.com/Leroy-sketch-png/chefkix-monolith/pull/70) và [AI #45](https://github.com/Leroy-sketch-png/chefkix-ai-service/pull/45) vẫn đang chờ tích hợp tại thời điểm kiểm tra. MEMBER sẽ chạy lại trên web sau triển khai. Cần giải quyết hộp YOLO cho gạo, nguồn cho các cặp còn thiếu, độ trễ và bộ ảnh mới có rà soát độc lập. M-02 còn mở.
