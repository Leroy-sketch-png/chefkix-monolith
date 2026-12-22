# Mở rộng tham chiếu nguyên liệu ChefKix sang FooDB

Cập nhật sau kiểm tra runtime được ghi trong [báo cáo M-01 local và web](m01-runtime-review.md). Local có đề xuất model thật hiển thị bằng chứng đúng, web đã phân giải đúng 335 liên kết bổ sung nhưng lượt đề xuất web sau đó gặp giới hạn tần suất.

Theo yêu cầu mở rộng ánh xạ ngày 23/12/2026, bổ sung 335 tham chiếu có tên khớp duy nhất với bản FooDB mà hệ thống sử dụng. Tổng số tên có thể được bộ tra cứu nối sang FooDB tăng từ 25 lên 360. Trong bộ công thức duy trì, số tên được nối tăng từ 16 lên 44 trên 180 tên khác nhau.

## Phạm vi và kết quả

| Chỉ tiêu | Kết quả |
| --- | ---: |
| Bản ghi thực phẩm trong bản FooDB đã ghim | 992 |
| Tên khác nhau trong các danh mục được đối chiếu | 6.721 |
| Tên khớp duy nhất với FooDB | 367 |
| Ánh xạ hạt giống đã có | 25 |
| Tham chiếu nguồn bổ sung | 335 |
| Tên trùng được giữ lại để rà xung đột bí danh | 7 |
| Tổng tên bộ tra cứu hỗ trợ sau thay đổi | 360 |
| Tên trong bộ công thức được nối trước và sau | 16 → 44 |

[Bảng quyết định từng bản ghi](record-decisions.csv) bao gồm toàn bộ 367 tên trùng. [Kết quả đếm](coverage.json) ghi danh sách 28 tên bổ sung có trong bộ công thức. Các phạm vi danh mục có giao nhau, số tổng đã loại trùng.

[Báo cáo đối chiếu trước khi mở rộng](initial-coverage.md) được giữ để LEAD so sánh với thay đổi hiện tại. Các số liệu 25 ánh xạ trong báo cáo đó là đường cơ sở.

[Danh sách nguyên liệu công thức còn chưa nối](recipe-unresolved.csv) ghi đủ 136 tên còn lại. Danh sách này cần bằng chứng về dạng nguyên liệu và bản ghi nguồn trước khi nối tiếp.

## Bằng chứng và cách nối

Mỗi bản ghi bổ sung giữ tên nguồn nguyên vẹn, mã số Food.id, mã công khai FooDB và nhãn xuất phát từ danh mục ChefKix. Chỉ chuẩn hóa chữ hoa, khoảng trắng và dấu gạch dưới của từ vựng GISMo. Toàn bộ bản ghi được đối chiếu với đúng Food.json trong [gói nguồn FooDB](../member-foodb-source-20261114/README.md). Tệp mở rộng có phiên bản riêng và dấu kiểm tra cố định. Bộ nạp từ chối tệp bị thay đổi, tên hoặc mã trùng, mã nguồn sai dạng và xung đột với danh mục hạt giống.

Đây là liên kết tới bản ghi nguồn theo tên chính xác. Kiểm tra tự động đã thực hiện trên từng bản ghi, chưa có đánh giá chuyên gia độc lập cho cả 335 liên kết. Tên trùng chưa bảo đảm nguyên liệu trong một sản phẩm thực tế có cùng dạng chế biến hoặc thành phần. Bộ so sánh tiếp tục chỉ hiển thị sự hiện diện hợp chất khi dữ liệu có sẵn, và giữ giới hạn về độ đầy đủ, định lượng, tính phù hợp khi nấu và dị ứng.

Ví dụ, Cucumber → Jicama có thể nối tới đúng hai bản ghi nguồn. Jicama có Food.id là 520 và mã công khai FOOD00509. Hai trường này khác nhau và được kiểm tra riêng. Daikon radish và Green apple cũng có bản ghi chính xác. Applesauce tiếp tục chưa được nối. Tên Daikon chưa được coi là Daikon radish, các tên thêm chữ chỉ cách chế biến cũng chưa được tự động bỏ bớt.

Bảy tên được giữ lại để rà xung đột gồm cherry tomato, coriander, parmesan cheese, pepper, red onion, salted butter và white onion. Chúng đang tham gia hợp đồng bí danh của danh mục hạt giống. Việc đổi cách phân giải cần quyết định riêng về danh mục và kiểm tra tương thích. Không thay đổi 79 định danh và 25 ánh xạ đã có.

## Tích hợp

