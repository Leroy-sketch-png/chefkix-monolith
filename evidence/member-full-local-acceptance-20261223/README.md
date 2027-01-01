# Nghiệm thu local ChefKix, FooDB và USDA FoodData Central

> Cập nhật sau lượt nghiệm thu này: hai lỗi biên USDA đã được sửa và nhãn 100 g đã được bổ sung, cùng kiểm tra mở rộng toàn bộ bản ghi nguồn đang dùng. Xem [báo cáo khắc phục và kiểm tra lại](../member-usda-foodb-integration-fix-20261223/README.md) và [mã FE đã push](https://github.com/Leroy-sketch-png/chefkix-fe/commit/6fb72ccc77c5eb50b3d44b1c674919ecda4a7c5d). Nội dung dưới đây giữ nguyên kết quả lịch sử trước khi sửa; không dùng hai ca thất bại cũ làm trạng thái của bản FE mới.

Ngày thực hiện 23/12/2026. Người thực hiện MEMBER với công cụ tự động. Trạng thái **đạt các luồng đã quan sát trong phạm vi ghi dưới đây, còn điều kiện mở, chưa nghiệm thu hoàn tất toàn hệ thống**.

## Kết luận để LEAD quyết định

- Dựng và chạy lại từ ba checkout sạch. Các bộ kiểm thử sẵn có ghi 4.142 ca đạt, 62 ca bỏ qua, không có ca thất bại. Sáu kiểm tra biên USDA bổ sung, chạy riêng sau đó, ghi bốn đạt và hai thất bại.
- M-01 có hai lượt gọi Gemini thật qua proxy AI của FE hiện tại. Cucumber → Jicama hiển thị 169 hợp chất chung, Butter → Coconut oil hiển thị 17 trên chính thẻ đề xuất. Bốn lựa chọn chưa phân giải không được gán bằng chứng. Kiểm tra API cho toàn bộ 335 ánh xạ bổ sung đạt.
- M-02 chạy toàn bộ hai bộ ảnh mô tả đã đóng băng, tổng cộng 26 ảnh, thêm một lượt với hồ sơ Peanuts. Có 13 ảnh đưa tới gợi ý hiển thị, 9 ảnh không có ứng viên đủ điều kiện trên giao diện, 4 ảnh có lựa chọn sai hoặc ngoài phạm vi. Lượt Peanuts từ chối gợi ý vì thiếu bằng chứng. Không có lỗi hoặc timeout ở lượt bộ ảnh cuối.
- USDA tích hợp bằng chỉ mục tĩnh từ bản Foundation đã ghim. Toàn bộ 424 thực phẩm, 2.043 dòng dinh dưỡng đã chọn và 22.473 trường được đối chiếu đều khớp nguồn. Bốn cặp so sánh trên trình duyệt khớp 17 dòng được kiểm tra; năm trường hợp cần từ chối đều không tạo bảng so sánh.
- Cook Now tạo phiên thật, khôi phục sau tải lại trang và lưu bước 1 hoàn thành, bước hiện tại 2, thành công. Kết thúc lượt thử bằng hủy phiên local. Chưa kiểm tra hoàn tất phiên, XP hoặc đăng bài.
- Còn hai lỗi biên USDA và một thiếu sót trình bày cơ sở 100 g. M-02 chưa đáp ứng việc đánh giá bộ ảnh mới đủ điều kiện theo giao thức 30 lớp. Các điều kiện hiệu chuẩn và phát hành còn mở.

## Phiên bản và phạm vi chạy

| Thành phần | Phiên bản nguồn đã chạy |
| --- | --- |
| Monolith | `b143276d7638ea56d9d503db24b212017fc489d6` |
| Frontend | `d920581a9b816b1d4b117dffa1dafec0ec22a4f2` |
| AI service | `d217fe897be88edb6e5767b42d84d62efb656fc3` |

JAR Maven, FE standalone production và dịch vụ AI được chạy từ các worktree tách biệt. Kiểm thử biên bổ sung là tệp chưa theo dõi, được thêm sau bộ Jest cơ sở; không sửa mã sản phẩm hoặc đưa tệp thất bại vào bộ kiểm thử mặc định. Các bản làm việc đang có của người dùng được giữ nguyên. [Biên nhận phiên bản và kiểm thử](test-summary.json) ghi build ID, dấu JAR và dấu các đầu vào liên quan.

MongoDB và Redis là tiến trình tạm trên loopback. Tài khoản, JWT và sáu công thức local là dữ liệu tự tạo. JWT được backend kiểm tra với bộ khóa local của công cụ; việc này không nghiệm thu đăng nhập Keycloak, refresh token hoặc chính sách tài khoản triển khai. FE gọi backend qua bộ định tuyến local áp dụng phân chia đường dẫn của Caddy staging. Bộ định tuyến chuyển nguyên yêu cầu và phản hồi, không tạo dữ liệu trả về. Các đường AI/photo vẫn đi qua route thực của FE.

Khóa Gemini có sẵn trong env được nạp vào bộ nhớ. Hai lượt M-01 có gọi nhà cung cấp bên ngoài, phần USDA và bộ ảnh M-02 không cần model sinh đề xuất. Kafka và các dịch vụ phụ trợ như lưu trữ ảnh, email không được cấp đầy đủ trong môi trường này. Không dùng kết quả để nghiệm thu luồng bất đồng bộ hoặc toàn bộ mạng xã hội ChefKix. Không triển khai hay kiểm tra lại staging trong đợt này.

## Bộ kiểm thử và bản dựng

| Bộ kiểm tra | Tổng ca | Đạt | Bỏ qua | Thất bại hoặc lỗi |
| --- | ---: | ---: | ---: | ---: |
| Maven reactor `verify`, 146 bộ Surefire | 1.063 | 1.043 | 20 | 0 |
| Frontend Jest, 354 bộ | 2.070 | 2.049 | 21 | 0 |
| AI pytest | 1.071 | 1.050 | 21 | 0 |
| USDA, kiểm tra biên bổ sung chạy riêng | 6 | 4 | 0 | 2 |

FE cài dependency bằng `npm ci --offline --ignore-scripts`, kiểm tra TypeScript và production build đều thành công. Maven chạy `verify` bằng kho dependency local. AI chạy toàn bộ pytest với dotenv bị vô hiệu hóa. Các ca bỏ qua không được tính là đã thực thi. Thành công của các bộ cơ sở không phủ nhận hai lỗi mới tìm thấy. Không dùng thời gian chạy toàn bộ Jest làm benchmark vì đồng hồ hệ thống đã có bước nhảy trong phiên.

## M-01 và ánh xạ FooDB

Luồng thực đã đi qua trang công thức → chọn thay nguyên liệu → proxy AI FE → AI local → Gemini → danh sách lựa chọn → API định danh và API hợp chất monolith → bằng chứng trên đúng thẻ. Không thay phản hồi đề xuất trong hai lượt này. Không ép model chọn lại ứng viên để tạo kết quả dương tính.

| Nguyên liệu | Lựa chọn do model trả về | Kết quả kiểm tra thẻ |
| --- | --- | --- |
| Cucumber | Jicama | Hai định danh nguồn khớp, 169 hợp chất chung khớp phép giao từ API và đúng manifest |
| Cucumber | Zucchini, Celery | Chưa phân giải chính xác, không thực hiện so sánh hợp chất |
| Butter | Coconut oil | Hai định danh nguồn khớp, 17 hợp chất chung khớp phép giao từ API và đúng manifest |
| Butter | Vegetable oil, Applesauce | Chưa phân giải chính xác, không thực hiện so sánh hợp chất |

Toàn bộ 335 tên trong phần mở rộng được gửi qua API theo lô và đối chiếu trạng thái, mã nội bộ FooDB và mã công khai của từng ứng viên. Kết quả 335/335 đúng. Đây là kiểm tra tên nguồn chính xác trong danh sách đã duyệt; không phải tỷ lệ bao phủ mọi tên nguyên liệu mà người dùng có thể nhập. [Biên nhận M-01](m01-results.json) và [biên nhận ánh xạ](identity-runtime.json).

![Cucumber và Jicama trên chính thẻ đề xuất thật](images/m01-cucumber-2.png)

![Butter và Coconut oil trên chính thẻ đề xuất thật](images/m01-butter-1.png)

Ảnh chụp toàn vùng trình duyệt, có khung đỏ ở phần trọng tâm. Tài khoản và công thức là fixture local. Sự hiện diện hợp chất không chứng minh lượng, mùi vị, dinh dưỡng, phù hợp kỹ thuật nấu hoặc an toàn dị ứng.

## M-02, từ ảnh đến gợi ý nhìn thấy

Luồng thực đã đi qua tải ảnh → proxy nhận diện FE → YOLO local → người dùng xác nhận bằng thao tác tự động → API Graph → thẻ gợi ý trong vùng nhìn thấy. Tìm công thức theo nguyên liệu và tìm công thức từ ảnh món ăn là luồng riêng. CLIP không tham gia và không chặn luồng này. Không suy ra HGAT đã hoạt động từ kết quả của Graph.

Hai manifest cũ gồm 14 và 12 ảnh. Công cụ kiểm tra dấu manifest, dấu từng ảnh và checkpoint trước khi chạy. Không dùng ảnh riêng tư, không điều chỉnh ngưỡng, không sửa nhãn để cứu một ca, không nhập tay hoặc sửa tên trong bộ ảnh này. Xác nhận chỉ được tự động thực hiện khi lựa chọn phù hợp nhãn hiện diện trong manifest. Đây là chạy lại bộ ảnh mô tả đã có, không phải thu thập bộ ảnh mới.

| Kết quả | Số lượt |
| --- | ---: |
| Có gợi ý nhìn thấy | 13/26 ảnh |
| Không có ứng viên đủ điều kiện trên giao diện | 9/26 ảnh |
| Lựa chọn sai hoặc ngoài phạm vi của ca | 4/26 ảnh |
| Lỗi dịch vụ hoặc timeout ở lượt cuối | 0/26 ảnh |
| Hồ sơ Peanuts, từ chối vì thiếu bằng chứng | 1 lượt riêng |

Độ trễ bắt đầu ngay trước thao tác gửi ảnh và kết thúc khi ứng viên đầu tiên thật sự được quan sát trong viewport, có kiểm tra phần tử không bị che tại điểm đo. Số đo gồm các thao tác xác nhận và bấm tìm gợi ý do công cụ thực hiện; không phải thời gian người thật thao tác. Công cụ lưu mốc nhận diện, xác nhận, gọi Graph, DOM và viewport riêng. Mốc hiệu chỉnh trừ thời gian thao tác chỉ là ước lượng, không thay số đo tổng.

Ở 13 lượt có gợi ý, trung vị đến viewport là **899 ms**, nhỏ nhất **759 ms**, lớn nhất **2.238 ms**, cả 13 dưới 3.000 ms. Phân vị 95 theo nearest-rank là 2.238 ms với cỡ mẫu nhỏ này. 13/26 là tỷ lệ ảnh dẫn tới gợi ý trong bộ ca hỗn hợp này, không phải recall nhận diện hoặc độ chính xác thay thế. Các ca không có gợi ý không được bỏ khỏi mẫu số và không được coi là đạt mục tiêu đầu ra dương tính. Đây là một lượt trên một máy local đã nạp và làm nóng detector, không chứng minh độ trễ production hoặc bảo đảm dưới 3 giây cho mọi lượt.

Sau khi dừng đồng hồ gợi ý, công cụ mở bằng chứng của cả 21 thẻ trong 13 lượt thành công. Có 11 thẻ có bằng chứng FooDB, 10 thẻ chưa phân giải và không cho so sánh. Ví dụ Lemon → Lime có 192, Chicken → Tofu có 170, Chicken → Turkey có 173, Potato → Sweet potato có 199 hợp chất chung trong phần xuất. Các con số là số lần quan sát thẻ, có lặp cặp qua các ảnh. Chưa chứng minh khả năng thay thế hoặc an toàn của các lựa chọn.

![Xác nhận nhận diện trước khi tìm Graph](images/lemon-confirmation.png)

![Gợi ý Graph và trạng thái ánh xạ từng cặp](images/lemon-empty.png)

![Hồ sơ Peanuts khiến hệ thống giữ lại gợi ý khi thiếu bằng chứng](images/lemon-peanuts.png)

[Tất cả 27 lượt, dấu ảnh và mốc thời gian](m02-cohort.json). [Bảng từng ca dễ đọc](m02-cases.md).

## USDA FoodData Central

Theo yêu cầu hiện tại, đã kiểm tra trực tiếp bản nguồn Foundation được theo dõi trong repository và bản tích hợp FE hiện có. Phạm vi này rộng hơn hướng dẫn M-03 chỉ đọc tài liệu trong backlog cũ. Không tạo liên kết mới giữa FDC, FooDB hoặc T395, không triển khai dữ liệu mới. Tên và mã của từng nguồn giữ riêng.

Sản phẩm đọc chỉ mục tĩnh, không gửi yêu cầu tới API USDA trực tuyến và không dùng khóa USDA trong lượt này. Không có căn cứ gọi đây là nghiệm thu kết nối FDC API trực tiếp.

### Tính đúng của chỉ mục

| Kiểm tra toàn bộ bản đã ghim | Kết quả |
| --- | --- |
| SHA của ZIP và JSON so với metadata FE | Khớp |
| JSON trong ZIP so với JSON đã theo dõi | Khớp từng byte |
| Thực phẩm nguồn, chỉ mục và danh mục nhãn | 424, không trùng mã nguồn, danh mục khớp |
| Dòng dinh dưỡng trong toàn nguồn | 22.138 dòng, 235 mã chất dinh dưỡng |
| Phần sản phẩm chọn | 2.043 dòng thuộc 6 mã, 22.473 trường đã đối chiếu, 0 sai lệch |
| Giá trị 0 có báo cáo trong phần được chọn | 171 dòng, giữ khác với thiếu giá trị |
| Bản ghi không có chất nào trong 6 mã được chọn | 8/424 |
| Giá trị LOQ trong bản nguồn hiện tại | Không tìm thấy, không thể coi dữ liệu thật này là kiểm thử nhánh LOQ |

Sáu mã đang dùng là protein, chất béo, carbohydrate, năng lượng, sắt và natri. Đối chiếu gồm amount, unit, mã chất, mã dòng nguồn, dataPoints, min, max, median, derivation và limitOfQuantification; đối chiếu thêm mô tả thực phẩm. Không bổ sung 0 khi thiếu, không quy đổi đơn vị, không suy ra dinh dưỡng cho khẩu phần công thức. [Biên nhận kiểm toán nguồn](usda-source-audit.json).

### So sánh trên trình duyệt

Để cố định đầu vào cho kiểm tra hiển thị USDA, một lượt riêng dùng danh sách đề xuất Coconut oil cố định. API công thức và tài khoản chạy thật, FE dùng chỉ mục USDA của production build thật. Người thử chọn rõ từng dạng tham chiếu. Những cặp sau là kiểm tra bảng tham chiếu, không phải bằng chứng model đề xuất chúng hoặc chúng phù hợp để thay nhau.

| Hai dạng USDA được chọn | Số dòng chung đã đối chiếu trên UI |
| --- | ---: |
| Butter, stick, unsalted ↔ Oil, coconut | 3 |
| Chicken, breast, boneless, skinless, raw ↔ Chicken, thigh, boneless, skinless, raw | 5 |
| Cream, heavy ↔ Oil, coconut | 5 |
| Garlic, raw ↔ Oil, coconut | 4 |

Cả 17 dòng khớp hai lượng, đơn vị, dấu và giá trị chênh lệch candidate − source. Mở Source details kiểm tra mã FDC và mã dòng chất dinh dưỡng. Ví dụ protein ức gà 22,5 g và đùi gà 18,6 g có chênh lệch −3,9 trên cùng cơ sở nguồn 100 g.

Năm ca không tạo bảng so sánh đúng như yêu cầu gồm tên chung Butter, tên không tồn tại, cùng một bản ghi, mô tả Peanut butter, creamy không duy nhất và cặp Cream, heavy ↔ Oil, olive, extra virgin không có chất chung trong sáu mã đã chọn. Trường hợp olive oil có bản ghi thật nhưng chỉ mục không có dòng thuộc sáu mã; không được diễn giải là dầu ô liu không có dinh dưỡng.

Lượt tự động riêng trên công thức có tên USDA chính xác cho cặp thịt gà cũng hiển thị đúng. Hai công thức dùng Garlic chung, có và không có lượng, đều giữ lựa chọn thủ công ở trang công thức. Chỉ số lượng “2 cloves” tại vị trí này chưa đủ điều kiện suy ra dạng sống; ngữ cảnh bước chuẩn bị không được component trang công thức truyền vào.

![Bảng USDA giữ lượng, trạng thái zero và chênh lệch của từng chất](images/usda-butter-coconut.png)

![So sánh hai dạng thịt gà trong USDA](images/usda-chicken-forms.png)

[Biên nhận bốn cặp và năm ca từ chối](usda-browser.json). Ảnh của cả bốn cặp nằm trong thư mục images.

### Các phát hiện còn mở

| Phát hiện | Bằng chứng và phạm vi | Điều kiện sửa và kiểm tra lại |
| --- | --- | --- |
| Chênh lệch chính xác được tính từ giá trị dưới ngưỡng định lượng | Fixture nguồn có amount 0 và LOQ 0,2 g hiển thị `< 0.2 g`, nhưng UI vẫn ghi chênh lệch +1 khi ứng viên có 1 g. Kiểm tra mới thất bại. Bản nguồn đã ghim hiện không có LOQ, nên chưa có bằng chứng dữ liệu đang dùng bị tính sai vì lỗi này. | Khi một vế bị kiểm duyệt theo LOQ, ẩn chênh lệch chính xác hoặc biểu diễn giới hạn có căn cứ; thêm kiểm tra cả hai chiều. |
| Giá trị không hữu hạn được phân loại là reported | Fixture Infinity trả reported thay vì unknown. Kiểm tra mới thất bại. JSON đang dùng không chứa Infinity; đây là lỗ hổng kiểm tra đầu vào của helper. | Dùng điều kiện finite cho lượng và phép trừ, kiểm tra Infinity, −Infinity và NaN. |
| Bảng hợp lệ thiếu nhãn cơ sở 100 g | Cả bốn bảng và vùng bao trực tiếp không có dòng 100 g hiển thị. Thông báo khi không thể so sánh có nhắc cơ sở này, nhưng biến mất khi bảng hợp lệ xuất hiện. | Hiển thị rõ “trên 100 g thực phẩm tham chiếu” ở bảng và giải thích không phải lượng dinh dưỡng cho khẩu phần công thức. |

Mã liên quan là `src/components/recipe/USDAFoundationInlineDifference.tsx` phần PairRows/formatDelta và `src/lib/usda-foundation.ts` phần nutrientDisplayState/formatFoundationAmount trong FE đã ghim. [Kết quả sáu kiểm tra biên](usda-boundary-results.json). [Tệp tái hiện](tools/usda-acceptance-boundaries.test.tsx.txt) được lưu dạng văn bản để không tự động làm thất bại CI của repository báo cáo. Chưa sửa mã sản phẩm trong đợt nghiệm thu này.

## Graph Explorer, bằng chứng nghiên cứu và tính chỉ đọc

Graph Explorer local hiển thị Lemon/Lime có 192 hợp chất chung, đồng thời cảnh báo xuất dữ liệu có thể thiếu liên kết. Trang nghiên cứu local được bật có chủ đích, hiển thị cặp được duyệt Butter/Coconut oil với đúng hai manifest, 17 hợp chất và 106 quan sát huấn luyện có hướng của T395. Đây là số quan sát huấn luyện, không phải kết quả đánh giá mô hình. Cặp ngoài danh sách được duyệt bị từ chối; mã nguồn không xác định trả 503 UNAVAILABLE, không có bằng chứng.

![Graph Explorer có cảnh báo giới hạn độ đầy đủ](images/m03-foodb-compare.png)

![Hai nguồn trên trang nghiên cứu local, giữ riêng định danh và giới hạn](images/m03-research-pair.png)

Trong cửa sổ kiểm tra chỉ đọc riêng, phản hồi gợi ý được băm trước và trong lượt đọc, không đổi. Sáu đường Graph/Explorer/gợi ý được đọc trước, trong và sau, đều 200 và không đổi. T395 trả dấu được máy chủ tính lại với trạng thái VERIFIED, trùng manifest và nguồn hiển thị trong lượt trình duyệt. FooDB API trả đúng dấu nguồn đã ghim, khớp phần hiển thị; không suy ra việc máy chủ băm lại mọi tệp FooDB ở mỗi yêu cầu.

Mongo theo dõi 60 collection, 25 lệnh đọc được ghi, không ghi nhận ghi dữ liệu hoặc lệnh chưa phân loại; trạng thái các collection không đổi. Redis giữ nguyên tập khóa và giá trị, không có lệnh ghi trong delta đã xét. Đối chứng chủ động insert/remove Mongo và set/delete Redis được phát hiện sau cửa sổ quan sát. Các kiểm tra đạt chỉ cho cửa sổ đọc này, không khẳng định toàn ứng dụng không ghi dữ liệu. Lượt Cook Now và lượt xem công thức có thay đổi nghiệp vụ phù hợp và được tách khỏi kiểm tra này. [Biên nhận API, nguồn và kiểm tra chỉ đọc](runtime-read-audit.json).

## Cook Now

Luồng đã quan sát là công thức Banana Bread tự tạo → Start Cooking → phiên in_progress → tải lại trang → Continue Cooking → Next Step → backend lưu currentStep 2 và completedSteps chứa 1. Giao diện hiển thị 50% và STEP 2 OF 2. Sau đó API hủy phiên trả 200.

![Cook Now khôi phục phiên và lưu tiến độ bước 2](images/cook-progress.png)

[Biên nhận Cook Now](cook-browser.json). Chưa thực hiện bước Finish, đánh giá món, XP, đăng bài hoặc recovery simulation. Luồng dùng đồ đã quét để thay nguyên liệu trong phiên Cook Now là đường tích hợp riêng do LEAD phụ trách; không dùng lượt này để đóng đường đó. Kiểm tra xác nhận, thêm và xóa nguyên liệu ở scan trong [biên bản web trước](https://github.com/Leroy-sketch-png/chefkix-monolith/blob/b143276d7638ea56d9d503db24b212017fc489d6/evidence/MEMBER-nghiem-thu-web-va-ban-giao-LEAD-20261222.md) vẫn là bằng chứng lịch sử, chưa chạy lại đầy đủ chuỗi xóa/thêm ở local lần này.

## Điều kiện còn lại và người phụ trách

| Hạng mục | Trạng thái sau lượt này | Việc tiếp tục |
| --- | --- | --- |
| M-01 cùng thẻ, local hiện tại | Đạt trong hai lượt model thật và phạm vi ánh xạ đã đối chiếu | MEMBER/DevOps kiểm tra lại trên web khi provider khả dụng nếu cần đóng cổng triển khai |
| M-02 luồng tích hợp | Có bằng chứng bộ ảnh thật và gợi ý trong viewport | MEMBER giữ toàn bộ ca không có đầu ra, cải thiện lỗi nhận diện theo quy trình đã duyệt |
| M-02 đánh giá 30 lớp và độ trễ ký duyệt | Còn mở | MEMBER hoàn thiện nguồn ảnh, nhãn, khử trùng, freeze và đủ mẫu theo giao thức; LEAD quyết định thiếu hụt hoặc phạm vi dừng. Bộ 26 ảnh cũ không thay bộ mới. |
| USDA chỉ mục và bảng hữu hạn | Đạt trong bản đã ghim và các ca ghi nhận | MEMBER/LEAD sửa hai lỗi biên, thêm nhãn 100 g và chạy lại các kiểm tra liên quan |
| T-03 | Có bằng chứng local hash phục vụ khớp nguồn và UI | Giữ giới hạn cặp và cấu hình local; không suy ra tất cả deployment |
| T-06/T-07 | Chưa nghiệm thu runtime các trạng thái calibration | LEAD chốt hiện vật/quy trình; MEMBER kiểm tra vacuous, supported cutoff, uninformative và thiếu calibration |
| T-08 | Có từ chối Peanuts và hồ sơ thiếu ở Graph/API | Còn thiếu ca declared-group gắn đúng bản ghi theo tiêu chí; không coi từ chối chung là kiểm chứng an toàn dị ứng |
| T-09 | Đạt kiểm tra chỉ đọc trong cửa sổ và sáu đường nêu trên | Không mở rộng kết luận sang mọi luồng, mọi cờ cấu hình hoặc môi trường |
| T-10 | Chưa đóng gói và tái tạo demo ngoại tuyến từ đầu vào có trong checkout sạch | MEMBER ghi dependency/đầu vào được phép và chạy gói độc lập; cache dependency và ảnh ở bản local cũ vẫn là điều kiện ngoài checkout |
| T-11 | Đã kiểm tra gói báo cáo cụ thể, không xuất env/token/log riêng/weight | LEAD rà phạm vi chia sẻ của gói demo và nguồn khác; không tự mở rộng quyền phát hành |
| HGAT và CLIP | Không nghiệm thu trong lượt này | LEAD giữ trách nhiệm khoảng trống endpoint/hiện vật; MEMBER không xây lại CLIP để đóng M-02 |

M-03 rà tài liệu FDC trước đây không tự trở thành nghiệm thu mọi quan hệ nguồn. Lượt này bổ sung kiểm toán bản Foundation và consumer đang có theo yêu cầu người dùng, không chứng minh fusion nghiên cứu hoặc dinh dưỡng đầy đủ của ChefKix.

## Tái hiện, lần thử và bàn giao

Các lệnh chính đã dùng là Maven `verify`, TypeScript `--noEmit`, Jest `--runInBand --ci`, production build và `python -m pytest -q`. Phiên bản nguồn, kết quả và dấu các biên nhận có trong `test-summary.json` và `artifact-manifest.json`. Công cụ kiểm toán USDA độc lập tại [tools/audit-usda-source.py](tools/audit-usda-source.py) nhận thư mục chứa hai repository và thư mục xuất kết quả.

Bộ ảnh chạy bằng công cụ `tools/member_m02_full_app_browser.cjs`, loader manifest, viewport probe và pair-evidence probe hiện có, với bộ định tuyến local nêu trên và bỏ các phản hồi giả lập API nghiệp vụ. Đầu vào ảnh được lấy từ bản local đã lưu của hai manifest; không đưa ảnh gốc hoặc checkpoint vào gói này. Đây chưa phải bản demo tự đủ đầu vào T-10. Các công cụ orchestration phụ thuộc đường dẫn/khóa local vẫn ở máy người dùng; không đưa vào báo cáo công khai.

Giữ lịch sử lỗi công cụ trong [biên nhận các lần thử](attempts.json). Lần đầu bộ ảnh đã nhìn thấy thẻ nhưng probe bằng chứng thiếu đường dẫn module nên phân loại 13 ca là lỗi; sửa đường dẫn rồi chạy lại toàn bộ 27 lượt, tất cả kết quả cuối được giữ trong m02-cohort.json. USDA từng chọn sai role cho ô datalist và từng chờ bảng cho olive oil không có chất chung; đổi locator theo label và sửa oracle theo nguồn, không thay sản phẩm để tạo kết quả đạt. Cook Now từng dùng accessible name chính xác nhưng nút còn có nhãn phím Enter; đổi locator, lượt cuối có phản hồi và tiến độ backend xác nhận. Các lần khởi động sửa xung đột index Mongo và cấu hình ingress/secret/feature flag là lỗi thiết lập nghiệm thu, không được tính là lỗi sản phẩm.

Gói này chứa tổng hợp máy đọc được, tệp tái hiện lỗi biên và ảnh toàn vùng trình duyệt có khung trọng tâm. Không chứa env, khóa API, JWT, log có thông tin đăng nhập, ảnh riêng tư hay trọng số mô hình. FooDB giữ [biên bản nguồn và quyền sử dụng hiện có](https://github.com/Leroy-sketch-png/chefkix-monolith/blob/b143276d7638ea56d9d503db24b212017fc489d6/evidence/member-foodb-source-20261114/README.md). Không thay đổi code sản phẩm hoặc staging khi tạo báo cáo này.
