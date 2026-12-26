package com.chefkix.culinary.features.knowledge.service;

import com.chefkix.culinary.features.knowledge.dto.PhotoSubstitutionResponse.ContextSource;
import com.chefkix.culinary.features.knowledge.entity.KnowledgeIngredient;

import java.util.List;
import java.util.Objects;

/** Read-only, narrowly bound source notes for an existing graph relation. */
final class PhotoSubstitutionContextSources {
    private PhotoSubstitutionContextSources() {}

    /** A juice substitution does not establish a whole-fruit substitution. */
    static List<ContextSource> forRequest(KnowledgeIngredient source, KnowledgeIngredient.Substitution edge,
                                          String requestedIngredient) {
        if (source != null && edge != null && "lemon".equals(source.getCanonicalName())
                && "rice vinegar".equalsIgnoreCase(edge.getAlternative())
                && (requestedIngredient == null
                    || !"lemon juice".equalsIgnoreCase(requestedIngredient.trim().replaceAll("\\s+", " ")))) {
            return List.of();
        }
        return forRelation(source, edge);
    }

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

        var catalogReferences = MemberPhotoGraphCatalog.references(source, edge);
        if (!catalogReferences.isEmpty()) return catalogReferences;
        var observedReferences = ObservedPhotoSourceCoverage.references(source, edge);
        if (!observedReferences.isEmpty()) return observedReferences;

        // The guide describes the fruits as flavorings. Its scope does not validate
        // the graph's ratio or an arbitrary scanned dish.
        if (matchesLemonToLime(source, edge)) {
            return List.of(new ContextSource("SUBSTITUTION_GUIDE", "University of Hawaiʻi at Mānoa — Citrus fruits",
                    "https://manoa.hawaii.edu/ctahr/pacificfoodguide/index.php/grown-from-the-ground/citrus-fruits/",
                    "The guide describes lemon and lime as alternatives for flavoring fish and other foods. The graph ratio and scanned dish are unverified.",
                    "Hướng dẫn nêu chanh vàng và chanh xanh có thể thay nhau khi tạo vị cho cá và thực phẩm khác. Tỉ lệ đồ thị và món trong ảnh chưa được xác minh."));
        }
        if (matchesRice(source, edge)) {
            if ("cauliflower rice".equals(edge.getAlternative())) {
                return List.of(new ContextSource("RECIPE_EXAMPLE", "Oregon State University Extension — Sautéed Cauliflower Rice",
                        "https://extension.oregonstate.edu/imported-publication/sauteed-cauliflower-rice",
                        "The recipe presents grated cauliflower as a rice alternative for sides and stir-fries. The graph ratio and scanned dish are unverified.",
                        "Công thức dùng súp lơ nghiền thay cơm cho món ăn kèm và món xào. Tỉ lệ đồ thị và món trong ảnh chưa được xác minh."));
            }
            return List.of(new ContextSource("SUBSTITUTION_GUIDE", "Harvard T.H. Chan School of Public Health — Quinoa",
                    "https://nutritionsource.hsph.harvard.edu/food-features/quinoa/",
                    "The guide suggests quinoa in place of rice in stir-fries and sushi. The graph ratio and scanned dish are unverified.",
                    "Hướng dẫn gợi ý dùng quinoa thay cơm trong món xào và sushi. Tỉ lệ đồ thị và món trong ảnh chưa được xác minh."));
        }
        if (matchesTomato(source, edge)) {
            return List.of(new ContextSource("RECIPE_EXAMPLE", "Colorado State University Extension — How to Use Tomatoes",
                    "https://extension.colostate.edu/resource/how-to-use-tomatoes/",
                    "The source suggests fresh or canned tomatoes for soup and notes their texture differs. It does not validate a 1:1 swap in this dish.",
                    "Nguồn gợi ý cà chua tươi hoặc đóng hộp cho súp và lưu ý kết cấu khác nhau. Nguồn chưa xác nhận tỉ lệ 1:1 cho món này."));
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

    private static boolean matchesLemonToLime(KnowledgeIngredient source, KnowledgeIngredient.Substitution edge) {
        return "lemon".equals(source.getCanonicalName()) && "Lemon".equals(source.getName())
                && "produce".equals(source.getCategory())
                && List.of("fresh lemon", "lemon juice", "lemon zest").equals(source.getAliases())
                && List.of("whole", "tbsp juice", "tsp zest").equals(source.getCommonUnits())
                && List.of().equals(source.getAllergenFlags()) && Boolean.TRUE.equals(source.getIsCommon())
                && "Lime".equalsIgnoreCase(edge.getAlternative()) && "general".equals(edge.getContext())
                && Objects.equals(1.0, edge.getRatio());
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
