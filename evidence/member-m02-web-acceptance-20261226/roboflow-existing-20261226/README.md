# M-02 · Kiểm tra bổ sung với ảnh có sẵn từ Roboflow

Nguồn là [FOOD-INGREDIENTS v4](https://universe.roboflow.com/food-recipe-ingredient-images-0gnku/food-ingredients-dataset/dataset/4). Bản xuất cục bộ ghi giấy phép CC BY 4.0. Nhãn và dạng thực phẩm trong ảnh chưa được rà soát độc lập. Không lưu ảnh gốc hoặc đường dẫn cá nhân trong biên bản này.

## Chẩn đoán cục bộ

[Biên nhận](roboflow-yolo-sample-verified-20261226.json) ghi 35 ảnh được chọn từ tập test, thuộc 14 lớp có mẫu trong 19 lớp có ánh xạ. Mỗi lớp lấy tối đa 5 ảnh theo thứ tự mã băm. Bộ chọn loại ảnh trùng mã băm hoặc trùng nhóm tên tệp với train và validation. Cách nhóm theo tên chưa loại được mọi ảnh gần trùng hoặc ảnh biến đổi.

Ở ngưỡng 0,20 và kích thước 640, 23/35 ảnh có hộp cùng nhãn đích, 18/35 có ít nhất một hộp cùng nhãn đạt IoU từ 0,50 so với nhãn của bộ dữ liệu. Đây là số đếm trên mẫu chọn. Chưa đo precision, recall trên đủ 30 lớp hoặc tỷ lệ báo nhầm ngoài phạm vi. Chưa xác minh dữ liệu huấn luyện của checkpoint nên chưa biết mức trùng với bộ này.

## Kiểm tra gạo trên web

[Biên nhận đã lược thông tin tệp](live-rice-existing-redacted-20261226.json) ghi 4 ảnh gạo chọn từ cùng bộ dữ liệu. Web trả nhãn gạo ở 3/4 lượt, có hộp YOLO khớp ở 1/4. Cả 3 lượt có thẻ đều xóa bảng khi bỏ xác nhận. Liên kết nguồn đã kết xuất trong thẻ nhưng không ghi nhận đồng thời tiêu đề và liên kết trong vùng nhìn.

Thời gian đến tiêu đề của ba lượt là 8.055, 7.920 và 8.079 ms sau khi trừ chờ xác nhận. Không lượt nào dưới 3.000 ms. Kết quả cho thấy có một ảnh gạo có hộp khớp trên web, song chưa chứng minh độ ổn định của luồng.

## Tái kiểm tra

Tập lệnh chỉ chạy suy luận cục bộ trong container không có mạng. Không huấn luyện hoặc thay đổi ngưỡng của hệ thống. Cần bản xuất dữ liệu được phép dùng và bảng ánh xạ của dự án.

```powershell
python run-roboflow-yolo-sample.py --dataset <thu-muc-ban-xuat> --mapping <bang-anh-xa> --output <tep-ket-qua-moi>
```

Có thể dùng tùy chọn `--selection-only --web-rice-manifest <tep-rieng>` để tạo danh mục ảnh gạo cho phép thử web. Danh mục này chứa đường dẫn cục bộ nên chỉ lưu ở nơi được phép. Thực hiện thử web bằng tập lệnh trong [biên bản ảnh có sẵn](../post-image-existing-photos-20261226/README.md) với tài khoản thử được phép.

Bộ ảnh có sẵn không đáp ứng điều kiện ảnh gốc mới và rà soát độc lập của giao thức 10/12. Cần LEAD xác nhận giao thức thay thế nếu dùng ảnh lưu trữ làm bộ nghiệm thu chính thức. M-02 còn mở.
