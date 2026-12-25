package com.chefkix.culinary.features.knowledge.service;

import com.chefkix.culinary.features.knowledge.dto.PhotoSubstitutionResponse.ContextSource;
import com.chefkix.culinary.features.knowledge.entity.KnowledgeIngredient;

import java.util.List;
import java.util.Objects;

/** Read-only, narrowly bound source notes for an existing graph relation. */
final class PhotoSubstitutionContextSources {
    private PhotoSubstitutionContextSources() {}

    static List<ContextSource> forRelation(KnowledgeIngredient source, KnowledgeIngredient.Substitution edge) {
        if (source == null || edge == null || source.getSubstitutions() == null
                || edge.getAlternative() == null
                || source.getSubstitutions().stream().noneMatch(item -> item == edge)
                || (edge.getCulinaryUses() != null && !edge.getCulinaryUses().isEmpty())
                || edge.getTechniqueEvidence() != null) return List.of();
        long matches = source.getSubstitutions().stream().filter(Objects::nonNull)
                .filter(item -> item.getAlternative() != null
                        && edge.getAlternative().equalsIgnoreCase(item.getAlternative().trim())).count();
        if (matches != 1) return List.of();

        // A source about juice, zest or one recipe cannot establish a generic whole-ingredient
        // relation. Keep such edges without pair evidence until the form and use are represented.
        var catalogReferences = MemberPhotoGraphCatalog.references(source, edge);
        if (!catalogReferences.isEmpty()) return catalogReferences;

        var additionalReferences = legacyPairReferences(source, edge);
        if (!additionalReferences.isEmpty()) return additionalReferences;

        if (matchesTomato(source, edge)) {
            return List.of(new ContextSource("RECIPE_EXAMPLE", "Colorado State University Extension — How to Use Tomatoes",
                    "https://extension.colostate.edu/resource/how-to-use-tomatoes/",
                    "The source suggests fresh or canned tomatoes for soup and notes their texture differs. It does not validate a 1:1 swap in this dish.",
                    "Nguồn gợi ý cà chua tươi hoặc đóng hộp cho súp và lưu ý kết cấu khác nhau. Nguồn chưa xác nhận tỉ lệ 1:1 cho món này."));
        }

        if (matchesRice(source, edge)) {
            if ("cauliflower rice".equals(edge.getAlternative())) {
                return List.of(new ContextSource("RECIPE_EXAMPLE", "Oregon State University Extension — Sautéed Cauliflower Rice",
                        "https://extension.oregonstate.edu/imported-publication/sauteed-cauliflower-rice",
                        "The recipe uses grated cauliflower as a rice alternative for sides and stir-fries. The graph ratio and the scanned dish are unverified.",
                        "Công thức dùng súp lơ nghiền làm lựa chọn thay cơm cho món ăn kèm và món xào. Tỉ lệ graph và món trong ảnh chưa được xác minh."));
            }
            return List.of(new ContextSource("SUBSTITUTION_GUIDE", "Harvard T.H. Chan School of Public Health — Quinoa",
                    "https://nutritionsource.hsph.harvard.edu/food-features/quinoa/",
                    "The guide suggests quinoa in place of rice in stir-fries and sushi. The graph ratio and suitability for this dish are unverified.",
                    "Hướng dẫn gợi ý dùng quinoa thay gạo trong món xào và sushi. Tỉ lệ graph và mức phù hợp với món này chưa được xác minh."));
        }

        if (matchesChicken(source, edge)) {
            if ("tofu".equals(edge.getAlternative())) {
                return List.of(new ContextSource("RECIPE_EXAMPLE", "MIT Dining — Chicken Cutlets + Tofu",
                        "https://dh.mit.edu/recipes/868/",
                        "This example serves sautéed tofu in place of chicken cutlets using separate preparation. The scanned dish and graph ratio are unverified.",
                        "Ví dụ dùng đậu phụ áp chảo thay phần gà với cách chế biến riêng. Món trong ảnh và tỉ lệ graph chưa được xác minh."));
            }
            return List.of(new ContextSource("RECIPE_EXAMPLE", "U.S. Department of Veterans Affairs — Rosemary Chicken Salad Sandwiches",
                    "https://www.nutrition.va.gov/NUTRITION/docs/Recipes/MainDishes/Rosemary-Chicken-Salad-Sandwiches2020.pdf",
                    "This sandwich recipe allows leftover turkey in place of cooked chicken. The scanned dish and graph ratio are unverified.",
                    "Công thức sandwich cho phép dùng gà tây còn lại thay gà chín. Món trong ảnh và tỉ lệ graph chưa được xác minh."));
        }
        if (!"garlic".equals(source.getCanonicalName())
                || !"Garlic".equals(source.getName()) || source.getSubstitutions() == null
                || !"produce".equals(source.getCategory())
                || !List.of("cloves", "heads", "tsp minced").equals(source.getCommonUnits())
                || !List.of().equals(source.getAllergenFlags()) || !Boolean.TRUE.equals(source.getIsCommon())
                || !"Garlic powder".equals(edge.getAlternative())
                || !"general".equals(edge.getContext()) || !Objects.equals(0.25, edge.getRatio())) return List.of();

        return List.of(
                new ContextSource("SUBSTITUTION_GUIDE", "NDSU Extension — Ingredient Substitutions",
                        "https://www.ndsu.edu/agriculture/extension/publications/ingredient-substitutions",
                        "The guide lists 1/8 teaspoon garlic powder for one small clove. The graph ratio has no stated unit and is unverified.",
                        "Hướng dẫn nêu 1/8 thìa cà phê bột tỏi cho một tép tỏi nhỏ. Tỉ lệ graph chưa có đơn vị được xác minh."),
                new ContextSource("RECIPE_EXAMPLE", "N.C. Cooperative Extension — CALS Tailgate Dry Rub",
                        "https://brunswick.ces.ncsu.edu/news/homegrown-features-bbq/",
                        "A separate dry-rub recipe uses garlic powder. It does not test replacing fresh garlic in this dish.",
                        "Một công thức dry rub khác dùng bột tỏi. Nguồn chưa thử thay tỏi tươi trong món này."));
    }

