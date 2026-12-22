# Kiểm tra M-01 sau mở rộng ánh xạ

Ngày 23/12/2026 theo giờ Việt Nam. Kiểm tra thực hiện sau khi mã mở rộng đã được push. Người dùng cho phép dùng khóa API trong env để chạy local khi kết nối quản trị staging chưa truy cập được.

## Kết quả chính

Local đã có một đề xuất mới do Gemini thực sự trả về, Cucumber → Jicama, hiển thị đúng bằng chứng của chính cặp trên thẻ đề xuất. Số 169 hợp chất chung khớp phép giao các mã hợp chất từ hai phản hồi FooDB. Ca Butter → Coconut oil hiển thị đúng 17 hợp chất chung. Cả hai phía có định danh và nguồn đúng. Các lựa chọn chưa được nối tiếp tục hiển thị thông báo không thực hiện so sánh.

Trên môi trường web nghiệm thu, trước khi cập nhật, bốn tên Cucumber, Jicama, Daikon radish và Green apple đều chưa được phân giải qua API ánh xạ. Kiểm tra lại sau CI vào 00:52 ngày 23/12 xác nhận cả 335 liên kết bổ sung đều trả đúng mã số, mã công khai và tên nguồn. Tuy nhiên, lượt mở đề xuất M-01 trên web sau đó báo dịch vụ thay thế miễn phí đang giới hạn tần suất. Chưa đóng tiêu chí hiển thị bằng chứng trên cùng thẻ của một đề xuất mới trên web.

## Phạm vi môi trường

| Thành phần | Phạm vi thực sự đã kiểm tra |
| --- | --- |
| Backend local | JAR dựng từ checkout sạch có cùng mã ánh xạ với bản đã push. Mongo và Redis dùng dữ liệu tạm trên loopback. |
| AI local | Dịch vụ AI từ bản nguồn dùng cho môi trường này, gọi Gemini qua khóa có sẵn trong env. Log xác nhận cả model yêu cầu và model trả về là gemini-3.5-flash-lite cho hai lượt thành công. |
| Giao diện local | Bản build sản phẩm đã có từ đợt kiểm tra trước, nền nguồn FE b9568356 và các sửa đổi local được lưu trong biên nhận nguồn. Chưa dựng lại từ FE main mới nhất. |
| Tài khoản và công thức local | Dữ liệu kiểm tra tự tạo, có tài khoản tạm, Cucumber salad, Banana Bread và Cabbage salad. Không kiểm tra đăng nhập Keycloak hoặc bắt đầu, hoàn tất phiên nấu thực. |
| Đường gọi AI local | Công cụ kiểm tra chuyển nguyên yêu cầu tới AI local bằng khóa dịch vụ nội bộ và chuyển nguyên phản hồi về giao diện. Hai lượt thành công có gọi model thật. Chưa nghiệm thu proxy AI production qua đường này. |
| FooDB local | API định danh và API dữ liệu hợp chất của backend đang chạy thật, với hiện vật và gói nguồn đã ghim. |
| Web | Đăng nhập thật bằng tài khoản nghiệm thu. Kiểm tra API với phiên xác thực đang dùng trong trình duyệt. Không giả lập phản hồi trong các lượt web. |

## Đề xuất do model thực sự trả về ở local

| Nguyên liệu gốc | Lựa chọn được trả về | Kết quả trên chính thẻ |
| --- | --- | --- |
| Cucumber | Jicama | Phân giải đúng hai bản ghi, hiển thị 169 hợp chất chung, khớp phép giao mã hợp chất. |
| Cucumber | Zucchini | Chưa có ánh xạ chính xác, không hiển thị so sánh hợp chất. |
| Cucumber | Celery | Chưa có ánh xạ chính xác, không hiển thị so sánh hợp chất. |
| Butter | Coconut Oil | Phân giải đúng hai bản ghi, hiển thị 17 hợp chất chung, khớp phép giao mã hợp chất. |
| Butter | Vegetable Oil | Chưa có ánh xạ chính xác, không hiển thị so sánh hợp chất. |
| Butter | Applesauce | Chưa có ánh xạ chính xác, không hiển thị so sánh hợp chất. |
| Cabbage | Không có đề xuất | AI trả 503, giao diện báo dịch vụ tạm thời không khả dụng. Log ghi provider không khả dụng. Chưa xác định nguyên nhân gốc của lỗi này. |

