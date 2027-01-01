# Biên bản nghiệm thu web Iron Chef và bàn giao cho LEAD

Ngày 22/12/2026 theo UTC, sang ngày 23/12 theo giờ Việt Nam. Phạm vi gồm luồng sản phẩm M-01, M-02, M-03 và các điều kiện C5 liên quan trong backlog. Kết quả dưới đây ghi nhận trực tiếp trên môi trường nghiệm thu được cấp, trừ các mục được ghi rõ là bằng chứng trước đây hoặc cần kiểm tra ngoài web.

## Kết luận

Luồng ảnh chanh → nhận diện → xác nhận → gợi ý thay thế có thể chạy trên web. Danh sách xác nhận được cập nhật đúng khi thêm hoặc xóa nguyên liệu. Cook Now mở lại phiên đang có và hiển thị lựa chọn nguyên liệu từ ảnh. Chưa đủ bằng chứng để đóng toàn bộ M-02 hoặc C5. Kết quả đo độ trễ thay đổi giữa hai đợt, dịch vụ ghép công thức theo nguyên liệu chưa được cấu hình và các điều kiện kiểm toán, hiệu chuẩn, quyền dữ liệu còn cần xử lý.

| Hạng mục | Kết quả nghiệm thu | Phần còn mở |
| --- | --- | --- |
| M-01 | Đã thử đề xuất cho bơ trong Banana Bread và dưa leo trong một công thức. Các cặp được mở đều không tìm được ánh xạ FooDB đáng tin cậy; giao diện không so sánh hợp chất cho các cặp này. | Chưa tái hiện cặp dương tính trên bản web này. Tiêu chí hẹp đã có biên bản đạt ngày 12/12, với bơ → dầu dừa và 17 hợp chất được liệt kê chung. Cần xác định phiên bản đang triển khai trước khi đối chiếu lại. |
| M-02 | Chanh và gà được nhận diện, xác nhận rồi mới đi vào danh sách. Với chanh, Graph trả gợi ý và mở được bằng chứng cùng cặp. Gạo và sữa không được chọn khi thử. | Chưa đạt điều kiện nghiệm thu toàn bộ theo bộ ảnh và cách đo đã chốt. Cần giữ cả ca không có gợi ý, bị giữ lại, lỗi và hết thời gian. |
| M-03 | Graph Explorer so sánh chanh và chanh xanh, hiển thị 192 hợp chất chung trong phần dữ liệu được trả về. Giao diện cảnh báo phần dữ liệu có thể chưa đầy đủ. | Chỉ xác minh FooDB trên web. Bảng nghiên cứu T395 chỉ có bằng chứng local trong phạm vi được duyệt. Rà tài liệu FDC của MEMBER đã hoàn thành; mọi chuyển giao, ánh xạ hoặc tích hợp FDC cần quyết định riêng của LEAD và HUMAN. |
| C5 | Đã quan sát các luồng giao diện và API được gọi khi sử dụng. | Chưa đủ bằng chứng để đóng C5. Các điều kiện ngoài giao diện được liệt kê riêng bên dưới. |

## Cách nghiệm thu

- Đăng nhập bằng tài khoản nghiệm thu được cấp. Chrome trên máy tính, cửa sổ 1440 × 900, ngôn ngữ tiếng Anh, phiên trình duyệt tự động. Đăng nhập trả HTTP 200 và giao diện vào được trang đã xác thực.
- Dùng ảnh công khai có ghi nguồn trong [bộ ảnh M-02](m02-baseline-20261214/source-attribution-frozen.csv). Ảnh chanh, gà sống, gạo và sữa được chọn để kiểm tra các tình huống khác nhau. Đây là tập kiểm tra nhỏ, chưa đại diện cho toàn bộ lớp nguyên liệu.
- Không giả lập phản hồi API. Thao tác chọn và xác nhận được tự động hóa. Không bắt đầu phiên nấu mới, không lưu lựa chọn thay thế, không thay đổi hồ sơ dị ứng hoặc gửi phản hồi đánh giá.
- Phiên bản triển khai chưa được xác minh từ bản dựng. Các tham chiếu trong [backlog MEMBER](../BACKLOG_MEMBER.md) và [backlog LEAD](../BACKLOG_LEAD.md) dùng để đối chiếu phạm vi, không chứng minh phiên bản đang chạy.