Bộ tra cứu cặp nguyên liệu và bộ phân giải danh tính nguyên liệu công thức cùng dùng tệp mở rộng. Cặp chỉ được đánh dấu phân giải đầy đủ khi cả hai phía có tham chiếu. Nếu một phía chưa rõ, giữ phía đã biết và không tạo mã cho phía còn lại. Tham chiếu bổ sung không tạo mã ChefKix hạt giống giả. API hiện có giữ nguyên cấu trúc phản hồi.

Thay đổi không bổ sung cạnh thay thế, không huấn luyện mô hình và không mở rộng dữ liệu dị ứng. Nó cho phép các đề xuất đã được trả về, chẳng hạn Cucumber → Jicama, đi tiếp tới kiểm tra dữ liệu FooDB. Một cặp có đủ định danh vẫn có thể thiếu dữ liệu hợp chất hoặc bị giữ lại ở kiểm tra khác.

Trong lúc chạy từ checkout mới trên Windows, kiểm tra phát hiện Git đổi xuống dòng của danh mục GISMo đã ghim khiến dấu kiểm tra không khớp. Bổ sung quy tắc giữ LF cho danh mục đó và tệp mở rộng để bảo toàn đúng byte khi checkout. Nội dung danh mục GISMo không đổi.

## Kiểm thử và tái lập

Biên nhận tổng hợp được ghi trong [test-results.json](test-results.json). Bộ kiểm tra Python đối chiếu mọi liên kết với mã nguồn, mã công khai, tên và nhãn xuất phát. Đồng thời kiểm tra tái tạo đúng byte và từ chối gói nguồn sai.

Kết quả trên checkout sạch với JDK 21 và Maven 3.9.9 đạt 674 ca Java, không có lỗi, trong tổng 681 ca. Bảy ca bỏ qua cần hiện vật FooDB/T395 bổ sung hoặc môi trường Mongo/bridge được bật riêng. Năm ca Python đạt, gồm đối chiếu toàn bộ 335 bản ghi với nguồn và kiểm tra tính tái lập. Không tính các ca bỏ qua là đã đạt.

Lần chạy toàn bộ đầu tiên trong workspace có một lỗi kiểm tra dấu của bộ công thức tham chiếu. Kiểm tra đó tìm thấy repo infrastructure bên cạnh có byte khác bản đã ghim. Chạy lại trên checkout sạch ngoài workspace thành công. Kết quả này xác minh danh sách tham chiếu 264 lượt tên trong repo, chưa xác minh bộ công thức đã triển khai hiện tại hoặc dữ liệu Mongo thực tế.

Bộ kiểm tra Java chạy từng bản ghi bổ sung qua bộ tra cứu, cặp đề xuất và bộ phân giải công thức. Có ca HTTP cho Cucumber với Jicama, Daikon radish, Green apple và Applesauce, cùng ca từ chối tệp bị sửa, tên chưa rõ, bí danh, bản dịch, dạng chế biến và mã mô hình nhập vào như tên nguyên liệu. Các bộ kiểm tra hiện có được chạy để phát hiện thay đổi hành vi ngoài dự kiến.

Từ thư mục gốc monolith, chạy các lệnh sau với Python và JDK 21/Maven sẵn có.

```powershell
python tools/build_foodb_exact_expansion.py evidence/member-foodb-source-20261114/foodb_2020_04_07_json.zip --check
python -m unittest discover -s tools -p test_foodb_exact_expansion.py -v
python tools/audit_foodb_exact_expansion.py
mvn -pl culinary -am test
```

## Bàn giao LEAD

- Rà bảng quyết định và tệp mở rộng trước khi chọn bản dựng triển khai. Yêu cầu hiện tại của người dùng cho phép thực hiện và push thay đổi. Quyền sử dụng dữ liệu tiếp tục theo giấy phép được ghi trong gói nguồn.
- Sau triển khai, xác nhận bản dựng rồi thử lại trên web bằng đề xuất thực có chứa cặp đã bổ sung. Kiểm tra thẻ của chính đề xuất đó, nguồn và phản hồi khi không có dữ liệu. Kết quả kiểm tra local của thay đổi này chưa chứng minh bản web đã chạy nó.
- Quyết định cách xử lý bảy xung đột bí danh và phạm vi kiểm tra chuyên gia cho các liên kết nguồn. Tiếp tục giữ nguyên liệu chưa rõ ở trạng thái chưa phân giải.
- Giữ các điều kiện M-02, C5, HGAT và CLIP trong [báo cáo nghiệm thu web trước đó](../MEMBER-nghiem-thu-web-va-ban-giao-LEAD-20261222.md). Mở rộng tham chiếu nguồn chưa đóng các điều kiện này.