Hai lượt thành công có thời gian phản hồi AI khoảng 4,6 và 6,3 giây. Đây là thời gian gọi dịch vụ cho đề xuất M-01, không dùng làm số đo ảnh đến gợi ý của M-02. Tổng số yêu cầu model ở local là ba, gồm hai thành công và một lỗi. Không chọn lại ứng viên hoặc thay phản hồi model để tạo hai kết quả dương tính trên.

![Cặp mới Cucumber và Jicama hiển thị 169 hợp chất chung](runtime-images/local-real-cucumber-jicama.png)

Ảnh chụp toàn vùng trình duyệt với khung đỏ đánh dấu bằng chứng. Tài khoản và công thức trong ảnh là dữ liệu kiểm tra local.

![Đối chứng Butter và Coconut oil hiển thị 17 hợp chất chung](runtime-images/local-real-butter-coconut.png)

## Kiểm tra riêng phần hiển thị cho cả ba cặp

Để kiểm tra cả Daikon radish và Green apple khi model chưa trả về hai lựa chọn đó trong lượt hiện tại, dùng danh sách đề xuất cố định cho một lượt kiểm tra giao diện riêng. Các API định danh và hợp chất vẫn chạy thật. Lượt này không gọi model và không được tính là bằng chứng model đã sinh ba đề xuất đó.

| Cặp kiểm tra hiển thị | Số hợp chất chung |
| --- | ---: |
| Cucumber → Jicama | 169 |
| [Cucumber → Daikon radish](runtime-images/local-contract-cucumber-daikon.png) | 198 |
| [Cucumber → Green apple](runtime-images/local-contract-cucumber-green-apple.png) | 140 |

Đối chiếu từng cặp với mã thực phẩm gốc và ứng viên, phép giao mã hợp chất và dấu nguồn. Đã mở danh sách trên giao diện, kiểm tra đủ từng mã hợp chất chung, không trùng hoặc thừa so với phép giao từ API. Mở mục nguồn trên chính thẻ cũng hiển thị đúng dấu của manifest và Food.json. Cả ba cặp đều đạt các kiểm tra này. Kết quả chi tiết được lưu trong [biên nhận tổng hợp](runtime-results.json). Không suy ra độ phù hợp khi nấu, lượng thay thế hay an toàn dị ứng từ các con số này.

[Ảnh đối chứng Applesauce chưa phân giải](runtime-images/local-real-unmapped-applesauce.png) ghi lại việc không hiển thị so sánh cho lựa chọn chưa có định danh nguồn.

## Trạng thái triển khai và nghiệm thu web

CI của mã ánh xạ đã kiểm tra Maven và tạo image staging thành công. [Lượt CI tương ứng](https://github.com/Leroy-sketch-png/chefkix-monolith/actions/runs/51125512990) cung cấp bằng chứng build. Web sau đó chuyển từ chưa phân giải bốn tên kiểm tra sang phân giải đúng toàn bộ 335 liên kết bổ sung. Phiên bản container và digest đang chạy trên host chưa được đọc trực tiếp do kết nối SSH quản trị timeout.

Ở lượt M-01 web sau cập nhật, giao diện dưa leo báo giới hạn tần suất của dịch vụ thay thế miễn phí. Không có đề xuất hoặc bằng chứng cùng thẻ để xác nhận trong lượt này. Một lượt thao tác công thức bơ bị timeout ở công cụ trình duyệt, chưa dùng làm bằng chứng lỗi backend. Không thay dữ liệu hoặc phản hồi web để tạo kết quả đạt.

## Bàn giao LEAD

- Xác nhận digest container monolith đang chạy với image từ CI đã ghi, giữ bản image trước để có thể khôi phục khi cần.
- Kiểm tra quota và tình trạng provider của luồng thay thế trên web. Khi dịch vụ khả dụng, thử một đề xuất thực có cặp được nối rồi ghi mã, nguồn và số hợp chất trên đúng thẻ đó. Giữ trường hợp giới hạn tần suất trong biên bản.
- Đối chiếu lại bằng FE main hiện tại nếu cần tiêu chí nghiệm thu trọn bộ phiên bản mới. Phạm vi đã xác nhận ở đây gồm backend mới và bản build FE local được mô tả ở trên.
- Giữ phần đối chiếu nguồn, bằng chứng local, kiểm tra giao diện với danh sách cố định và kết quả web thành các loại bằng chứng riêng. Các điều kiện M-02 và C5 trong báo cáo trước vẫn cần bằng chứng tương ứng.

Không có khóa API, token, env hoặc nhật ký chứa thông tin đăng nhập được đưa vào gói báo cáo này. Dữ liệu FooDB tiếp tục có nguồn và giấy phép tại [biên bản nguồn](../member-foodb-source-20261114/README.md).