    /** Source notes for exact existing pairs. Each note limits the claim to the source's use. */
    private static List<ContextSource> legacyPairReferences(
            KnowledgeIngredient source, KnowledgeIngredient.Substitution edge) {
        if (!Boolean.TRUE.equals(source.getIsCommon())) return List.of();
        String name = source.getCanonicalName();
        String alternative = edge.getAlternative();
        String context = edge.getContext();
        if ("garlic".equals(name) && "Garlic".equals(source.getName())
                && "produce".equals(source.getCategory())
                && List.of("cloves", "heads", "tsp minced").equals(source.getCommonUnits())
                && List.of().equals(source.getAllergenFlags()) && Objects.equals(1.5, edge.getRatio())
                && "Shallot".equals(alternative) && "in sauteing".equals(context)) {
            return List.of(new ContextSource("SUBSTITUTION_GUIDE", "Tilda — A Guide to Garlic",
                    "https://www.tilda.com/en-ie/blog/ingredient-guide/a-guide-to-garlic/",
                    "The guide suggests finely minced shallot for cooked garlic. Flavor and the graph ratio may differ.",
                    "Hướng dẫn gợi ý hành tím băm thay tỏi khi nấu. Hương vị có thể khác và tỉ lệ đồ thị chưa được xác minh."));
        }
        if ("ginger".equals(name) && "Ginger".equals(source.getName())
                && "produce".equals(source.getCategory())
                && List.of("piece", "tbsp grated", "tsp ground").equals(source.getCommonUnits())
                && List.of().equals(source.getAllergenFlags()) && Objects.equals(1.0, edge.getRatio())
                && "Galangal".equals(alternative) && "in thai cooking".equals(context)) {
            return List.of(new ContextSource("RECIPE_EXAMPLE", "Full of Plants — Spicy Vegan Hot Pot",
                    "https://fullofplants.com/spicy-vegan-hot-pot/",
                    "The recipe suggests galangal instead of ginger for a flavor closer to Thai tom yum. The graph ratio is unverified.",
                    "Công thức gợi ý dùng riềng thay gừng để gần vị tom yum Thái hơn. Tỉ lệ đồ thị chưa được xác minh."));
        }
        if ("mushrooms".equals(name) && "Mushrooms".equals(source.getName())
                && "produce".equals(source.getCategory())
                && List.of("g", "cups sliced").equals(source.getCommonUnits())
                && List.of().equals(source.getAllergenFlags()) && Objects.equals(1.0, edge.getRatio())) {
            if ("Shiitake mushrooms".equals(alternative) && "for umami".equals(context)) {
                return List.of(new ContextSource("SUBSTITUTION_GUIDE", "Jack Slobodian — Cremini Mushroom Substitutes",
                        "https://jackslobodian.com/cremini-mushroom-substitutes/",
                        "The guide suggests shiitake for cremini in Asian-style recipes. Flavor and quantities differ; the graph ratio is unverified.",
                        "Hướng dẫn gợi ý nấm hương thay cremini trong món kiểu châu Á. Hương vị và lượng dùng có thể khác, tỉ lệ đồ thị chưa được xác minh."));
            }
            if ("Eggplant".equals(alternative) && "for texture".equals(context)) {
                return List.of(new ContextSource("SUBSTITUTION_GUIDE", "No Fuss Kitchen — Mushroom Substitutes",
                        "https://www.nofusskitchen.com/mushroom-substitutes/",
                        "The guide suggests eggplant for a similar soft texture and cautions that it can lose texture in liquids. The graph ratio is unverified.",
                        "Hướng dẫn gợi ý cà tím cho kết cấu mềm tương tự và lưu ý cà tím có thể mất kết cấu khi nấu trong nước. Tỉ lệ đồ thị chưa được xác minh."));
            }
        }
        if ("tofu".equals(name) && "Tofu".equals(source.getName())
                && "protein".equals(source.getCategory())
                && List.of("blocks", "g").equals(source.getCommonUnits())
                && List.of("soy").equals(source.getAllergenFlags()) && Objects.equals(1.0, edge.getRatio())
                && "Paneer".equals(alternative) && "non-vegan".equals(context)) {
            return List.of(new ContextSource("RECIPE_EXAMPLE", "Del’s Cooking Twist — Mango Curry Tofu",
                    "https://www.delscookingtwist.com/mango-curry-tofu-vegan-gluten-free/",
                    "The curry recipe offers paneer in place of tofu. Paneer contains dairy; the graph ratio and selected dish are unverified.",
                    "Công thức cà ri cho phép dùng paneer thay đậu phụ. Paneer chứa sữa; tỉ lệ đồ thị và món đã chọn chưa được xác minh."));
        }
        if ("bell pepper".equals(name) && "Bell Pepper".equals(source.getName())
                && "produce".equals(source.getCategory())
                && List.of("whole", "cups sliced").equals(source.getCommonUnits())
                && List.of().equals(source.getAllergenFlags()) && Objects.equals(1.0, edge.getRatio())
                && "Poblano pepper".equals(alternative) && "for mild heat".equals(context)) {
            return List.of(new ContextSource("SUBSTITUTION_GUIDE", "Bailey Farms — Chile Poblano",
                    "https://baileyfarmsinc.com/chile-poblano/",
                    "The grower suggests poblanos for bell peppers and notes their different heat and preparation. The graph ratio is unverified.",
                    "Nhà trồng gợi ý dùng poblano thay ớt chuông, với độ cay và cách sơ chế khác. Tỉ lệ đồ thị chưa được xác minh."));
        }
        if ("onion".equals(name) && "Onion".equals(source.getName())
                && "produce".equals(source.getCategory())
                && List.of("whole", "cups diced").equals(source.getCommonUnits())
                && List.of().equals(source.getAllergenFlags())) {
            if ("Shallot".equals(alternative) && "general".equals(context) && Objects.equals(1.5, edge.getRatio())) {
                return List.of(new ContextSource("SUBSTITUTION_GUIDE", "Kansas State University — Kansas Currents",
                        "https://www.centralkansas.k-state.edu/docs/facs/newsletters/November%202019%20Kansas%20Currents%20Newsletter.pdf#page=6",
                        "The guide lists shallots as an onion substitute. Flavor and the graph ratio remain unverified for this dish.",
                        "Hướng dẫn liệt kê hành tím thay hành tây. Hương vị và tỉ lệ đồ thị trong món này chưa được xác minh."));
            }
            if ("Leek".equals(alternative) && "in soups".equals(context) && Objects.equals(1.0, edge.getRatio())) {
                return List.of(new ContextSource("SUBSTITUTION_GUIDE", "North Dakota State University Extension — Pocket Guide",
                        "https://www.ndsu.edu/agriculture/extension/publications/pocket-guide-preparing-fruits-and-vegetables",
                        "The guide lists leeks as an onion substitute. Suitability for this soup and the graph ratio are unverified.",
                        "Hướng dẫn liệt kê tỏi tây thay hành tây. Mức phù hợp với món súp và tỉ lệ đồ thị chưa được xác minh."));
            }
        }
        if ("eggs".equals(name) && "Eggs".equals(source.getName())
                && "protein".equals(source.getCategory())
                && List.of("whole", "large").equals(source.getCommonUnits())
                && List.of("eggs").equals(source.getAllergenFlags())
                && Objects.equals(1.0, edge.getRatio())) {
            String url = "https://www.nutritionletter.tufts.edu/food-allergies-sensitivities/q-what-makes-a-good-vegan-egg-replacement/";
            if ("Flax egg (1 tbsp ground flax + 3 tbsp water)".equals(alternative) && "in baking".equals(context)) {
                return List.of(new ContextSource("SUBSTITUTION_GUIDE", "Tufts Health & Nutrition Letter — Egg replacements", url,
                        "The guide describes flax gel for cakes and brownies. The graph ratio and the selected dish remain unverified.",
                        "Hướng dẫn dùng gel hạt lanh cho bánh và brownies. Tỉ lệ đồ thị và món đã chọn chưa được xác minh."));
            }
            if ("Aquafaba (3 tbsp)".equals(alternative) && "for whipping".equals(context)) {
                return List.of(new ContextSource("SUBSTITUTION_GUIDE", "Tufts Health & Nutrition Letter — Egg replacements", url,
                        "The guide describes whipping chickpea liquid for meringues. The graph ratio and selected dish remain unverified.",
                        "Hướng dẫn mô tả cách đánh nước đậu gà cho bánh meringue. Tỉ lệ đồ thị và món đã chọn chưa được xác minh."));
            }
        }
        if ("spinach".equals(name) && "Spinach".equals(source.getName())
                && "produce".equals(source.getCategory())
                && List.of("g", "cups", "bunches").equals(source.getCommonUnits())
                && List.of().equals(source.getAllergenFlags()) && Objects.equals(1.0, edge.getRatio())) {
            if ("Swiss chard".equals(alternative) && "in cooking".equals(context)) {
                return List.of(new ContextSource("SUBSTITUTION_GUIDE", "Wisconsin Extension — Swiss Chard",
                        "https://polk.extension.wisc.edu/files/2013/09/Swiss-Chard_Veggie-Bite-Polk-County.pdf#page=2",
                        "The guide suggests chard for spinach and notes it may need longer cooking. The graph ratio is unverified.",
                        "Hướng dẫn gợi ý cải cầu vồng thay rau bina và lưu ý có thể cần nấu lâu hơn. Tỉ lệ đồ thị chưa được xác minh."));
            }
            if ("Kale".equals(alternative) && "general".equals(context)) {
                return List.of(new ContextSource("RECIPE_EXAMPLE", "America’s Test Kitchen — Cooking baby kale",
                        "https://www.americastestkitchen.com/how-tos/10865-how-to-cook-baby-kale",
                        "In a cooking test, baby kale wilted similarly to baby spinach. Mature kale behaves differently; the graph ratio is unverified.",
                        "Trong thử nghiệm nấu, cải xoăn non mềm tương tự rau bina non. Cải xoăn già có đặc tính khác, tỉ lệ đồ thị chưa được xác minh."));
            }
        }
        if ("tofu".equals(name) && "Tofu".equals(source.getName())
                && "protein".equals(source.getCategory())
                && List.of("blocks", "g").equals(source.getCommonUnits())
                && List.of("soy").equals(source.getAllergenFlags()) && Objects.equals(1.0, edge.getRatio())
                && "Tempeh".equals(alternative) && "for firmer texture".equals(context)) {
            return List.of(new ContextSource("SUBSTITUTION_GUIDE", "Escoffier — Adapting recipes",
                    "https://www.escoffier.edu/blog/recipes/how-to-adapt-recipes-for-dietary-restrictions/",
                    "The guide suggests tempeh as a protein alternative in stir-fries, salads and sandwiches. Both foods contain soy; the graph ratio is unverified.",
                    "Hướng dẫn gợi ý tempeh thay phần đạm trong món xào, salad và sandwich. Cả hai chứa đậu nành; tỉ lệ đồ thị chưa được xác minh."));
        }
        if ("ginger".equals(name) && "Ginger".equals(source.getName())
                && "produce".equals(source.getCategory())
                && List.of("piece", "tbsp grated", "tsp ground").equals(source.getCommonUnits())
                && List.of().equals(source.getAllergenFlags()) && Objects.equals(0.25, edge.getRatio())
                && "Ground ginger".equals(alternative) && "in baking".equals(context)) {
            return List.of(new ContextSource("SUBSTITUTION_GUIDE", "Exploratorium — Cooking with ginger",
                    "https://annex.exploratorium.edu/cooking/icooks/01-03-03.html",
                    "The baking discussion compares fresh and ground ginger and notes widely varying conversions. The graph ratio is unverified.",
                    "Bài viết về làm bánh so sánh gừng tươi và gừng bột, đồng thời lưu ý tỉ lệ rất khác nhau. Tỉ lệ đồ thị chưa được xác minh."));
        }
        if ("salmon".equals(name) && "Salmon".equals(source.getName())
                && "protein".equals(source.getCategory())
                && List.of("g", "fillets").equals(source.getCommonUnits())
                && List.of("fish").equals(source.getAllergenFlags()) && Objects.equals(1.0, edge.getRatio())
                && "Arctic char".equals(alternative) && "premium swap".equals(context)) {
            return List.of(new ContextSource("SUBSTITUTION_GUIDE", "Seafood Choices Alliance — Sourcing Seafood",
                    "https://extension.rwfm.tamu.edu/wp-content/uploads/sites/8/2013/09/Sourcing-Seafood-A-Professionals-Guide-to-Procuring-Ocean-friendly-Fish-and-Shellfish.pdf#page=19",
                    "The guide discusses Arctic char in place of salmon for smoked fish. The graph ratio and the selected dish remain unverified.",
                    "Hướng dẫn đề cập cá hồi Bắc Cực thay cá hồi trong món cá hun khói. Tỉ lệ đồ thị và món đã chọn chưa được xác minh."));
        }
        if ("salmon".equals(name) && "Salmon".equals(source.getName())
                && "protein".equals(source.getCategory())
                && List.of("g", "fillets").equals(source.getCommonUnits())
                && List.of("fish").equals(source.getAllergenFlags()) && Objects.equals(1.0, edge.getRatio())
                && "Trout".equals(alternative) && "similar flavor".equals(context)) {
            return List.of(new ContextSource("RECIPE_EXAMPLE", "World Cancer Research Fund — Cajun Salmon",
                    "https://www.wcrf-uk.org/wp-content/uploads/2024/11/Comforting-Cuisine-Cookbook-2023.pdf#page=6",
                    "The Cajun salmon recipe offers trout as an alternative. The graph ratio and selected dish remain unverified.",
                    "Công thức cá hồi Cajun gợi ý dùng cá hồi vân. Tỉ lệ đồ thị và món đã chọn chưa được xác minh."));
        }
        if ("shrimp".equals(name) && "Shrimp".equals(source.getName())
                && "protein".equals(source.getCategory())
                && List.of("g", "pieces").equals(source.getCommonUnits())
                && List.of("shellfish").equals(source.getAllergenFlags()) && Objects.equals(0.75, edge.getRatio())
                && "Scallops".equals(alternative) && "for similar texture".equals(context)) {
            return List.of(new ContextSource("RECIPE_EXAMPLE", "GE Appliances — Advantium cookbook",
                    "https://static.pcrichard.com/docs/CSB913P2NS1_Cookbooks.pdf#page=48",
                    "The shrimp and snow-pea recipe offers sliced sea scallops as an alternative. The graph ratio and the selected dish remain unverified.",
                    "Công thức tôm với đậu Hà Lan cho phép dùng sò điệp biển thái lát. Tỉ lệ đồ thị và món đã chọn chưa được xác minh."));
        }
        return List.of();
    }