## Kết quả theo luồng

### M-02, ảnh và gợi ý thay thế

| Ca | Quan sát |
| --- | --- |
| Chanh | Dịch vụ nhận diện thật trả 200, nhận diện chanh. Sau xác nhận, dịch vụ Graph trả 200 với chanh xanh và giấm gạo. Mở chi tiết chanh → chanh xanh thấy 192 quan hệ hợp chất chung trong phần dữ liệu được trả về. Chưa kiểm tra bằng chứng của giấm gạo trong lượt này. |
| Gà sống | Dịch vụ nhận diện thật trả 200, nhận diện gà. Trước xác nhận không có yêu cầu ghép công thức; sau xác nhận danh sách gửi đi chứa gà. Chưa đo thời gian gợi ý thay thế cho ca này. |
| Gạo | Dịch vụ trả 200 nhưng không đưa ra một nguyên liệu đủ tin cậy. Giao diện yêu cầu thử ảnh khác hoặc nhập tay. Không có yêu cầu ghép công thức trước xác nhận. |
| Sữa | Dịch vụ trả 200 nhưng không đưa ra một nguyên liệu đủ tin cậy. Không có yêu cầu ghép công thức trước xác nhận. Đây là ca ngoài phạm vi nhận diện đã chọn. |

Điểm nhận diện của mô hình không phải độ chính xác đã hiệu chuẩn. Quan hệ hợp chất chung cũng chưa chứng minh tính phù hợp khi nấu, định lượng hoặc an toàn dị ứng.

### Độ trễ M-02

Đo từ ngay trước thao tác tải ảnh đến khi thẻ gợi ý đầu tiên xuất hiện trong vùng nhìn thấy và không bị che tại điểm kiểm tra. Đồng hồ gồm thao tác xác nhận tự động và bấm tìm gợi ý. Thời gian chờ của người dùng thực chưa được đo. Bốn lượt dùng cùng một ảnh chanh và cùng cách đo.

| Lượt | Xác nhận xong | Thẻ đầu tiên trong vùng nhìn thấy | So với mục tiêu dưới 3 giây |
| --- | ---: | ---: | --- |
| 1 | 2.166 ms | 2.676 ms | Đạt |
| 2 | 1.839 ms | 2.358 ms | Đạt |
| 3 | 2.064 ms | 2.447 ms | Đạt |
| 4 | 2.001 ms | 2.411 ms | Đạt |

Đợt này có 4/4 lượt dưới 3 giây, trung vị 2.429 ms. Đợt trước trong cùng ngày ghi 3.640, 2.470, 3.106 và 3.499 ms, chỉ 1/4 lượt dưới 3 giây. Một lượt chẩn đoán 3.964 ms có thêm thời gian chờ hộp thoại âm thanh nên được tách riêng. Có lần thao tác tự động bị hộp thoại âm thanh chặn, sau đó chạy lại với thao tác đóng hộp thoại. Các lượt chặn của công cụ không được tính là lỗi dịch vụ.

Kết quả cho thấy biến động giữa các đợt. Cần chốt bản dựng, thiết bị, bộ ảnh và cách đo theo [backlog M-02](../BACKLOG_MEMBER.md) trước khi dùng làm bằng chứng đóng hạng mục. Mốc đường cơ sở 24/12 và đánh giá 08/01 vẫn cần bộ kết quả đầy đủ.

### Ghép công thức và Cook Now

