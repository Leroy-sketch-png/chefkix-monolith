# Khắc phục và kiểm tra lại tích hợp USDA/FooDB

Ngày kiểm tra 23/12/2026. Phạm vi gồm mã tích hợp hiện tại, toàn bộ bản ghi trong chỉ mục USDA Foundation đã ghim và toàn bộ nút thực phẩm trong graph FooDB đã ghim. Báo cáo này cập nhật các phát hiện USDA của [lượt nghiệm thu trước](https://github.com/Leroy-sketch-png/chefkix-monolith/blob/ac8cebd2ad2da378ed02dce229480f0c0f8ebfad/evidence/member-full-local-acceptance-20261223/README.md). Các kết quả cũ được giữ như biên bản lịch sử.

Hai lỗi USDA cũ đã được khắc phục và sáu kiểm tra tái hiện cũ đều đạt. Nhãn 100 g đã xuất hiện trong bảng trên bản production local. Mã đã push lên FE main tại [6fb72ccc](https://github.com/Leroy-sketch-png/chefkix-fe/commit/6fb72ccc77c5eb50b3d44b1c674919ecda4a7c5d). Không sửa dữ liệu nguồn để tạo kết quả đạt.

## Kết quả đã xác nhận

| Kiểm tra trên nguồn/bản dựng hiện tại | Kết quả |
| --- | --- |
| Toàn bộ Jest FE | 2.102 ca đạt, 21 bỏ qua; 355 bộ đạt, 3 bộ bỏ qua; không có ca hoặc bộ thất bại |
| Các bộ liên quan USDA/FooDB | 112 ca đạt trong 9 bộ, nằm trong tổng Jest ở trên |
| Generator, runner Node riêng | 5/5 đạt; đã thêm bước chạy vào CI |
| TypeScript, ESLint và production build | Đạt, không có cảnh báo/lỗi ESLint; standalone assets chuẩn bị thành công |
| CI trên commit đã push | Hai job Lint, Test & Build và Build & Publish Staging Image đều thành công; gồm bước generator mới và ba bước kiểm thử trình duyệt |
| Dựng lại USDA index và labels | Khớp cấu trúc hoàn toàn bản theo dõi, giữ 424 thực phẩm và 2.043 dòng |
| Kiểm toán nguồn USDA độc lập | 22.473 trường khớp JSON, ZIP chứa đúng JSON, không có sai lệch |
| Ma trận helper trên dạng nguồn không nhập nhằng | 178.084 trường hợp có thứ tự, gồm từ chối cùng bản ghi |
| USDA trên trình duyệt | 4 cặp/17 dòng đúng; cả 4 nhãn 100 g được kiểm tra nằm trọn vùng nhìn thấy; 10/10 bản ghi âm và 5/5 ca từ chối đạt |
| Lỗi tải chunk USDA và thử lại | Thông báo xuất hiện, thử lại tải dữ liệu thật thành công |
| FooDB API và oracle nguồn độc lập | 971/971 nút đúng; 107.496 quan hệ được phép xuất khớp mã, tên và hỗ trợ nguồn |
| Trạng thái 971 nút | 772 AVAILABLE, 15 NO_ELIGIBLE_RELATION_UNKNOWN, 184 UNKNOWN_OR_OUT_OF_SCOPE, đúng oracle |
| Ánh xạ tên đang phục vụ | 360/360 đúng, gồm 335 tên bổ sung và 25 tên seed có định danh FooDB |
| M-01 qua model thật | Cucumber → Jicama, 169 hợp chất trên đúng thẻ; các lựa chọn chưa nối giữ trạng thái chưa phân giải |
| Butter → Coconut oil kiểm tra riêng | Thẻ hiển thị đúng 17 hợp chất qua API thật, với đề xuất cố định được ghi rõ nguồn gốc |
| Hồi quy ảnh M-02 | 13/26 có gợi ý, 9 không có ứng viên, 4 sai/ngoài phạm vi; thêm 1 lượt Peanuts từ chối; 0 lỗi/timeout |
| Kiểm tra Graph chỉ đọc | Phản hồi ổn định, không phát hiện ghi Mongo/Redis trong cửa sổ đo, đối chứng chủ động được phát hiện |

[Biên nhận kiểm thử và revision](test-summary.json), [nguồn USDA](usda-source-audit.json), [dựng lại nguồn](source-regeneration.json), [toàn graph FooDB](foodb-full-api-audit.json), [ánh xạ tên](identity-runtime.json), [USDA trên trình duyệt](usda-browser.json), [M-01](m01-results.json), [M-02](m02-summary.json) và [kiểm tra chỉ đọc](runtime-read-audit.json).

Đây là kiểm thử dữ liệu và hành vi trong phạm vi trên. Một nút không được phép xuất hoặc một tên chưa nối không được biến thành kết quả có bằng chứng. Không diễn giải số ca đạt là độ chính xác khoa học của gợi ý thay thế.

## Thay đổi đã thực hiện

| Vấn đề | Hành vi sau sửa | Bằng chứng cần đối chiếu |
| --- | --- | --- |
| Tính chênh lệch từ lượng dưới ngưỡng định lượng | Chỉ tính khi cả hai lượng hữu hạn, cùng chất, cùng đơn vị và không bị LOQ hoặc thiếu dữ liệu | Kiểm thử cũ từng thất bại, kiểm thử cả hai chiều và kiểm thử giao diện |
| Infinity được coi là lượng đã báo cáo | Infinity, −Infinity, NaN và lượng sai kiểu được hiển thị là chưa xác định; không tạo chênh lệch | Ma trận kiểm tra số không hợp lệ |
| Ngưỡng LOQ bằng 0 hoặc không hợp lệ | Không chuyển thành một lượng 0 chính xác và không tạo chênh lệch | Ma trận LOQ, thiếu lượng và trường hợp mâu thuẫn |
| Thiếu cơ sở so sánh | Bảng luôn ghi “trên 100 g của mỗi thực phẩm tham chiếu”, tách khỏi tổng công thức/khẩu phần, có tiếng Việt và tiếng Anh | Kiểm thử hai ngôn ngữ và ảnh bản production local |
| Giá trị âm từ nguồn | Giữ nguyên số nguồn, đánh dấu rõ là giá trị âm từ nguồn và không tính chênh lệch chính xác ở dòng đó | Toàn bộ 10 dòng carbohydrate âm trong snapshot và kiểm thử giao diện |
| Bảng cũ xuất hiện trên cặp mới | Lựa chọn tham chiếu gắn với đúng cặp, lượng và ngữ cảnh chuẩn bị; đổi cặp khởi tạo lại trạng thái | Kiểm thử đổi props sau lựa chọn thủ công |
| Tải chunk dữ liệu thất bại | Hiện thông báo và nút thử lại; không để lỗi promise không được xử lý hoặc hiện bảng không có nguồn | Kiểm thử lỗi tải và thử lại |
| Lý do không thể so sánh thiếu rõ ràng | Có thông báo riêng cho cùng bản ghi, mô tả nhập nhằng và không có chất chung đủ điều kiện | Năm trường hợp từ chối trên trình duyệt |
| Khoảng trắng cuối mô tả nguồn | Cổng tự động và resolver dùng cùng phép chuẩn hóa khoảng trắng ngoài/case, giữ nguyên mô tả trong dữ liệu nguồn | Hai bản ghi Snow crab và Pasta, cùng kiểm tra toàn bộ dạng nguồn |
| Công cụ tạo chỉ mục USDA bỏ hồ sơ rỗng và có thể ghi sai dấu ZIP | Giữ thực phẩm không có chất thuộc sáu mã đã chọn; tính hai dấu từ hai tệp thực; từ chối trùng ID/dòng chất thay vì ghi đè | Dựng lại chỉ mục, nhãn và đối chiếu với bản theo dõi; kiểm thử Node riêng chạy trong CI |
| FooDB có thể nhận quan hệ trùng hoặc nhãn rỗng | Parser chung từ chối dữ liệu mâu thuẫn, áp dụng cho Explorer và thẻ cặp | Kiểm thử phản hồi lỗi, giới hạn tìm kiếm, trùng Food và Compound |
| Thẻ cặp FooDB chưa giữ cảnh báo thiếu liên kết | Chuyển trạng thái liên kết bị giữ lại từ API tới đúng thẻ công thức và thẻ ảnh; không biến giao rỗng thành kết luận vắng mặt | Kiểm thử service, hai loại thẻ và đối chiếu API với hiện vật nguồn |

Không thay ngưỡng nhận diện, không bổ sung synonym không có căn cứ, không điền dữ liệu thiếu bằng 0 và không tạo liên kết FDC–FooDB–T395. Mã và nguồn của từng hệ thống tiếp tục tách biệt.

## Dữ liệu USDA và kiểm tra toàn bộ bản ghi

Chỉ mục vẫn giữ nguyên nội dung nguồn đang được sản phẩm sử dụng. Dựng lại từ JSON và ZIP được phép sử dụng cho kết quả tương đương hoàn toàn với chỉ mục và danh mục nhãn đã theo dõi, gồm 424 thực phẩm và 2.043 dòng của sáu mã dinh dưỡng. Kiểm toán độc lập còn kiểm tra JSON trong ZIP khớp từng byte, dấu nguồn đúng và 22.473 trường chọn từ nguồn không có sai lệch.

Toàn nguồn có 235 mã chất dinh dưỡng; sản phẩm hiện chọn sáu mã 1003, 1004, 1005, 1008, 1089 và 1093. Tám thực phẩm có bản ghi nguồn nhưng không có dòng thuộc sáu mã. Đây là thiếu phạm vi dinh dưỡng được chọn, không phải thực phẩm không có dinh dưỡng. Hai bản ghi có cùng mô tả Peanut butter, creamy không được tự chọn một bản.

Kiểm tra resolver bao phủ tất cả 424 bản ghi. Kiểm tra tính cặp bao phủ 178.084 trường hợp có thứ tự trên 422 dạng nguồn không nhập nhằng, gồm các trường hợp cùng bản ghi phải từ chối. Từng cặp được đối chiếu tập chất chung và phép chênh lệch với oracle số học riêng từ các dòng nguồn đã kiểm toán. Phần kiểm tra cặp truyền hai bản ghi đã xác định vào helper; việc nhập nhằng trên toàn danh mục được kiểm tra riêng trước đó. Không gọi đây là 178.084 lượt trình duyệt hoặc lượt người dùng.

Snapshot có 171 lượng 0 được báo cáo và 10 lượng carbohydrate âm. Giữ nguyên tất cả số nguồn; các số âm được hiển thị với giới hạn diễn giải. Snapshot không có LOQ thực, vì vậy nhánh LOQ được kiểm tra bằng dữ liệu giả lập có đánh dấu. Không gọi những ca giả lập này là quan sát LOQ thực trong USDA.

Quy tắc LOQ dựa trên [tài liệu Foundation Foods của USDA](https://fdc.nal.usda.gov/Foundation_Foods_Documentation/), trong đó lượng bị giới hạn được lưu bằng 0 và ngưỡng được lưu riêng. Bộ tạo chỉ mục không diễn giải ngưỡng chưa biết thành bằng chứng về một lượng chính xác.

## FooDB và tính đúng của việc nối nguồn

Phạm vi kiểm tra gồm các tên trong phần mở rộng và tên nguồn của seed, API định danh, API hợp chất, parser FE, bằng chứng trên đúng thẻ và Graph Explorer. Kiểm tra toàn graph dùng một oracle độc lập từ nodes/edges đã ghim và hai thành viên Food.json/Compound.json của ZIP nguồn. Không lấy đầu ra API làm giá trị kỳ vọng cho chính API đó.

Oracle so sánh trạng thái nguồn được xuất, mã và tên thực phẩm, toàn bộ mã/tên hợp chất, hai số hỗ trợ quan hệ, số liên kết bị giữ lại và manifest. Dữ liệu kỳ vọng chỉ dùng local; gói bàn giao chỉ chứa tổng hợp, không phân phối lại danh sách quan hệ nguồn.

Một định danh đúng không bảo đảm có hợp chất được phép xuất. AVAILABLE, NO_ELIGIBLE_RELATION_UNKNOWN và UNKNOWN_OR_OUT_OF_SCOPE có ý nghĩa khác nhau và được kiểm tra riêng. Tên ngoài crosswalk hoặc dạng chuẩn bị chưa được duyệt tiếp tục từ chối so sánh. Giao hợp chất chỉ phản ánh sự hiện diện trong phần dữ liệu nguồn, không chứng minh lượng, dinh dưỡng, kỹ thuật nấu hoặc an toàn dị ứng.

## Kiểm tra giao diện và nguồn gốc phản hồi

M-01 dùng yêu cầu thật qua FE → AI local → Gemini, sau đó API định danh và hợp chất backend thật. Kết quả do model tự trả được giữ nguyên. Nếu có phản hồi không khả dụng hoặc cặp chưa nối, biên nhận giữ trạng thái đó.

Trong lượt hiện tại, model trả Zucchini, Jicama, Celery cho Cucumber; Jicama có 169 hợp chất chung và cảnh báo phần xuất có thể thiếu liên kết. Với Butter, model trả Melted coconut oil, Vegetable oil và Applesauce; cả ba chưa phân giải. Không tự bỏ từ Melted để gán định danh Coconut oil. Cặp Butter → Coconut oil/17 được kiểm tra riêng bằng phản hồi đề xuất cố định. Hai lượt model thật và lượt kiểm tra cố định được giữ tách biệt trong [biên nhận](m01-results.json) và [metadata gọi provider](provider-calls.json).

Lượt USDA dùng danh sách đề xuất cố định để thử mọi dạng tham chiếu, còn công thức, tài khoản, chỉ mục và bản build chạy thật. Bốn cặp gồm butter/coconut oil, hai dạng thịt gà, cream/coconut oil và garlic/coconut oil. Đối chiếu cả 17 dòng hiển thị, đơn vị, chiều chênh lệch, mã FDC và mã dòng nguồn, nhãn 100 g, tên bản phát hành và dấu JSON. Chạy riêng toàn bộ 10 bản ghi có lượng âm và năm ca từ chối. Thử lỗi tải bằng cách ngắt đúng chunk dữ liệu một lượt rồi bỏ chặn và thử lại; đây là fault injection được ghi rõ.

Bộ ảnh M-02 được chạy lại như hồi quy tích hợp, giữ các ca không có ứng viên, sai lựa chọn, từ chối và lỗi. Các ảnh này là bộ mô tả cũ; kết quả không đóng cổng đánh giá bộ ảnh mới đủ điều kiện 30 lớp. Thời gian ảnh đến gợi ý không được thay bằng thời gian nhận diện hoặc thời gian xuất hiện thẻ công thức.

Ở 13 lượt có gợi ý, thời gian tới ứng viên đầu tiên trong viewport là 608–2.359 ms, trung vị 753 ms; 13/13 dưới 3.000 ms. Số đo gồm xác nhận tự động, dùng detector đã làm nóng và đồng hồ đơn điệu. Giữ 13/26 ảnh không dẫn tới gợi ý ngoài nhóm thời gian có đầu ra; không gọi đây là tỷ lệ đạt của bộ đánh giá đầy đủ. Không dùng tổng thời gian chạy Jest hoặc dấu thời gian hệ thống làm benchmark vì môi trường có lần nhảy đồng hồ.

## Ảnh kiểm tra bản production local

Ảnh giữ toàn vùng trình duyệt và đánh dấu phần trọng tâm. Tài khoản, công thức và ảnh minh họa công thức là dữ liệu local tự tạo. Vùng danh sách có cuộn; ảnh nhãn 100 g được chụp sau khi đưa nhãn vào vùng nhìn thấy, các dòng và nguồn còn lại được kiểm tra bằng locator và biên nhận riêng.

![Nhãn 100 g và giới hạn công thức/khẩu phần hiện rõ trên bảng USDA](images/usda-butter-coconut.png)

![Hai dạng thịt gà có cùng cơ sở tham chiếu 100 g](images/usda-chicken-forms.png)

![Giá trị carbohydrate âm từ nguồn được giữ nguyên, đánh dấu và không tạo chênh lệch](images/usda-negative-source.png)

![Lỗi tải chunk được thông báo và có thao tác thử lại](images/usda-load-error.png)

![Đề xuất thật Cucumber và Jicama có bằng chứng đúng thẻ](images/m01-cucumber-2.png)

![Lượt kiểm tra cố định Coconut oil, API định danh/hợp chất thật hiển thị 17](images/foodb-fixed-butter-coconut.png)

Ảnh chanh đầu vào là Whole-Lemon.jpg của Evan-Amos, CC0, theo [biên nhận nguồn ảnh đã đóng băng](photo-source.json). Đây là ảnh mô tả cũ, không có thẩm định nhãn độc lập mới trong lượt này.

Các ảnh còn lại trong thư mục images gồm cream, garlic, hồ sơ Peanuts, Graph Explorer, trang nghiên cứu local và khởi tạo Cook Now. [Biên nhận Cook Now/Graph](cook-and-graph-results.json) chỉ xác nhận bắt đầu phiên, xem giao diện và hủy phiên; không ghi nhận hoàn tất phiên/XP/đăng bài ở lượt này. Việc dùng component USDA chung trong Cook Now còn có kiểm thử FE; không gọi lượt trang công thức là lượt USDA dương tính trong phiên Cook Now.

## Giới hạn và bàn giao

USDA đang tích hợp dưới dạng chỉ mục Foundation tĩnh. Không có yêu cầu tới API USDA trực tuyến trong lượt này. Tài khoản, JWT và công thức local là dữ liệu kiểm tra tự tạo, không nghiệm thu đăng nhập Keycloak. Các phản hồi giả lập chỉ dùng ở những ca UI đã ghi rõ; không dùng để chứng minh model thật đã đề xuất các cặp đó.

Không thay đổi backend, hiện vật nghiên cứu, trọng số hoặc dữ liệu nguồn trong đợt sửa FE này. Các cổng hiệu chuẩn, bộ ảnh M-02 mới, tính phù hợp khi nấu, kết quả nghiên cứu và demo ngoại tuyến toàn hệ thống cần bằng chứng riêng. Không suy từ các kiểm tra này ra bảo đảm “không có bất kỳ lỗi nào” cho toàn ChefKix.

LEAD cần đối chiếu revision FE đã push, kết quả CI và cấu hình triển khai trước khi gọi đây là nghiệm thu web. Giữ rõ phạm vi sáu chất, giới hạn source identity và cảnh báo thiếu liên kết trong bản demo và báo cáo học thuật. Nội dung lịch sử về hai lỗi USDA được dẫn tới bản cập nhật này, không xóa các ca từng thất bại.

[Lượt CI của mã sửa](https://github.com/Leroy-sketch-png/chefkix-fe/actions/runs/51375186316) và trạng thái được lưu riêng trong ci.json khi bàn giao. Hướng dẫn generator đã cập nhật tại [tài liệu FE](https://github.com/Leroy-sketch-png/chefkix-fe/blob/6fb72ccc77c5eb50b3d44b1c674919ecda4a7c5d/docs/usda-foundation-reference.md); CLI hiện nhận đường dẫn ZIP thực thay cho các tham số dấu tùy chọn cũ.

[Lịch sử các lần thử và sửa công cụ](attempts.json) giữ cả lần sai runner, fixture, thay đổi đồng hồ và cách chụp lại nhãn. Chỉ các lượt cuối thành công được dùng cho bảng kết quả; không sửa ảnh hoặc xóa kết quả bất lợi để tạo minh họa. Gói này không chứa env, token, khóa, log riêng, checkpoint, ảnh đầu vào gốc hoặc bảng quan hệ nguồn FooDB. Bản kê tệp và dấu kiểm tra nằm trong artifact-manifest.json.
