# M-02 · Nghiệm thu bổ sung bằng ảnh có sẵn

Ngày 26/12/2026. **M-02 còn mở.** Các lượt dưới đây chạy trên web đã xác thực, không giả lập API và không thay đổi hồ sơ. Người dùng yêu cầu dùng ảnh có sẵn và không dùng camera. Ảnh là bản thu nhỏ 1.280 px từ Wikimedia, có thông tin giấy phép và tác giả trong [danh mục nguồn](existing-photo-provenance-20261226.json). Không sao chép ảnh vào kho này.

## Luồng thực tế

[Biên nhận từng ảnh](live-existing-photos-20261226.json) ghi mã băm, kết quả nhận diện, phản hồi đồ thị, nguồn hiển thị và thời gian. Mỗi ảnh được kiểm tra mã băm trước khi gửi. Các nhãn đích lấy từ danh mục ảnh, chưa được người rà soát độc lập xác nhận.

| Quan sát | Kết quả |
| --- | --- |
| Ảnh và nhãn đích được trả về | 16/16 ảnh, thuộc 6 nhóm nguyên liệu |
| Có hộp YOLO khớp cùng phản hồi | 13/16. Thiếu hộp khớp ở tomato-02, banana-02 và banana-03 |
| Yêu cầu đồ thị trước xác nhận | 0/16 |
| Thẻ đầu có nguồn riêng và liên kết được hiển thị trong DOM | 16/16 |
| Tiêu đề và liên kết nguồn cùng nằm trong vùng nhìn | 9/16. Với 7 lượt còn lại, không ghi nhận được cả hai cùng hiện trong vùng nhìn |
| Bỏ xác nhận làm ẩn bảng | 16/16 |

Thời gian từ gửi ảnh đến tiêu đề thẻ, sau khi trừ thời gian chờ xác nhận, có trung vị 6.579 ms trên 16 lượt, khoảng 4.875–15.666 ms. Không lượt nào dưới 3.000 ms. Với 9 lượt có cả tiêu đề và nguồn trong vùng nhìn, trung vị là 6.245 ms. Phép đo dùng sự kiện trình duyệt, có chi phí điều khiển tự động và không bao gồm thời gian người dùng chờ trước khi xác nhận. Đây chưa phải phép đo thiết bị người dùng thực.

[Lượt lặp gà, gạo, chanh và đối chứng bơ](post-image-result-20261226.json) ghi ba lượt mỗi ảnh mục tiêu. Gà có hộp và nguồn trong vùng nhìn ở 3/3 lượt, trung vị 6.193 ms. Gạo có thẻ nhưng 0/3 lượt có hộp YOLO khớp, liên kết nguồn cũng nằm ngoài vùng nhìn khi đo. Chanh được giữ lại khi không có nguồn riêng, xem [biên nhận](live-withheld-after-image-20261226.json).

## Dị ứng và giới hạn bằng chứng

[Đối soát chỉ đọc](live-allergen-boundaries-20261226.json) gửi 32 yêu cầu cho 8 nguyên liệu, gồm 24 lượt có ràng buộc đậu nành, lạc hoặc sữa. Cả 24 lượt đều trả danh sách ứng viên rỗng do thiếu bằng chứng đầy đủ. Kết quả này kiểm tra hành vi giữ lại gợi ý, chưa chứng nhận an toàn dị ứng cho món ăn.

Nguồn công thức chỉ cho biết ví dụ thay thế trong phạm vi nguồn. Nguồn không xác nhận tỉ lệ của đồ thị hay sự phù hợp với món trong ảnh. [PR #70](https://github.com/Leroy-sketch-png/chefkix-monolith/pull/70) bổ sung kiểm tra dạng nguyên liệu để nguồn về nước chanh không được dùng cho chanh nguyên quả. Thay đổi này chưa được xác nhận trên web.

## Chẩn đoán YOLO cục bộ

[Phép thử với sáu ảnh chọn trước](selected-yolo-fixed-threshold-20261226.json) chạy trong container không có mạng, ghim mã băm checkpoint và giữ ngưỡng 0,20. Ở kích thước 640, mô hình không trả hộp đúng cho tomato-02, banana-02, banana-03 và ảnh gạo lịch sử. Ở kích thước 960, hai ảnh tomato-02 và banana-03 có hộp đúng, hai ảnh còn lại vẫn thiếu. Gà và tỏi đối chứng có hộp ở cả hai kích thước.

Đây là chẩn đoán có chọn mẫu. Kết quả chưa chứng minh tăng kích thước ảnh cải thiện độ chính xác chung hoặc độ trễ. Không thay đổi ngưỡng, mô hình hoặc cấu hình triển khai. Khi không có hộp khớp, giao diện có thể vẫn hiển thị đề xuất đã qua bước kiểm tra ngữ nghĩa. Các lượt này không được tính là bằng chứng YOLO.

## Phiên bản và điều kiện đóng

Trong một lượt kiểm tra chanh, 48 tệp JavaScript web đã tải khớp SHA-256 với [bản ảnh FE đã xuất](fe-image-static-manifest-20261226.json). Xem [biên nhận đối chiếu](fe-release-image-comparison-normalized-20261226.json). Kết quả xác nhận các tệp tĩnh được quan sát, chưa xác nhận toàn bộ phiên bản máy chủ hoặc phiên bản backend.

Ảnh có sẵn này chưa đáp ứng điều kiện ảnh gốc được chụp sau mốc ghim runtime, đủ số lớp và được hai người gán nhãn, rà soát độc lập theo giao thức 10/12. Chưa có kết quả đầy đủ về độ chính xác và đối chứng ngoài phạm vi. Cần khắc phục hộp YOLO của gạo và các lượt không khớp, độ trễ dưới 3.000 ms đến gợi ý thực sự hiển thị, đồng thời tích hợp và nghiệm thu các PR còn mở. M-02 chưa đủ điều kiện đóng.

## Tái kiểm tra

Các tập lệnh chỉ chạy với tài khoản và web được phép. Đặt `M02_LIVE_URL`, `M02_TEST_USER` và `M02_TEST_PASSWORD` trong môi trường riêng. Không lưu thông tin đăng nhập vào biên nhận. Chuẩn bị ảnh có giấy phép cạnh danh mục nguồn và cài Playwright cho tập lệnh trình duyệt.

```powershell
node live-existing-photos-diagnostic.mjs existing-photo-provenance-20261226.json result.json ./m02-live-evidence.mjs
python probe-live-allergen-boundaries-20261226.py
python capture-fe-static-manifest.py
python run-selected-yolo-diagnostic.py --existing-dir <thu-muc-anh-co-san> --historical-dir <thu-muc-anh-lich-su> --output <tep-ket-qua-moi>
```

Tập lệnh đối chiếu FE cần manifest ảnh đầu vào có đường dẫn hợp lệ. Bản ghim ảnh FE trong tập lệnh chỉ dùng để so sánh tệp tĩnh.