- Tìm công thức từ danh sách đã xác nhận là luồng riêng với gợi ý thay thế. Trong bốn lượt chanh, dịch vụ ghép công thức theo nguyên liệu trả 503 và giao diện dùng tìm kiếm tên chính xác trong danh mục. Hai thẻ công thức xuất hiện trong ca đã thử, mở được trang xem công thức. Không có bằng chứng rằng HGAT đã chạy.
- Với chanh đã xác nhận và chanh xanh nhập tay, yêu cầu ghép nhận cả hai tên. Sau khi xóa chanh, yêu cầu chỉ còn chanh xanh. Xóa toàn bộ làm vùng kết quả biến mất. Xác nhận lại chanh rồi mở Cook Now đưa người dùng về trang chính và mở giao diện phiên nấu hiện có.
- Trong phiên nấu, chọn nguyên liệu thiếu là thịt lợn xay. Với bước đã hoàn thành, giao diện thông báo không gợi ý hoặc ghi thay thế. Khi chọn bước còn làm, chanh xuất hiện trong danh sách có từ ảnh. Yêu cầu gửi đúng chiều từ thịt lợn xay sang nguyên liệu đang có là chanh. API trả 200 với 0 lựa chọn và giao diện thông báo chưa tìm được phương án cho bước này. Không áp dụng hay lưu phương án thay thế. Đường đi này thuộc phần LEAD phụ trách, tách khỏi phép đo M-02.
- Trang xem công thức hiển thị nút “Already Cooking” bị khóa khi tài khoản đã có phiên nấu. Vì vậy chưa kiểm tra được khởi tạo một phiên mới hoặc hoàn tất một phiên bằng tài khoản này.

### M-01, cùng thẻ đề xuất

Trên Banana Bread, yêu cầu thay bơ trả một lựa chọn sốt táo. Mục chi tiết của chính lựa chọn đó báo không xác định được mã FooDB đáng tin cậy nên không so sánh hợp chất. Với dưa leo, ba lựa chọn được mở đều không có ánh xạ đáng tin cậy. Giao diện không tự tạo bằng chứng cho các cặp này. Kết quả này không thay đổi biên bản [M-01 đã đạt trong phạm vi hẹp](member-m01-current-default-cook-now-20261212.md). Cần bản dựng triển khai và một lượt có cặp dương tính nếu muốn xác nhận lại trên web.

### M-03, nguồn dữ liệu

Trong Graph Explorer, chọn chanh và chanh xanh, sau đó mở so sánh. Giao diện hiển thị 192 hợp chất chung, đồng thời báo phần liên kết có thể chưa đầy đủ. Hai danh sách còn lại có 1 và 2 hợp chất riêng trong phần trả về. Kết quả chỉ phản ánh sự hiện diện trong dữ liệu FooDB được chọn. Không suy ra lượng, mùi vị, dinh dưỡng, khả năng thay thế hoặc an toàn.

[Rà soát hợp đồng FDC](member-m03-fdc-contract-review-20261212.md) đã hoàn thành ở mức tài liệu. Tài liệu công khai phân biệt nguồn dẫn xuất chất dinh dưỡng với tham chiếu mẫu. Sự hiện diện của trường LOQ trong đúng bản phát hành còn chưa được xác minh. Không truy cập bản ghi FDC hoặc mở rộng ánh xạ trên web trong đợt này.

## C5 và các điều kiện cần bằng chứng riêng

| Điều kiện | Phạm vi đã kiểm tra và việc còn lại |
| --- | --- |
| T-03 | So sánh FooDB trên giao diện không chứng minh dấu kiểm tra của hiện vật được phục vụ. MEMBER cần ghép dấu do máy chủ tính, dấu ở chân trang Explorer và đúng tệp mô tả trong môi trường được phép. Chưa xác minh trong đợt web này. |
| T-06, T-07 | Web không cung cấp cách chọn các trạng thái hiệu chuẩn để kiểm tra. Cần kiểm tra đường gợi ý với trạng thái rỗng, ngưỡng hợp lệ, ngưỡng không có thông tin và thiếu hiệu chuẩn. LEAD chốt quy trình hiệu chuẩn, MEMBER kiểm tra hành vi. |
| T-08 | Giao diện đề nghị thêm hồ sơ dị ứng. Chưa đối chiếu hồ sơ đã lưu hoặc kiểm tra ca bản ghi gắn nhóm dị ứng cụ thể có bằng chứng chưa rõ. LEAD cần xác nhận quyền dùng bản ghi và hồ sơ, MEMBER chạy ca đó cùng đối chứng. |
| T-09 | Có yêu cầu đọc Graph và yêu cầu gợi ý riêng. Trình duyệt cũng ghi nhận sự kiện và nhịp hiện diện. Chưa đối chiếu trạng thái dữ liệu nghiệp vụ trước và sau. MEMBER cần môi trường được phép để so sánh cùng phản hồi gợi ý và trạng thái dữ liệu, đồng thời tách các thay đổi vận hành. |
| T-10, T-11 | Web đang chạy không chứng minh khả năng dựng lại bản demo ngoại tuyến hoặc phạm vi tài sản được phép chia sẻ. MEMBER cần chạy bản demo từ bản sao sạch với đầu vào được phép. LEAD rà phạm vi phát hành và tài sản. Bằng chứng phát lại local trước đây chưa thay thế bước này. |

