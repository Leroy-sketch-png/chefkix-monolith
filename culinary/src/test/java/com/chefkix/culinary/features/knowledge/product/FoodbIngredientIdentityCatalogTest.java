package com.chefkix.culinary.features.knowledge.product;

import org.junit.jupiter.api.Test;

import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;

class FoodbIngredientIdentityCatalogTest {
    @Test
    void resolvesOnlyExplicitCanonicalNamesToTheNumericFoodIdAndSourceRecord() {
        var butter = FoodbIngredientIdentityCatalog.resolve(" Butter ").orElseThrow();

        assertThat(butter.chefkixIdentityId()).isEqualTo("CKI-0008");
        assertThat(butter.foodId()).isEqualTo("667");
        assertThat(butter.officialName()).isEqualTo("Butter");
        assertThat(butter.publicId()).isEqualTo("FOOD00648");
        assertThat(butter.release()).isEqualTo("FooDB 1.0 JSON 2020-04-07");
        assertThat(butter.sourceFoodJsonSha256())
                .isEqualTo("c8a0bcd193ea37b11f7a2e5ade6306fe27309a4bda2e390924548483ec7c881e");

        assertThat(FoodbIngredientIdentityCatalog.resolve("coconut oil"))
                .get().extracting(FoodbIngredientIdentityCatalog.Identity::foodId)
                .isEqualTo("973");
        assertThat(FoodbIngredientIdentityCatalog.resolve("Lemon"))
                .get().extracting(FoodbIngredientIdentityCatalog.Identity::foodId)
                .isEqualTo("54");
        assertThat(FoodbIngredientIdentityCatalog.resolve("Lime")).isEmpty();
        assertThat(FoodbIngredientIdentityCatalog.resolve("key lime"))
                .get().extracting(FoodbIngredientIdentityCatalog.Identity::foodId).isEqualTo("53");
        assertThat(FoodbIngredientIdentityCatalog.resolve("eggs"))
                .get().extracting(FoodbIngredientIdentityCatalog.Identity::foodId)
                .isEqualTo("633");
        assertThat(FoodbIngredientIdentityCatalog.resolve("flour"))
                .get().extracting(FoodbIngredientIdentityCatalog.Identity::foodId)
                .isEqualTo("825");
        assertThat(FoodbIngredientIdentityCatalog.resolve("sugar"))
                .get().extracting(FoodbIngredientIdentityCatalog.Identity::foodId)
                .isEqualTo("670");
        assertThat(FoodbIngredientIdentityCatalog.resolve("soy sauce"))
                .get().extracting(FoodbIngredientIdentityCatalog.Identity::foodId)
                .isEqualTo("716");
        assertThat(FoodbIngredientIdentityCatalog.resolve("buttermilk"))
                .get().extracting(FoodbIngredientIdentityCatalog.Identity::foodId)
                .isEqualTo("714");
        assertThat(FoodbIngredientIdentityCatalog.resolve("garlic"))
                .get().extracting(FoodbIngredientIdentityCatalog.Identity::foodId)
                .isEqualTo("8");
        assertThat(FoodbIngredientIdentityCatalog.resolve("chicken"))
                .get().extracting(FoodbIngredientIdentityCatalog.Identity::foodId)
                .isEqualTo("334");
        assertThat(FoodbIngredientIdentityCatalog.resolve("rice"))
                .get().extracting(FoodbIngredientIdentityCatalog.Identity::foodId)
                .isEqualTo("125");
        assertThat(FoodbIngredientIdentityCatalog.resolve("salt"))
                .get().extracting(FoodbIngredientIdentityCatalog.Identity::foodId)
                .isEqualTo("666");
        assertThat(FoodbIngredientIdentityCatalog.resolve("ginger"))
                .get().extracting(FoodbIngredientIdentityCatalog.Identity::foodId)
                .isEqualTo("206");
        assertThat(FoodbIngredientIdentityCatalog.resolve("pasta"))
                .get().extracting(FoodbIngredientIdentityCatalog.Identity::foodId)
                .isEqualTo("274");
    }

    @Test
    void doesNotGuessGenericOrRelatedFoods() {
        assertThat(FoodbIngredientIdentityCatalog.resolve("milk")).isEmpty();
        assertThat(FoodbIngredientIdentityCatalog.resolve("ghee")).isEmpty();
        assertThat(FoodbIngredientIdentityCatalog.resolve("white vinegar")).isEmpty();
        assertThat(FoodbIngredientIdentityCatalog.resolve("lime juice")).isEmpty();
        assertThat(FoodbIngredientIdentityCatalog.resolve("butter-like spread")).isEmpty();
    }

