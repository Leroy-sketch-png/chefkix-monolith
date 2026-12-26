# Bổ sung nguồn cho các cặp thay thế đã quan sát

## Phạm vi

Đề xuất thêm nguồn theo đúng chiều cho tám quan hệ có sẵn. Bản sửa không cập nhật đồ thị, tỉ lệ, mô hình hoặc chính sách dị ứng. Nguồn chỉ gắn khi bản ghi nguyên liệu và quan hệ khớp các trường đã đối chiếu. Sửa ngữ cảnh, tỉ lệ hoặc danh tính sẽ làm nguồn ngừng áp dụng.

| Cặp | Phạm vi nguồn |
| --- | --- |
| Tỏi → hành tím | [Foodbook](https://sshomestead.org/wp-content/uploads/Chapter2_1_10.pdf#page=96) mô tả hành tím nấu thay tỏi và cách xào nhẹ. |
| Gừng → riềng | [Rainbow Plant Life](https://rainbowplantlife.com/thai-butternut-squash-chickpea-curry/) nêu lựa chọn trong một món cà ri kiểu Thái. Hương vị có thể khác. |
| Chanh → giấm gạo | [Wholehearted Eats](https://www.wholeheartedeats.com/lemon-juice-substitutes/) nói về nước chanh. Chưa xác minh chanh nguyên quả. |
| Hành tây → tỏi tây | [Good Food](https://www.bbcgoodfood.com/howto/guide/common-ingredient-substitutions) nêu tỏi tây thay hành tây. Chưa kiểm tra món súp cụ thể. |
| Nấm → cà tím | [Nigel Slater](https://www.theguardian.com/lifeandstyle/2013/jan/19/nigel-slater-spiced-mushrooms-naan) nêu lựa chọn cho món cà ri nấm ăn với naan. |
| Cá hồi → cá hồi Bắc Cực | [Sourcing Seafood](https://extension.rwfm.tamu.edu/wp-content/uploads/sites/8/2013/09/Sourcing-Seafood-A-Professionals-Guide-to-Procuring-Ocean-friendly-Fish-and-Shellfish.pdf#page=19) đề cập lựa chọn này, gồm trường hợp xông khói. |
| Cải bó xôi → cải cầu vồng | [The Kitchn](https://www.thekitchn.com/chicken-piccata-orzo-recipe-23675623) nêu lựa chọn trong một công thức orzo. |
| Đậu phụ → paneer | [The Flexitarian](https://theflexitarian.co.uk/recipe-items/matar-paneer-with-tofu/) nêu lựa chọn trong món cà ri. Paneer chứa sữa. |

Các nguồn chưa xác nhận tỉ lệ của đồ thị hoặc độ phù hợp với món trong ảnh. Gợi ý vẫn phải qua bộ lọc dị ứng và chế độ ăn. [Kết quả thử nấu về gừng và riềng](https://www.americastestkitchen.com/how-tos/11919-substitute-ginger-for-galangal-but-not-vice-versa) lưu ý khác biệt hương vị và không khuyến nghị thay gừng bằng riềng trong các món đã thử. Ví dụ cà ri nêu trên không xác nhận mọi món Thái.

## Đối chiếu

Ảnh chụp [trường công khai](../../../culinary/src/test/resources/m02/observed-ingredients-extended-20261226.json) được dùng trong kiểm thử. Chạy `python capture.py <đường-dẫn-mới>` để lấy bản chụp khác. Bản chụp không xác nhận phiên bản đang triển khai.

Chạy `python verify.py` để kiểm tra commit hiện tại bằng Maven trong container không có mạng. [Biên nhận](maven-test-receipt.json) ghi 21 ca đạt, gồm kiểm tra ràng buộc nguồn, thay đổi dữ liệu và giữ lại gợi ý khi có ràng buộc dị ứng hoặc chế độ ăn.

Nếu dữ liệu và điều kiện hiển thị giữ nguyên, các đề xuất #68, #69 và thay đổi này dự kiến đưa số ứng viên có nguồn từ 33/41 lên 41/41 trong mẫu đã quan sát. Đây là phép tính trên bản chụp, chưa phải kết quả web sau triển khai. M-02 vẫn cần kiểm tra luồng ảnh, nguồn thực sự hiển thị, dị ứng, bỏ xác nhận, độ trễ và bộ ảnh mới được rà soát độc lập.
