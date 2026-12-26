package com.chefkix.culinary.features.knowledge.service;

import com.chefkix.culinary.features.knowledge.dto.PhotoSubstitutionResponse.ContextSource;
import com.chefkix.culinary.features.knowledge.entity.KnowledgeIngredient;

import java.util.List;
import java.util.Objects;

/** Source notes for exact existing relations observed on the deployed graph. No graph writes. */
final class ObservedPhotoSourceCoverage {
    private ObservedPhotoSourceCoverage() {}

    private record Relation(String canonical, String name, String category, List<String> aliases,
                            List<String> units, List<String> allergens, String alternative,
                            String context, Double ratio, ContextSource source) {
        boolean matches(KnowledgeIngredient ingredient, KnowledgeIngredient.Substitution edge) {
            return canonical.equals(ingredient.getCanonicalName()) && name.equals(ingredient.getName())
                    && category.equals(ingredient.getCategory()) && aliases.equals(ingredient.getAliases())
                    && units.equals(ingredient.getCommonUnits()) && allergens.equals(ingredient.getAllergenFlags())
                    && Boolean.TRUE.equals(ingredient.getIsCommon()) && edge.getMemberCatalogVersion() == null
                    && alternative.equals(edge.getAlternative()) && context.equals(edge.getContext())
                    && Objects.equals(ratio, edge.getRatio());
        }
    }

    private static final String WISCONSIN =
            "https://green.extension.wisc.edu/files/2025/03/Egg-Substitutes-for-Baking-Eggs.pdf";
    private static final List<String> EGG_ALIASES = List.of("chicken egg", "egg", "free-range egg", "large egg");
    private static final List<String> EGG_UNITS = List.of("whole", "large");
    private static final List<String> EGG_FLAGS = List.of("eggs");

