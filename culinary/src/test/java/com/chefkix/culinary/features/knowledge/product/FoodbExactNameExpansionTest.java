package com.chefkix.culinary.features.knowledge.product;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.chefkix.culinary.features.recipe.service.RecipeIngredientIdentityResolver;
import org.junit.jupiter.api.DynamicTest;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.TestFactory;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import static org.assertj.core.api.Assertions.*;

class FoodbExactNameExpansionTest {
    @TestFactory
    List<DynamicTest> everyNewRecordPreservesSourceIdsAcrossPairAndRecipeConsumers() throws Exception {
        var input = getClass().getResourceAsStream(FoodbExactNameExpansion.RESOURCE);
        assertThat(input).isNotNull();
        var rows = new ObjectMapper().readTree(input).path("entries");
        assertThat(rows.size()).isEqualTo(335);
        var tests = new ArrayList<DynamicTest>();
        rows.forEach(row -> tests.add(DynamicTest.dynamicTest(row.path("name").asText(), () -> {
            String name = row.path("name").asText();
            var actual = FoodbIngredientIdentityCatalog.resolve(name).orElseThrow();
            assertThat(actual.foodId()).isEqualTo(row.path("foodId").asText());
            assertThat(actual.publicId()).isEqualTo(row.path("publicId").asText());
            assertThat(actual.officialName()).isEqualTo(row.path("officialName").asText());
            assertThat(actual.chefkixIdentityId()).isNull();
            assertThat(FoodbIngredientIdentityCatalog.resolve("  " + name.toUpperCase(Locale.ROOT) + "  "))
                    .contains(actual);
            var pair = FoodbIngredientIdentityCatalog.resolvePair("butter", name);
            assertThat(pair.status()).isEqualTo("resolved");
            assertThat(pair.originalFoodId()).isEqualTo("667");
            assertThat(pair.candidateFoodId()).isEqualTo(actual.foodId());
            assertThat(pair.candidateChefKixIdentityId()).isNull();
            assertThat(RecipeIngredientIdentityResolver.resolve(name).getFoodbFoodId()).isEqualTo(actual.foodId());
            assertThat(FoodbIngredientIdentityCatalog.resolve("chopped " + name)).isEmpty();
        })));
        return tests;
    }

    @Test
    void sourceIdAndPublicIdRemainDifferentAndPartialPairsRemainPartial() {
        var pair = FoodbIngredientIdentityCatalog.resolvePair("Cucumber", "Jicama");
        assertThat(pair.status()).isEqualTo("resolved");
        assertThat(pair.originalFoodId()).isEqualTo("65");
        assertThat(pair.candidateFoodId()).isEqualTo("520");
        assertThat(pair.candidateFoodPublicId()).isEqualTo("FOOD00509");
        assertThat(FoodbIngredientIdentityCatalog.resolve("green apple")).get()
                .extracting(FoodbIngredientIdentityCatalog.Identity::foodId).isEqualTo("992");
        var partial = FoodbIngredientIdentityCatalog.resolvePair("cucumber", "applesauce (unsweetened)");
        assertThat(partial.status()).isEqualTo("unresolved");
        assertThat(partial.originalFoodId()).isEqualTo("65");
        assertThat(partial.candidateFoodId()).isNull();
    }

    @Test
    void doesNotPromoteAliasesPreparationsTranslationsOrModelIds() {
        for (String name : List.of("salted butter", "salted_butter", "lemon juice", "lemon_juice",
                "milk", "applesauce", "daikon", "cucumbers", "green apple juice", "520", "FOOD00509",
                "cucumber + jicama", "dưa leo", "unknown ingredient")) {
            assertThat(FoodbIngredientIdentityCatalog.resolve(name)).as(name).isEmpty();
        }
        assertThat(FoodbIngredientIdentityCatalog.resolve(null)).isEmpty();
        assertThat(FoodbIngredientIdentityCatalog.resolve(" ")).isEmpty();
    }

    @Test
    void refusesModifiedArtifactInsteadOfReturningMappings() throws Exception {
        byte[] bytes = getClass().getResourceAsStream(FoodbExactNameExpansion.RESOURCE).readAllBytes();
        assertThat(FoodbExactNameExpansion.validate(bytes)).hasSize(335);
        bytes[bytes.length / 2] ^= 1;
        assertThatThrownBy(() -> FoodbExactNameExpansion.validate(bytes))
                .isInstanceOf(IllegalStateException.class).hasMessageContaining("digest mismatch");
        assertThatThrownBy(() -> FoodbExactNameExpansion.validate(new byte[0]))
                .isInstanceOf(IllegalStateException.class);
    }
}
