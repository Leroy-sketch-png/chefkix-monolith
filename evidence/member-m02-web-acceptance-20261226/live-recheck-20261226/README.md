# M-02 — nghiệm thu lại trên web ngày 26/12/2026

## Đo trực tiếp đến nguồn hiển thị

Lượt chạy bổ sung dùng cùng bảy ảnh và kiểm tra tiêu đề cùng liên kết nguồn trong vùng nhìn ở cùng khung hình. [Kết quả từng lượt](browser-live-source-timing.json) và [bảng tổng hợp](source-timing-summary.json) lưu thời gian chờ xác nhận riêng.

Gạo, tỏi và khoai tây có nguồn hiển thị sau lần lượt 6.430, 9.788 và 8.125 ms thời gian máy. Gạo thiếu hộp YOLO khớp. Hai lượt tỏi và khoai tây có hộp, nguồn và xóa kết quả khi bỏ xác nhận. Cả 2/2 đều vượt 3.000 ms. Các số này thuộc lượt chạy bổ sung, có thể khác lượt trước do thời gian xử lý thay đổi.

`live-acceptance-visible-source.mjs` ghi thời điểm đầu tiên tiêu đề và liên kết cùng xuất hiện, kiểm tra liên kết khớp nguồn trong phản hồi. `summarize-source-timing.py` tính bảng tổng hợp.

**M-02 còn mở.** Lượt trình duyệt có đăng nhập dùng bảy ảnh lưu trữ. Thời gian đo đến lúc tiêu đề thẻ hiện trong vùng nhìn, tách thời gian chờ bấm xác nhận. Nguồn tương ứng được kiểm tra riêng trong vùng nhìn sau khi thẻ hiện. Chưa đo chính xác thời điểm nguồn bắt đầu hiển thị. Không xác minh được SHA đang phục vụ trên web.

| Ảnh | Hộp YOLO khớp | Nguồn hiện trong vùng nhìn | Bỏ xác nhận xóa kết quả | Thời gian máy |
|---|---|---|---|---:|
| Gà | Không có nhãn đích trong lượt này | Chưa đo | Chưa đo | Chưa đo |
| Gạo | Không | Có | Có | 6.485 ms |
| Chanh | Có | Không xác nhận được nguồn phù hợp trong phản hồi | Có | Chưa đo |
| Ớt chuông | Có | Không xác nhận được nguồn phù hợp trong phản hồi | Có | Chưa đo |
| Trứng | Có | Không xác nhận được nguồn phù hợp trong phản hồi | Có | Chưa đo |
| Tỏi | Có | Có | Có | 8.075 ms |
| Khoai tây | Có | Có | Có | 7.895 ms |

Không có yêu cầu đồ thị lúc nhận diện ở cả 7 lượt. Cả 6 lượt có nút xác nhận cũng chưa gửi yêu cầu ngay trước khi bấm. Có 6/6 lượt đã xác nhận xóa bảng khi bỏ chọn. Ba lượt có thẻ và nguồn trong vùng nhìn có trung vị 7.895 ms, sau khi trừ thời gian chờ xác nhận. Trong ba lượt đó, gạo thiếu hộp YOLO khớp. Hai lượt đáp ứng cả hộp và nguồn có trung vị 7.985 ms. Không lượt nào đáp ứng mốc 3.000 ms. Thời gian chờ xác nhận lần lượt là 54, 43 và 49 ms cho gạo, tỏi và khoai tây.

Một lượt thử ban đầu bị ảnh hưởng bởi hộp thoại âm thanh trong trình duyệt nên không dùng để kết luận về luồng. Lượt trong bảng đã đặt lựa chọn âm thanh trong phiên trình duyệt thử để hộp thoại không che thao tác. Không thay đổi hồ sơ tài khoản trên máy chủ.

## Kiểm tra ràng buộc

API đồ thị có đăng nhập trả đúng 4/4 tình huống thử. Gà và gạo với ràng buộc đậu nành đều không trả ứng viên khi bằng chứng chưa đủ. Tên không có trong đồ thị và tên không thuộc danh sách nguyên liệu đều bị từ chối. Đây là kiểm tra ràng buộc gửi trực tiếp, chưa thay thế kiểm thử hồ sơ dị ứng đã lưu hoặc đánh giá an toàn lâm sàng.

## Bằng chứng và tái chạy

- `browser-live-with-preset.json` lưu phản hồi và kết quả theo từng ảnh. `summary.json` được tính bằng `summarize-live.py`.
- `live-graph-controls.json` lưu bốn phép thử API chỉ đọc. `live-graph-controls.py` lấy thông tin đăng nhập từ biến môi trường.
- `live-acceptance-with-audio-preset.mjs` và `lib/m02-live-evidence.mjs` dùng phép đo của bộ kiểm thử FE #105, với lựa chọn âm thanh chỉ trong trình duyệt thử. Cần Playwright, Chrome, manifest ảnh được phép sử dụng và các biến `M02_LIVE_URL`, `M02_TEST_USER`, `M02_TEST_PASSWORD`. Không lưu khóa, JWT hoặc đường dẫn ảnh riêng trong kho.
- [Bản dựng ứng viên và kết quả chạy cục bộ](../candidate-integration-20261226/README.md) là phép thử riêng. LEAD cần tích hợp, xác minh phiên bản và dịch vụ thị giác trên web trước khi MEMBER nghiệm thu lại. Bộ ảnh mới và rà soát độc lập theo giao thức 10/12 vẫn còn thiếu.
