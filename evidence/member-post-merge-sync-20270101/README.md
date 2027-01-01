# MEMBER — trạng thái sau đồng bộ ngày 01/01/2027 (UTC)

Đây là bản cập nhật backlog theo code đã push, không phải nghiệm thu web sau triển khai. Các revision code và kết quả từng lệnh nằm trong [verification.json](verification.json). Thay đổi tài liệu sau đó không đổi các pin kiểm thử này.

## Code đã đồng bộ

| Repo | Revision code | Phạm vi |
| --- | --- | --- |
| FE | `a0bd2bfd504e0116f839d4ac9ae4c9b8d7c841d4` | Giữ pantry/scan handoff, authored references và bước nấu của LEAD làm mặc định. Bảng USDA gồm calo, protein, carb, chất béo, ghi thiếu theo từng phía. |
| AI | `429a771797c46c10bd83cccd3f8ff2e3e3df6b92` | Giữ cổng nghiên cứu/calibration và selectionPolicy. Thêm product mode cook_context có lọc từng thành phần của cách dùng AI. |
| Monolith | `97885e4466cacd98c2836b2ea69f15c1c0f6a92c` | Giữ reviewed identity/context resolver mới của LEAD; bàn giao packet local có hash. |
| Infrastructure | `8c550b68f6b177073a872b1c4c3f8148d11d5652` | Nhận cập nhật nghiên cứu staging của remote; không thay triển khai đang chạy. |

