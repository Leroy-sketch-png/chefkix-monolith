package com.chefkix.culinary.features.recipe.controller;

import com.chefkix.culinary.api.RecipeProvider;
import com.chefkix.culinary.api.dto.RecipeSummaryInfo;
import com.chefkix.culinary.features.recipe.dto.response.PublicRecipeLookupResponse;
import com.chefkix.shared.dto.ApiResponse;
import com.chefkix.shared.exception.AppException;
import com.chefkix.shared.exception.ErrorCode;
import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/** Narrow guest-readable readback for AI catalog validation. */
@RestController
@RequestMapping("/recipes/public-summary")
@RequiredArgsConstructor
public class PublicRecipeSummaryController {

    private final RecipeProvider recipeProvider;

    @GetMapping("/{id}")
    public ApiResponse<PublicRecipeLookupResponse> getPublicSummary(@PathVariable String id) {
        RecipeSummaryInfo summary = recipeProvider.getPublicRecipeSummary(id);
        if (summary == null) {
            throw new AppException(ErrorCode.RECIPE_NOT_FOUND);
        }

        return ApiResponse.success(PublicRecipeLookupResponse.builder()
                .id(summary.getId())
                .title(summary.getTitle())
                .recipeStatus(summary.getRecipeStatus())
                .recipeVisibility(summary.getRecipeVisibility())
                .build());
    }
}