    private static final List<Relation> RELATIONS = List.of(
            new Relation("eggs", "Eggs", "protein", EGG_ALIASES, EGG_UNITS, EGG_FLAGS,
                    "Flax egg (1 tbsp ground flax + 3 tbsp water)", "in baking", 1.0,
                    new ContextSource("SUBSTITUTION_GUIDE", "University of Wisconsin Extension — Egg Substitutes for Baking",
                            WISCONSIN,
                            "The guide uses ground flax and water for binding in breads, cookies and pancakes. The scanned dish is unverified.",
                            "Hướng dẫn dùng hạt lanh xay với nước để kết dính bánh mì, bánh quy và bánh kếp. Chưa xác minh món trong ảnh.")),
            new Relation("eggs", "Eggs", "protein", EGG_ALIASES, EGG_UNITS, EGG_FLAGS,
                    "Aquafaba (3 tbsp)", "for whipping", 1.0,
                    new ContextSource("SUBSTITUTION_GUIDE", "University of Wisconsin Extension — Egg Substitutes for Baking",
                            WISCONSIN,
                            "The guide lists whipped aquafaba for meringues, brownies and cookies. The scanned dish is unverified.",
                            "Hướng dẫn nêu nước đậu gà đánh bông cho bánh meringue, brownie và bánh quy. Chưa xác minh món trong ảnh.")),
            new Relation("spinach", "Spinach", "produce", List.of(), List.of("g", "cups", "bunches"), List.of(),
                    "Kale", "general", 1.0,
                    new ContextSource("SUBSTITUTION_GUIDE", "University of Minnesota Extension — Kale",
                            "https://reallifegoodfood.umn.edu/vegetables/kale",
                            "The guide suggests kale in recipes that use spinach. The graph ratio and scanned dish are unverified.",
                            "Hướng dẫn gợi ý cải xoăn cho công thức dùng cải bó xôi. Chưa xác minh tỉ lệ đồ thị và món trong ảnh.")),
            new Relation("tofu", "Tofu", "protein", List.of("bean curd", "dau hu"), List.of("blocks", "g"), List.of("soy"),
                    "Tempeh", "for firmer texture", 1.0,
                    new ContextSource("SUBSTITUTION_GUIDE", "Escoffier — How to Adapt Recipes for Dietary Restrictions",
                            "https://www.escoffier.edu/blog/recipes/how-to-adapt-recipes-for-dietary-restrictions/",
                            "The guide lists tempeh as a protein alternative to tofu for dishes including stir-fries. Both are soy foods. The graph ratio and scanned dish are unverified.",
                            "Hướng dẫn nêu tempeh thay đậu phụ trong các món như món xào. Cả hai đều từ đậu nành. Chưa xác minh tỉ lệ đồ thị và món trong ảnh.")),
            new Relation("bell pepper", "Bell Pepper", "produce", List.of("capsicum", "sweet pepper"),
                    List.of("whole", "cups sliced"), List.of(), "Poblano pepper", "for mild heat", 1.0,
                    new ContextSource("RECIPE_EXAMPLE", "Cooking Classy — Stuffed Poblano Peppers",
                            "https://www.cookingclassy.com/stuffed-poblano-peppers/",
                            "The stuffed-pepper recipe uses poblanos in place of bell peppers. Heat varies; the scanned dish and graph ratio are unverified.",
                            "Công thức ớt nhồi dùng poblano thay ớt chuông. Độ cay có thể khác; chưa xác minh món trong ảnh và tỉ lệ đồ thị.")),
            new Relation("ginger", "Ginger", "produce", List.of("fresh ginger", "ginger root", "gung", "jengibre", "minced ginger"),
                    List.of("piece", "tbsp grated", "tsp ground"), List.of(), "Ground ginger", "in baking", 0.25,
                    new ContextSource("SUBSTITUTION_GUIDE", "The Spice House — Ginger Substitute",
                            "https://www.thespicehouse.com/blogs/news/ginger-substitute",
                            "The guide describes using ground ginger for fresh ginger and gives units. The graph ratio has no verified units; the scanned dish is unverified.",
                            "Hướng dẫn nêu cách dùng gừng xay thay gừng tươi và có đơn vị đo. Chưa xác minh đơn vị tỉ lệ đồ thị hoặc món trong ảnh.")),
            new Relation("onion", "Onion", "produce", List.of("brown onion", "red onion", "sweet onion", "white onion", "yellow onion"),
                    List.of("whole", "cups diced"), List.of(), "Shallot", "general", 1.5,
                    new ContextSource("SUBSTITUTION_GUIDE", "Recette Magazine — All About Shallots",
                            "https://blog.suvie.com/all-about-shallots",
                            "The guide suggests shallots for onions and notes their milder flavor. The graph ratio and scanned dish are unverified.",
                            "Hướng dẫn gợi ý hành tím thay hành tây và lưu ý vị nhẹ hơn. Chưa xác minh tỉ lệ đồ thị và món trong ảnh.")),
            new Relation("salmon", "Salmon", "protein", List.of("salmon fillet"), List.of("g", "fillets"), List.of("fish"),
                    "Trout", "similar flavor", 1.0,
                    new ContextSource("RECIPE_EXAMPLE", "Good Food — Trout Rillette with Rye Toast",
                            "https://www.bbcgoodfood.com/recipes/trout-rillette-with-rye-toast",
                            "This rillette recipe uses trout instead of salmon. The scanned dish and graph ratio are unverified.",
                            "Công thức rillette dùng cá hồi vân thay cá hồi. Chưa xác minh món trong ảnh và tỉ lệ đồ thị.")),
            new Relation("shrimp", "Shrimp", "protein", List.of("prawns", "tom"), List.of("g", "pieces"), List.of("shellfish"),
                    "Scallops", "for similar texture", 0.75,
                    new ContextSource("RECIPE_EXAMPLE", "GE Appliances — Cashew Shrimp, p. 48",
                            "https://static.pcrichard.com/docs/CSB913P2NS1_Cookbooks.pdf#page=48",
                            "The cashew shrimp recipe allows sliced sea scallops instead. The graph ratio and scanned dish are unverified.",
                            "Công thức tôm hạt điều cho phép dùng sò điệp biển thái lát. Chưa xác minh tỉ lệ đồ thị và món trong ảnh.")),
            new Relation("mushrooms", "Mushrooms", "produce", List.of("button mushrooms", "champignon", "mushroom"),
                    List.of("g", "cups sliced"), List.of(), "Shiitake mushrooms", "for umami", 1.0,
                    new ContextSource("RECIPE_EXAMPLE", "Veterans Health Library — Roasted Asparagus and Mushrooms with Rosemary",
                            "https://www.veteranshealthlibrary.va.gov/healthyliving/eatwisely/tools/Recipes/DiabetesFriendly/30,24482",
                            "This roasted asparagus recipe offers shiitake or button mushrooms. The scanned mushroom variety and graph ratio are unverified.",
                            "Công thức măng tây nướng cho chọn nấm hương hoặc nấm mỡ. Chưa xác minh loại nấm trong ảnh và tỉ lệ đồ thị.")),
            new Relation("garlic", "Garlic", "produce", List.of("ail", "ajo", "fresh garlic", "garlic clove", "minced garlic", "toi"),
                    List.of("cloves", "heads", "tsp minced"), List.of(), "Shallot", "in sauteing", 1.5,
                    new ContextSource("SUBSTITUTION_GUIDE", "Simpson and Sehmsdorf — Foodbook, Shallots",
                            "https://sshomestead.org/wp-content/uploads/Chapter2_1_10.pdf#page=96",
                            "The guide suggests cooked shallots in place of garlic and advises gentle sautéing. The graph ratio and scanned dish are unverified.",
                            "Hướng dẫn nêu hành tím có thể thay tỏi khi nấu và lưu ý xào nhẹ. Chưa xác minh tỉ lệ đồ thị và món trong ảnh.")),
            new Relation("lemon", "Lemon", "produce", List.of("fresh lemon", "lemon juice", "lemon zest"),
                    List.of("whole", "tbsp juice", "tsp zest"), List.of(), "Rice vinegar", "for acidity", 0.5,
                    new ContextSource("SUBSTITUTION_GUIDE", "Wholehearted Eats — Lemon Juice Substitutes",
                            "https://www.wholeheartedeats.com/lemon-juice-substitutes/",
                            "The guide gives rice vinegar as an alternative for lemon juice. Whole lemon and the scanned dish are unverified.",
                            "Hướng dẫn nêu giấm gạo thay nước chanh. Chưa xác minh việc thay chanh nguyên quả hoặc món trong ảnh.")),
            new Relation("onion", "Onion", "produce", List.of("brown onion", "red onion", "sweet onion", "white onion", "yellow onion"),
                    List.of("whole", "cups diced"), List.of(), "Leek", "in soups", 1.0,
                    new ContextSource("SUBSTITUTION_GUIDE", "Good Food — Common Ingredient Substitutions",
                            "https://www.bbcgoodfood.com/howto/guide/common-ingredient-substitutions",
                            "The guide lists leeks as an alternative to onion. The graph ratio and scanned soup are unverified.",
                            "Hướng dẫn nêu tỏi tây có thể thay hành tây. Chưa xác minh tỉ lệ đồ thị và món súp trong ảnh.")),
            new Relation("salmon", "Salmon", "protein", List.of("salmon fillet"), List.of("g", "fillets"), List.of("fish"),
                    "Arctic char", "premium swap", 1.0,
                    new ContextSource("SUBSTITUTION_GUIDE", "Sourcing Seafood — Arctic Char",
                            "https://extension.rwfm.tamu.edu/wp-content/uploads/sites/8/2013/09/Sourcing-Seafood-A-Professionals-Guide-to-Procuring-Ocean-friendly-Fish-and-Shellfish.pdf#page=19",
                            "The seafood guide discusses Arctic char as a salmon alternative, including for smoking. The graph ratio and scanned dish are unverified.",
                            "Hướng dẫn hải sản nêu cá hồi Bắc Cực có thể thay cá hồi, gồm trường hợp xông khói. Chưa xác minh tỉ lệ và món trong ảnh.")),
            new Relation("spinach", "Spinach", "produce", List.of(), List.of("g", "cups", "bunches"), List.of(),
                    "Swiss chard", "in cooking", 1.0,
                    new ContextSource("RECIPE_EXAMPLE", "The Kitchn — One-Pot Chicken Piccata Orzo",
                            "https://www.thekitchn.com/chicken-piccata-orzo-recipe-23675623",
                            "The cooked orzo recipe offers Swiss chard in place of baby spinach. The graph ratio and scanned dish are unverified.",
                            "Công thức orzo nấu chín cho phép dùng cải cầu vồng thay cải bó xôi non. Chưa xác minh tỉ lệ đồ thị và món trong ảnh.")),
            new Relation("tofu", "Tofu", "protein", List.of("bean curd", "dau hu"), List.of("blocks", "g"), List.of("soy"),
                    "Paneer", "non-vegan", 1.0,
                    new ContextSource("RECIPE_EXAMPLE", "The Flexitarian — Matar Paneer with Tofu",
                            "https://theflexitarian.co.uk/recipe-items/matar-paneer-with-tofu/",
                            "The curry recipe offers paneer in place of tofu. Paneer contains milk. The graph ratio and scanned dish are unverified.",
                            "Công thức cà ri cho phép dùng paneer thay đậu phụ. Paneer chứa sữa. Chưa xác minh tỉ lệ đồ thị và món trong ảnh.")),
            new Relation("mushrooms", "Mushrooms", "produce", List.of("button mushrooms", "champignon", "mushroom"),
                    List.of("g", "cups sliced"), List.of(), "Eggplant", "for texture", 1.0,
                    new ContextSource("RECIPE_EXAMPLE", "Nigel Slater — Spiced Mushrooms on Naan",
                            "https://www.theguardian.com/lifeandstyle/2013/jan/19/nigel-slater-spiced-mushrooms-naan",
                            "The recipe offers aubergine in place of mushrooms. The graph ratio and scanned dish are unverified.",
                            "Công thức nấm cà ri ăn với naan cho phép dùng cà tím thay nấm. Chưa xác minh tỉ lệ đồ thị và món trong ảnh.")),
            new Relation("ginger", "Ginger", "produce", List.of("fresh ginger", "ginger root", "gung", "jengibre", "minced ginger"),
                    List.of("piece", "tbsp grated", "tsp ground"), List.of(), "Galangal", "in thai cooking", 1.0,
                    new ContextSource("RECIPE_EXAMPLE", "Rainbow Plant Life — Butternut Squash Curry",
                            "https://rainbowplantlife.com/thai-butternut-squash-chickpea-curry/",
                            "The Thai-style curry note offers galangal in place of ginger. Flavor differs; the graph ratio and scanned dish are unverified.",
                            "Ghi chú món cà ri kiểu Thái cho phép dùng riềng thay gừng. Hương vị khác nhau. Chưa xác minh tỉ lệ và món trong ảnh."))
    );

    static List<ContextSource> references(KnowledgeIngredient ingredient, KnowledgeIngredient.Substitution edge) {
        return RELATIONS.stream().filter(relation -> relation.matches(ingredient, edge)).map(Relation::source).toList();
    }
}