Popup compact được giữ sau cờ build `NEXT_PUBLIC_COOK_CONTEXT_DIALOG_ENABLED=true`, mặc định false. Nó chưa thay thế luồng pantry của LEAD trên các bản build mặc định. Không lấy ảnh demo local cũ để xác nhận UI của bản merge. Xem [thiết kế tích hợp đã pin](https://github.com/Leroy-sketch-png/chefkix-fe/blob/a0bd2bfd504e0116f839d4ac9ae4c9b8d7c841d4/docs/cook-context-merge.md).

## Đồ thị, nguồn, dị ứng và định lượng

- [Hợp đồng graph dùng chung đã pin](https://github.com/Leroy-sketch-png/chefkix-ai-service/blob/429a771797c46c10bd83cccd3f8ff2e3e3df6b92/docs/ingredient-graph-mongo.md): tập phát hành 229 nguyên liệu/284 cạnh, dữ liệu thành phần, bằng chứng theo cạnh, nguồn, terms và release được phiên bản hóa trong MongoDB. Đây là phạm vi catalog được tài liệu hóa, không phải lần đếm DB mới trong lượt merge. Không phải mọi cạnh đều có tỷ lệ/cách dùng áp dụng được cho mọi bước.
- [Phạm vi mapping reviewed](https://github.com/Leroy-sketch-png/chefkix-fe/blob/a0bd2bfd504e0116f839d4ac9ae4c9b8d7c841d4/docs/ingredient-source-resolution.md): trong 79 seed identities/59 authored pairs, 30 tên canonical được resolver FooDB chấp nhận; 52 có lựa chọn dạng FooDB đã rà; 70 có lựa chọn thực phẩm/sản phẩm USDA. Một lựa chọn nguồn không có nghĩa là tự động ghép đúng sản phẩm hoặc có đủ định lượng. Không gọi registry v1 lịch sử là phạm vi resolver hiện tại. Các số ở tài liệu được trích theo revision, không đếm lại nguồn trong lần cập nhật backlog.
- Tính lượng bằng rule ưu tiên lượng/bước công thức đã được backend đối chiếu, rồi khớp chiều, dạng, vai trò nấu, đơn vị và điều kiện của nguồn. Thiếu đầu vào thì hỏi đúng trường; thiếu nguồn thì nêu thiếu. Chỉ mode AI theo ngữ cảnh mới có amount/method ước tính, phải ghi nhãn AI và không nâng thành nguồn xác minh. FooDB compounds không chứng minh tỷ lệ thay, an toàn dị ứng hay tương đương dinh dưỡng.
- Scan và Cook Now dùng backend ingredient policy. `blocked` vẫn khóa; `unknown` không đồng nghĩa được chọn. Chỉ `manual_confirmation` ràng buộc graphRevision và qua kiểm tra lại mới dùng đường tự chọn. Xung đột, danh tính mâu thuẫn, tiếp xúc chéo chưa xác minh hoặc sai bước có thể giữ `locked`. Một hỗn hợp AI không được lấy trạng thái của tên chính để bỏ qua thành phần phụ.
- Tập 624 ứng viên là phản hồi AI cố định của 208 ca, khác tập 79 seed và catalog 229 nút. Mốc lịch sử 92 allow / 90 blocked / 442 unknown vẫn giữ nguyên. Không dùng số nhận diện tên hoặc số nguồn tham khảo để thay số ứng viên có đủ căn cứ. [Replay lịch sử](https://github.com/Leroy-sketch-png/chefkix-ai-service/blob/429a771797c46c10bd83cccd3f8ff2e3e3df6b92/ai/evidence/allergen-v2-replay/README.md) có pin riêng; các summary khác là snapshot của runner/catalog khi ghi. Lượt merge này không chạy lại 624, 89 hoặc 20 ca web.

## Kiểm tra sau merge

- TypeScript: đạt, không diagnostics.
- Chạy rộng frontend: 82 suite đạt, 1 lỗi do kỳ vọng cũ yêu cầu ẩn toàn bảng khi một phía thiếu nutrients, 1 suite bỏ qua. Giữ nguyên log lỗi trong `fe-regression.log.txt` để đối soát.
- Đổi đúng kỳ vọng theo yêu cầu mới: hiển thị số nguồn còn có, đủ bốn nhãn, phía thiếu ghi rõ thiếu, không tạo chênh lệch. Chạy lại 3 suite USDA: 21/21 đạt. Không thay các ràng buộc nguồn khác để né lỗi.
- API proxy + popup compact + biên USDA: 75 đạt, 4 bỏ qua theo test sẵn có. Không cộng gộp các lần chạy có test trùng để báo tổng độ phủ.
- AI: 376/376 đạt, gồm policy, dị ứng, graph, guidance, food roles, protected research, calibration và hai ca không cho thành phần AI vượt selectionPolicy.
- Java: 31/31 đạt; Maven build thành công cho controller/gateway/context resolver/catalog FooDB.
- Không sửa DB, không triển khai lại container, không test giao diện bằng trình duyệt trong lượt này. Kết quả code không chứng minh safety lâm sàng hoặc chất lượng nấu.

## Cổng nghiệm thu và phần tiếp theo

| Mục | Bằng chứng đã có | Phần còn phải làm |
| --- | --- | --- |
| T-03 | [Packet local](../member-gates-local-20270101/README.md): hash graph sản phẩm khớp manifest → API → Explorer. | Xác nhận image/release và đường UI nghiên cứu đúng môi trường mục tiêu; không gộp hai graph. |
| T-06 | Packet local ghi 2/2 ca HTTP abstention từ image cô lập; kiểm thử protected research/calibration sau merge đạt. | Đánh giá release được phép; không suy ra độ phủ thống kê từ fixture. |
| T-07 | Giữ cơ chế quyền/cutoff của LEAD; [báo cáo C5 của LEAD](https://github.com/Leroy-sketch-png/chefkix-ai-service/blob/429a771797c46c10bd83cccd3f8ff2e3e3df6b92/ai/evidence/c5-20261231/README.md) có ca chức năng kiểm soát riêng. | Cổng thực nghiệm/hiệu chuẩn theo protocol vẫn cần đúng artifact, quyền và phạm vi tuyên bố. Không đổi ngưỡng hoặc chạy lại cohort đã khóa. |
| T-08 | Giữ giải thích nguồn và khóa known conflict; policy unknown/manual có chủ đích. | Chạy lại 89 chuyển trạng thái và 624 ứng viên trên đúng image+Mongo revision sau merge; ghi riêng decision và selectionPolicy. Bốn danh tính mâu thuẫn trong packet cũ không được xem là đã giải quyết nhờ cho chọn unknown. |
| T-09 | Packet local ghi 65 collection không đổi và ba API nghiệp vụ bằng nhau. 41 hash tài liệu/minh chứng giữ nguyên sau commit. | Nghiệm thu cửa sổ release mới nếu tuyên bố cho release đó; packet cũ không đo Redis/telemetry. |
| T-10 / giá trị sản phẩm | Các recipe walkthrough, replay và báo cáo LEAD có pin riêng. | Clean checkout/build/run của tổ hợp merge, nguồn được phép và khảo sát/đo tác vụ theo protocol. Chưa có nghiệm thu này trong lượt sync. |
| M-02 | Giữ các số liệu ảnh/latency lịch sử và kiểm thử source/confirmation/scan handoff. | Bộ ảnh mới, nhãn độc lập, đầy đủ 30 lớp và latency cùng denominator trên release mục tiêu vẫn mở. Không lấy smoke test chuối làm 20 ca hoặc cohort mới. |

Các receipt ngày 01/01 local và báo cáo GPD của LEAD là những môi trường/image khác nhau. Báo cáo C5 của LEAD có ca dương tính kiểm soát, không biến nguồn tổng hợp thành chứng nhận thành phần sản phẩm. Đọc từng pin trước khi dùng trong luận văn. Bản note T-08 cũ được giữ nguyên để không hỏng hash; mô tả policy hiện tại ở bản cập nhật này mới áp dụng cho các commit merge nêu trên.
