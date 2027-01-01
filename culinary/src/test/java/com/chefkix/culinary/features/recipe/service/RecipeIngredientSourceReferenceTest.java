package com.chefkix.culinary.features.recipe.service;

import org.junit.jupiter.api.Test;

import static org.assertj.core.api.Assertions.assertThat;

class RecipeIngredientSourceReferenceTest {
    @Test
    void usesTheReviewedSourcePolicyWithoutPromotingHistoricalLimeToKeyLime() {
        var lime = RecipeIngredientIdentityResolver.resolve("Lime");
        assertThat(lime.getChefkixIdentityId()).isEqualTo("CKI-0040");
        assertThat(lime.getFoodbFoodId()).isNull();
        assertThat(lime.getFoodbOfficialName()).isNull();
        assertThat(lime.getFoodbPublicId()).isNull();
        assertThat(RecipeIngredientIdentityResolver.resolve("leeks").getFoodbFoodId()).isEqualTo("7");
        assertThat(RecipeIngredientIdentityResolver.resolve("butter").getFoodbFoodId()).isEqualTo("667");
    }

    @Test
    void graphAliasesAndPreparedFormsDoNotInheritAnUnqualifiedFoodIdentity() {
        assertThat(RecipeIngredientIdentityResolver.resolve("lemon juice").getFoodbFoodId()).isNull();
        assertThat(RecipeIngredientIdentityResolver.resolve("all-purpose flour").getFoodbFoodId()).isNull();
        assertThat(RecipeIngredientIdentityResolver.resolve("milk").getFoodbFoodId()).isNull();
    }
}