    @Test
    void coversEveryExactNameAmongTheCurrentSeedGraphEndpoints() {
        List<ExpectedIdentity> exactNames = List.of(
                new ExpectedIdentity("almond milk", "969", "Almond milk", "FOOD00937"),
                new ExpectedIdentity("avocado oil", "977", "Avocado oil", "FOOD00945"),
                new ExpectedIdentity("butter", "667", "Butter", "FOOD00648"),
                new ExpectedIdentity("buttermilk", "714", "Buttermilk", "FOOD00692"),
                new ExpectedIdentity("chicken", "334", "Chicken", "FOOD00329"),
                new ExpectedIdentity("coconut milk", "970", "Coconut milk", "FOOD00938"),
                new ExpectedIdentity("coconut oil", "973", "Coconut oil", "FOOD00941"),
                new ExpectedIdentity("eggs", "633", "Eggs", "FOOD00619"),
                new ExpectedIdentity("flour", "825", "Flour", "FOOD00799"),
                new ExpectedIdentity("garlic", "8", "Garlic", "FOOD00008"),
                new ExpectedIdentity("ginger", "206", "Ginger", "FOOD00206"),
                new ExpectedIdentity("honey", "643", "Honey", "FOOD00626"),
                new ExpectedIdentity("ketchup", "781", "Ketchup", "FOOD00756"),
                new ExpectedIdentity("lemon", "54", "Lemon", "FOOD00054"),
                new ExpectedIdentity("olive oil", "941", "Olive oil", "FOOD00909"),
                new ExpectedIdentity("parsley", "131", "Parsley", "FOOD00131"),
                new ExpectedIdentity("pasta", "274", "Pasta", "FOOD00273"),
                new ExpectedIdentity("quinoa", "450", "Quinoa", "FOOD00441"),
                new ExpectedIdentity("rice", "125", "Rice", "FOOD00125"),
                new ExpectedIdentity("salt", "666", "Salt", "FOOD00647"),
                new ExpectedIdentity("soy sauce", "716", "Soy sauce", "FOOD00694"),
                new ExpectedIdentity("sugar", "670", "Sugar", "FOOD00651"),
                new ExpectedIdentity("tofu", "718", "Tofu", "FOOD00696"),
                new ExpectedIdentity("turkey", "505", "Turkey", "FOOD00494"));

        assertThat(exactNames).hasSize(24);
        for (ExpectedIdentity expected : exactNames) {
            var actual = FoodbIngredientIdentityCatalog.resolve(expected.name()).orElseThrow();
            assertThat(actual.foodId()).as(expected.name()).isEqualTo(expected.foodId());
            assertThat(actual.officialName()).as(expected.name()).isEqualTo(expected.officialName());
            assertThat(actual.publicId()).as(expected.name()).isEqualTo(expected.publicId());
            assertThat(actual.release()).as(expected.name()).isEqualTo(FoodbIngredientIdentityCatalog.RELEASE);
            assertThat(actual.sourceFoodJsonSha256()).as(expected.name())
                    .isEqualTo(FoodbIngredientIdentityCatalog.FOOD_JSON_SHA256);
        }
    }

    @Test
    void keepsEveryNonExactSeedEndpointUnresolvedInsteadOfGuessingARelatedFood() {
        List<String> noExactFooDbFoodName = List.of(
                "almond flour", "almond meal", "applesauce", "breadcrumbs",
                "canned tomatoes", "cashew cream", "cauliflower rice", "chia eggs", "cilantro",
                "coconut aminos", "coconut cream", "coconut flour", "coconut sugar", "crushed crackers",
                "fish sauce", "flax eggs", "garlic paste", "garlic powder", "ghee",
                "gluten-free flour blend", "greek yogurt", "ground ginger", "heavy cream",
                "liquid aminos", "maple syrup", "milk", "milk + lemon juice", "milk + vinegar",
                "nutritional yeast", "oat cream", "oat milk", "panko",
                "pecorino romano", "plain yogurt", "rice noodles", "roasted red peppers",
                "soy sauce + lime", "stevia", "sun-dried tomatoes", "tamari", "thai basil",
                "tomato paste", "tomato sauce (reduced)", "vegetable oil", "white pepper", "white vinegar",
                "worcestershire sauce", "zucchini noodles");

        assertThat(noExactFooDbFoodName).hasSize(48);
        for (String name : noExactFooDbFoodName) {
            assertThat(FoodbIngredientIdentityCatalog.resolve(name)).as(name).isEmpty();
        }
    }

    @Test
    void resolvesSourceSynonymsAndMeasuredPrefixesWithoutChangingFoodForms() {
        long mapped = ChefKixIngredientIdentityCatalog.identities().stream()
                .filter(row -> FoodbIngredientIdentityCatalog.resolve(row.canonicalName()).isPresent()).count();
        assertThat(mapped).isEqualTo(30);
        assertThat(FoodbIngredientIdentityCatalog.resolve("leeks")).get()
                .extracting(FoodbIngredientIdentityCatalog.Identity::foodId).isEqualTo("7");
        assertThat(FoodbIngredientIdentityCatalog.resolve("2 tbsp of black pepper")).get()
                .extracting(FoodbIngredientIdentityCatalog.Identity::foodId).isEqualTo("139");
        assertThat(FoodbIngredientIdentityCatalog.resolve("1/2 cup Parmesan cheese")).get()
                .extracting(FoodbIngredientIdentityCatalog.Identity::foodId).isEqualTo("968");
        assertThat(FoodbIngredientIdentityCatalog.resolve("½ cup dầu ô liu")).get()
                .extracting(FoodbIngredientIdentityCatalog.Identity::foodId).isEqualTo("941");
        assertThat(FoodbIngredientIdentityCatalog.resolve("melted coconut oil")).get()
                .extracting(FoodbIngredientIdentityCatalog.Identity::foodId).isEqualTo("973");
        assertThat(FoodbIngredientIdentityCatalog.resolve("sữa bò")).get()
                .extracting(FoodbIngredientIdentityCatalog.Identity::foodId).isEqualTo("632");
        for (String name : List.of("milk", "garlic powder", "lemon juice", "roasted tomato",
                "olive oil + butter", "milk or soy milk", "ghee", "wild leek", "lime", "Persian lime",
                "all-purpose flour")) {
            assertThat(FoodbIngredientIdentityCatalog.resolve(name)).as(name).isEmpty();
        }
    }

    private record ExpectedIdentity(String name, String foodId, String officialName, String publicId) {}
}
