package com.chefkix.culinary.features.recipe.dto.response;

import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

/** Minimal public catalog envelope consumed by the AI dish-search verifier. */
@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class PublicRecipeLookupResponse {
    private String id;
    private String title;
    private String recipeStatus;
    private String recipeVisibility;
}
