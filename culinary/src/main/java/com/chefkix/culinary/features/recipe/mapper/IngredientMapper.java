package com.chefkix.culinary.features.recipe.mapper;

import com.chefkix.culinary.features.recipe.dto.request.IngredientRequest;
import com.chefkix.culinary.features.recipe.dto.response.IngredientResponse;
import com.chefkix.culinary.features.recipe.entity.Ingredient;
import com.chefkix.culinary.features.recipe.entity.IngredientIdentity;
import com.chefkix.culinary.features.recipe.dto.response.IngredientIdentityResponse;
import com.chefkix.culinary.features.recipe.service.RecipeIngredientIdentityResolver;
import com.chefkix.culinary.features.knowledge.product.GraphCkiCatalog;
import org.mapstruct.AfterMapping;
import org.mapstruct.Mapper;
import org.mapstruct.MappingTarget;

@Mapper(componentModel = "spring")
public interface IngredientMapper {
    Ingredient toIngredient(IngredientRequest request);

    IngredientResponse toIngredientResponse(Ingredient ingredient);

    @AfterMapping
    default void enrichIngredient(@MappingTarget Ingredient ingredient) {
        if (ingredient != null && ingredient.getIdentity() == null) {
            ingredient.setIdentity(RecipeIngredientIdentityResolver.resolve(ingredient.getName()));
        }
    }

    @AfterMapping
    default void enrichResponse(Ingredient ingredient, @MappingTarget IngredientResponse response) {
        // Persisted source IDs can outlive a reviewed mapping correction. Resolve
        // the current label for the response without mutating the stored entity.
        IngredientIdentity identity = ingredient == null ? null
                : RecipeIngredientIdentityResolver.resolve(ingredient.getName());
        if (identity != null) {
            var graph = GraphCkiCatalog.find(ingredient.getName()).orElse(null);
            response.setIdentity(IngredientIdentityResponse.builder()
                    .catalogId(identity.getCatalogId()).catalogVersion(identity.getCatalogVersion())
                    .resolution(identity.getResolution()).nativeGraphNodeId(identity.getNativeGraphNodeId())
                    .chefkixIdentityId(identity.getChefkixIdentityId()).foodbFoodId(identity.getFoodbFoodId())
                    .foodbOfficialName(identity.getFoodbOfficialName()).foodbPublicId(identity.getFoodbPublicId())
                    .graphCkiId(graph == null ? null : graph.ckiId())
                    .graphCkiStatus(graph == null ? null : graph.status()).build());
        }
    }
}
