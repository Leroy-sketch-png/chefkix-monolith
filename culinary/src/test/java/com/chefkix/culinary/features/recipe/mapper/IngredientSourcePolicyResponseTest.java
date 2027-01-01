package com.chefkix.culinary.features.recipe.mapper;

import com.chefkix.culinary.features.recipe.entity.Ingredient;
import com.chefkix.culinary.features.recipe.entity.IngredientIdentity;
import org.junit.jupiter.api.Test;
import org.mapstruct.factory.Mappers;

import static org.assertj.core.api.Assertions.assertThat;

class IngredientSourcePolicyResponseTest {
    private final IngredientMapper mapper = Mappers.getMapper(IngredientMapper.class);

    @Test
    void oldStoredLimeIdCannotBypassCurrentSpeciesPolicyOnRead() {
        var stored = IngredientIdentity.builder().chefkixIdentityId("CKI-0040")
                .foodbFoodId("53").foodbOfficialName("Lime").foodbPublicId("FOOD00053").build();
        var ingredient = new Ingredient();
        ingredient.setName("Lime");
        ingredient.setIdentity(stored);

        var response = mapper.toIngredientResponse(ingredient);

        assertThat(response.getIdentity().getChefkixIdentityId()).isEqualTo("CKI-0040");
        assertThat(response.getIdentity().getFoodbFoodId()).isNull();
        assertThat(response.getIdentity().getFoodbOfficialName()).isNull();
        assertThat(response.getIdentity().getFoodbPublicId()).isNull();
        assertThat(ingredient.getIdentity()).isSameAs(stored);
        assertThat(stored.getFoodbFoodId()).isEqualTo("53");
    }

    @Test
    void missingOrStaleStoredReferencesUseTheCurrentLabelWithoutChangingIt() {
        var ingredient = new Ingredient();
        ingredient.setName("butter");
        ingredient.setIdentity(IngredientIdentity.builder().foodbFoodId("632").build());
        assertThat(mapper.toIngredientResponse(ingredient).getIdentity().getFoodbFoodId()).isEqualTo("667");
        assertThat(ingredient.getIdentity().getFoodbFoodId()).isEqualTo("632");

        ingredient.setName("lemon juice");
        assertThat(mapper.toIngredientResponse(ingredient).getIdentity().getFoodbFoodId()).isNull();
        ingredient.setName("leeks");
        ingredient.setIdentity(null);
        assertThat(mapper.toIngredientResponse(ingredient).getIdentity().getFoodbFoodId()).isEqualTo("7");
    }
}
