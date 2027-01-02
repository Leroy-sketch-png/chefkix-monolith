package com.chefkix.culinary.features.recipe.service;

import com.chefkix.culinary.features.recipe.dto.request.IngredientRequest;
import com.chefkix.culinary.features.recipe.mapper.IngredientMapper;
import org.mapstruct.factory.Mappers;
import org.junit.jupiter.api.Test;

import static org.assertj.core.api.Assertions.assertThat;

class RecipeIngredientIdentityResolverTest {
    @Test
    void keepsExactFooDbOnlyForCanonicalNames() {
        var butter = RecipeIngredientIdentityResolver.resolve("Butter");
        var alias = RecipeIngredientIdentityResolver.resolve("salted butter");
        var form = RecipeIngredientIdentityResolver.resolve("lemon juice");

        assertThat(butter.getResolution()).isEqualTo("canonical");
        assertThat(butter.getChefkixIdentityId()).isEqualTo("CKI-0008");
        assertThat(butter.getFoodbFoodId()).isEqualTo("667");
        assertThat(alias.getResolution()).isEqualTo("graph_alias_only");
        assertThat(alias.getChefkixIdentityId()).isEqualTo("CKI-0008");
        assertThat(alias.getFoodbFoodId()).isNull();
        assertThat(form.getResolution()).isEqualTo("form_variant");
        assertThat(form.getChefkixIdentityId()).isEqualTo("CKI-0039");
        assertThat(form.getFoodbFoodId()).isNull();
    }

    @Test
    void preservesUnknownAndAmbiguousAsNonIdentities() {
        var unknown = RecipeIngredientIdentityResolver.resolve("cơm");
        var blank = RecipeIngredientIdentityResolver.resolve("  ");

        assertThat(unknown.getResolution()).isEqualTo("unknown");
        assertThat(unknown.getChefkixIdentityId()).isNull();
        assertThat(unknown.getFoodbFoodId()).isNull();
        assertThat(blank.getResolution()).isEqualTo("unknown");
        assertThat(blank.getChefkixIdentityId()).isNull();
    }

    @Test
    void keepsNativeIdentitySeparateFromTheExplicitFoodbSourceReference() {
        var cabbage = RecipeIngredientIdentityResolver.resolve("Cabbage");

        assertThat(cabbage.getResolution()).isEqualTo("native_exact");
        assertThat(cabbage.getNativeGraphNodeId()).isEqualTo("823");
        assertThat(cabbage.getChefkixIdentityId()).isNull();
        assertThat(cabbage.getFoodbFoodId()).isEqualTo("881");
        assertThat(cabbage.getFoodbPublicId()).isEqualTo("FOOD00851");
    }

    @Test
    void carriesResolutionFromRecipeIngestionThroughResponseMapping() {
        var mapper = Mappers.getMapper(IngredientMapper.class);
        var ingredient = mapper.toIngredient(IngredientRequest.builder()
                .name("Butter")
                .quantity("100")
                .unit("g")
                .build());

        assertThat(ingredient.getIdentity().getResolution()).isEqualTo("canonical");
        var response = mapper.toIngredientResponse(ingredient);
        assertThat(response.getIdentity().getChefkixIdentityId()).isEqualTo("CKI-0008");
        assertThat(response.getIdentity().getFoodbFoodId()).isEqualTo("667");
        assertThat(response.getIdentity().getGraphCkiId()).isEqualTo("CKI-0008");
        assertThat(response.getQuantity()).isEqualTo("100");
        assertThat(response.getUnit()).isEqualTo("g");
    }

    @Test
    void exposesTheSpecificGraphFormWithoutChangingTheLegacySourceIdentity() {
        var mapper = Mappers.getMapper(IngredientMapper.class);
        var response = mapper.toIngredientResponse(new com.chefkix.culinary.features.recipe.entity.Ingredient(
                "Basmati rice", "1", "cup"));
        assertThat(response.getIdentity().getChefkixIdentityId()).isEqualTo("CKI-0058");
        assertThat(response.getIdentity().getGraphCkiId()).isEqualTo("CKI-0096");
        assertThat(response.getIdentity().getGraphCkiStatus()).isEqualTo("proposed_new");
        assertThat(response.getIdentity().getFoodbFoodId()).isNull();
    }
}
