# Trạm thu thập ảnh M-02

Trạm chạy trên địa chỉ loopback và lưu ảnh vào thư mục cục bộ. Trạm không gọi mô hình, không tải ảnh lên mạng và không tự xác nhận nhãn. Chỉ dùng trên máy và phiên người dùng được phép lưu ảnh.

Mục Tiến độ bộ ảnh hiển thị số ảnh chờ nhãn, chờ rà soát, số ảnh đã chọn và độ phủ có hoặc vắng mặt theo từng lớp. Số đếm tạm loại các ảnh trùng nhóm hoặc mã băm. Kiểm định CSV vẫn phải xác minh tệp và biên bản trước khi chạy mô hình. Số dự đoán dương chỉ có sau khi khóa nhãn và suy luận.

## Mở trạm

Từ thư mục này chạy

~~~powershell
python server.py
~~~

Mở địa chỉ `http://127.0.0.1:8731` trong trình duyệt. Người sử dụng tự quyết định và cấp quyền camera khi trình duyệt yêu cầu. Dùng Ctrl+C trong cửa sổ chạy trạm để dừng. Có thể chọn thư mục lưu khác bằng `--data-dir` và cổng khác bằng `--port`.

Thư mục mặc định `private-data` chứa ảnh gốc, biên bản và danh mục xuất. Không đưa thư mục này vào Git hoặc gói bàn giao công khai.

## Thu thập và rà soát

1. Ghi tham chiếu quyền sử dụng, nguồn chụp và nhóm vật thể. Giữ cùng nhóm cho các ảnh liên tiếp của cùng vật thể hoặc phiên. Chỉ đổi nhóm khi có vật thể hoặc phiên độc lập.
2. Kiểm tra khung hình không chứa thông tin riêng tư. Mở camera và chụp ảnh. Trạm ưu tiên ảnh chụp trực tiếp của camera. Khi trình duyệt không hỗ trợ, trạm lưu toàn khung hình theo kích thước gốc của luồng, không cắt hay tăng cường.
3. Người gán nhãn xem ảnh mà chưa xem dự đoán, ghi từng lớp có, vắng mặt hoặc chưa rõ. Không tự chuyển lớp chưa rõ thành vắng mặt.
4. Một người khác rà ảnh, kiểm tra nhóm gần trùng và chọn tối đa một ảnh đại diện mỗi nhóm. Người rà soát có thể sửa nhãn, bản nhãn ban đầu và lịch sử rà soát vẫn được giữ.
5. Xuất CSV. Bộ kiểm định giao thức kiểm tra ảnh, mã băm, thời gian, nhóm và nhãn trước khi ghi tệp trong `private-data/exports`. Chỉ ảnh đã chọn và rà soát mới được xuất.

Các xác nhận về quyền dùng, người rà soát, ảnh gốc và tính độc lập là thông tin do con người cung cấp. Trạm không chứng minh danh tính, quyền sử dụng hoặc ảnh chưa từng có trong dữ liệu huấn luyện. Cần lưu biên bản quyền và rà soát riêng trong nơi được phép lưu.

## Sau khi xuất

Áp dụng giao thức ngày 10/12. Bản runtime YOLO cục bộ đã ghim nằm trong `protocol/local-cpu-runtime-pinned.json`. Khi thay đổi môi trường hoặc mô hình, lập đợt thu thập và bản ghim mới trước khi chụp. Không sửa bản ghim để hợp thức hóa ảnh cũ.

Kiểm tra runtime Docker cục bộ và xác thực danh mục trước khi chạy

~~~powershell
python run_evaluation.py --check-runtime
python run_evaluation.py --manifest private-data/exports/<ten-tap>.csv
~~~

Sau khi rà soát và khóa danh mục, chạy lệnh sau để khóa biên nhận, chạy YOLO và chấm điểm trong container không có mạng. Lệnh chỉ dùng ảnh được chọn trong danh mục và lưu kết quả dưới `private-data/results`.

~~~powershell
python run_evaluation.py --manifest private-data/exports/<ten-tap>.csv --run
~~~

Mã thoát 0 là đạt ngưỡng bộ dò, 3 là chưa đủ dữ liệu để đánh giá, 4 là không đạt. Các mã này không xác nhận nghiệm thu sản phẩm. Khi thay đổi runtime phải thu thập lại theo giao thức. Xem `protocol/m02_fresh_cohort.py` về quy tắc kiểm định. Kiểm tra thiết bị thật và nghiệm thu web vẫn cần biên bản riêng.

## Kiểm thử

~~~powershell
python -m unittest discover -s . -p "test_*.py" -v
node --check app.js
python test_evaluation_synthetic.py
~~~

`test_browser.mjs` kiểm thử trình duyệt với camera giả lập và thư mục tạm. Cần cài Playwright và Chromium hoặc đặt `M02_PLAYWRIGHT_MODULE` cùng `M02_CHROME`. `test_evaluation_synthetic.py` cần Docker và image đã ghim tại máy. Ảnh giả lập chỉ dùng cho kiểm thử công cụ, không đưa vào bộ ảnh thật.