    private static boolean matchesTomato(KnowledgeIngredient source, KnowledgeIngredient.Substitution edge) {
        return "tomato".equals(source.getCanonicalName()) && "Tomato".equals(source.getName())
                && "produce".equals(source.getCategory())
                && List.of("whole", "cups diced", "can (400g)").equals(source.getCommonUnits())
                && List.of().equals(source.getAllergenFlags()) && Boolean.TRUE.equals(source.getIsCommon())
                && "Canned tomatoes".equals(edge.getAlternative()) && "in cooking".equals(edge.getContext())
                && Objects.equals(1.0, edge.getRatio());
    }

    private static boolean matchesChicken(KnowledgeIngredient source, KnowledgeIngredient.Substitution edge) {
        return "chicken".equals(source.getCanonicalName()) && "Chicken".equals(source.getName())
                && "protein".equals(source.getCategory())
                && List.of("piece", "lb", "g", "kg", "oz").equals(source.getCommonUnits())
                && List.of().equals(source.getAllergenFlags()) && Objects.equals(1.0, edge.getRatio())
                && (("tofu".equals(edge.getAlternative()) && "vegetarian alternative, press well".equals(edge.getContext()))
                    || ("turkey".equals(edge.getAlternative()) && "leaner, similar cooking times".equals(edge.getContext())));
    }

    private static boolean matchesRice(KnowledgeIngredient source, KnowledgeIngredient.Substitution edge) {
        return "rice".equals(source.getCanonicalName()) && "Rice".equals(source.getName())
                && "grain".equals(source.getCategory()) && List.of("cup", "g", "oz").equals(source.getCommonUnits())
                && List.of().equals(source.getAllergenFlags()) && Boolean.TRUE.equals(source.getIsCommon())
                && Objects.equals(1.0, edge.getRatio())
                && (("cauliflower rice".equals(edge.getAlternative()) && "low-carb alternative".equals(edge.getContext()))
                    || ("quinoa".equals(edge.getAlternative()) && "higher protein, similar cooking method".equals(edge.getContext())));
    }

}