Các điều kiện khác của C5 giữ nguyên trạng thái trong [bản đồ nghiệm thu C5](iron-chef-lead-member-handoff-20261105/t52-c5-acceptance-map.md). Đợt này không chạy lại kiểm toán nguồn, kiểm tra sửa hiện vật hoặc bộ kiểm thử tự động ngoài web. Không có kết luận về giá trị sản phẩm, độ bao phủ hiệu chuẩn hay an toàn dị ứng.

## Yêu cầu LEAD và DevOps tiếp tục

1. Xác nhận bản dựng và cấu hình web nghiệm thu, cung cấp cách đối chiếu với bản nguồn và chọn thiết bị, bộ ảnh cùng phương pháp đo cho M-02. MEMBER tiếp tục ghi đủ các kết quả, kể cả không có gợi ý và lỗi.
2. Xác nhận kế hoạch cho dịch vụ HGAT ghép công thức theo nguyên liệu. Hiện giao diện có đường tìm theo tên dự phòng. Tìm công thức bằng ảnh món ăn và CLIP nằm trong luồng riêng, chưa được nghiệm thu ở đợt này. Khoảng trống CLIP thuộc LEAD và không chặn gợi ý thay thế của M-02.
3. Cung cấp môi trường được phép để MEMBER kiểm tra T-03 và T-09. Chốt quy trình hiệu chuẩn C3 cho T-06, T-07 và quyền dùng bản ghi, hồ sơ cho T-08. MEMBER tiếp tục kiểm tra các hành vi tương ứng.
4. Quyết định người phụ trách và đầu vào được phép cho bản demo T-10, rà phạm vi chia sẻ T-11. Chốt quy trình dùng FDC, quyền chuyển giao và phương án ánh xạ cùng HUMAN. Tiếp tục dùng FooDB và T395 trong phạm vi đã duyệt.
5. Với các mục nghiên cứu độc lập trong backlog LEAD, chốt phương pháp ước lượng phù hợp thiết kế cho H1 cùng người rà soát độc lập, và quy trình hiệu chuẩn còn vướng của C3. Với H4, xác nhận 12 trường hợp có nguồn, quyền hiển thị, điều kiện đồng thuận và xác định bằng văn bản của cơ sở. Với thí điểm tiếng Việt C1, nêu người phụ trách nguồn ca, người viết và người rà soát. Chưa có cơ sở để suy ra kết quả nghiên cứu hoặc quyền tuyển người tham gia từ lần thử web này.

LEAD vui lòng phản hồi theo từng mục, ghi người phụ trách, thời hạn và bằng chứng có thể kiểm tra. Nếu chưa có đầu vào hoặc quyết định, giữ mục đó mở và tiếp tục các phần độc lập.

## Danh sách bàn giao

- [x] MEMBER đã chạy luồng ảnh, xác nhận, xóa và xem gợi ý trên web, đồng thời kiểm tra trang Graph và thao tác Cook Now có thể thực hiện với phiên hiện có.
- [ ] MEMBER và DevOps đối chiếu bản dựng, chốt bộ ảnh cùng cách đo, hoàn thiện bằng chứng M-02 theo các mốc 24/12 và 08/01.
- [ ] LEAD và DevOps cung cấp môi trường kiểm tra T-03, T-09 và quyết định các điều kiện dữ liệu, hiệu chuẩn cho T-06 đến T-08. MEMBER chạy và ghi kết quả trong phạm vi được cấp.
- [ ] MEMBER kiểm tra khả năng dựng lại bản demo ngoại tuyến T-10 từ bản sao sạch với đầu vào được phép. LEAD rà phạm vi chia sẻ T-11.
- [ ] LEAD và HUMAN ghi quyết định cho FDC và các điều kiện nghiên cứu còn mở. LEAD xác nhận kế hoạch cho HGAT và CLIP theo từng luồng riêng.
