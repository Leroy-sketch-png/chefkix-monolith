package com.chefkix.culinary.features.recipe.dto.response;

import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class IngredientIdentityResponse {
    private String catalogId;
    private String catalogVersion;
    private String resolution;
    private String nativeGraphNodeId;
    private String chefkixIdentityId;
    private String foodbFoodId;
    private String foodbOfficialName;
    private String foodbPublicId;
    /** Exact graph-node identity, when the graph contains this label. */
    private String graphCkiId;
    private String graphCkiStatus;
}
