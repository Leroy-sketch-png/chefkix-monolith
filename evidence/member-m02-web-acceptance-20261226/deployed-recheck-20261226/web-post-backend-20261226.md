# M-02 — nghiệm thu web sau khi backend được merge

**Còn mở.** [PR backend #66](https://github.com/Leroy-sketch-png/chefkix-monolith/pull/66) và [AI #43](https://github.com/Leroy-sketch-png/chefkix-ai-service/pull/43) đã merge. [FE #104](https://github.com/Leroy-sketch-png/chefkix-fe/pull/104) và [hạ tầng #12](https://github.com/NotTisn/chefkix-infrastructure/pull/12) còn mở tại thời điểm kiểm tra. Chưa xác minh được SHA hoặc cấu hình máy chủ đang phục vụ.

[Kiểm tra API lúc 03:09 UTC](deployed-source-contract-0309-20261226.json) qua FE trả nguồn riêng cho hai cặp gạo, không trả nguồn cho hai cặp chanh. Hành vi này phù hợp với bản sửa backend đã merge. API không cung cấp bằng chứng phiên bản triển khai.

[Lượt Chrome lúc 03:10 UTC](deployed-post-backend-20261226.json) dùng lại 14 ảnh lịch sử.

| Quan sát | Kết quả |
| --- | --- |
| Thẻ sau xác nhận | 8/9 ảnh mục tiêu hiện thẻ. Một ảnh gà không được đề xuất đúng nhãn. |
| Nguồn | 5/8 thẻ đầu có nguồn đúng cấu trúc, gồm hai lượt gà và ba lượt gạo. Ba lượt chanh vẫn hiện thẻ thiếu nguồn. Ví dụ công thức chưa xác minh món trong ảnh hay tỉ lệ. |
| Xác nhận | Không có yêu cầu đồ thị trước xác nhận trong 14 lượt. Cả 8 lượt hiện thẻ xóa kết quả khi bỏ xác nhận. |
| Độ trễ | 6.695–10.509 ms, trung vị 8.297 ms sau khi trừ chờ xác nhận, có chi phí trình duyệt. 0/8 lượt dưới 3 giây. |
| Nguồn nhãn | Phản hồi không có phương pháp từng nhãn trong các lượt này. Chưa xác nhận hộp YOLO trên web. Bộ chạy không xác nhận 5 ảnh đối chứng. |

Lượt [sửa tên và ràng buộc trước đó](deployed-correction-and-constraints-0304-20261226.json) ghi nhận sửa thành bơ vẫn hiện hai thẻ thiếu nguồn. Yêu cầu API với ràng buộc đậu nành cho gà và gạo không trả phương án. Chưa kiểm chứng an toàn dị ứng trên mọi dữ liệu.

## Việc còn lại

LEAD cần xác minh bản dựng thực chạy và tích hợp FE cùng cấu hình hạ tầng phù hợp. MEMBER cần kiểm tra lại nguồn từng nhãn, thẻ thiếu nguồn, dị ứng, bỏ xác nhận và độ trễ đến thẻ trong vùng nhìn. Chưa có bằng chứng web đạt dưới 3 giây. Bộ ảnh gốc mới và rà soát độc lập theo giao thức 10/12 vẫn thiếu.
