package com.chefkix.culinary.features.recipe.entity;

import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

/**
 * Reusable, source-scoped identity attached to an authored ingredient.
 * Resolution is deliberately fail-closed: aliases/forms never inherit FooDB IDs.
 */
@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class IngredientIdentity {
    private String catalogId;
    private String catalogVersion;
    private String resolution;
    private String nativeGraphNodeId;
    private String chefkixIdentityId;
    private String foodbFoodId;
    private String foodbOfficialName;
    private String foodbPublicId;
}
