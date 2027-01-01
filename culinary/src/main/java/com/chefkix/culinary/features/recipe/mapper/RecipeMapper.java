package com.chefkix.culinary.features.recipe.mapper;

import com.chefkix.culinary.features.recipe.dto.request.RecipeRequest;
import com.chefkix.culinary.features.recipe.dto.response.RecipeDetailResponse;
import com.chefkix.culinary.features.recipe.dto.response.RecipeSummaryResponse;
import com.chefkix.culinary.features.report.dto.internal.InternalCreatorInsightsResponse;
import com.chefkix.culinary.features.recipe.entity.Recipe;
import org.mapstruct.*;

@Mapper(componentModel = "spring",
        uses = {IngredientMapper.class, StepMapper.class},
        nullValuePropertyMappingStrategy = NullValuePropertyMappingStrategy.IGNORE,
        nullValueCheckStrategy = NullValueCheckStrategy.ALWAYS,
        collectionMappingStrategy = CollectionMappingStrategy.ADDER_PREFERRED)
public interface RecipeMapper {

    @Named("consistentQualityScore")
    default Integer consistentQualityScore(Recipe recipe) {
        return recipe.getQualityTier() != null && recipe.getQualityTier().matchesScore(recipe.getQualityScore())
                ? recipe.getQualityScore() : null;
    }

    @Named("consistentQualityTier")
    default String consistentQualityTier(Recipe recipe) {
        return consistentQualityScore(recipe) == null ? null : recipe.getQualityTier().name();
    }

    Recipe toRecipe(RecipeRequest request);
    @Mapping(target = "recipeStatus", source = "status")
    @Mapping(target = "author", expression = "java(com.chefkix.culinary.features.recipe.service.PlatformEditorialAuthor.response(recipe))")
    @Mapping(target = "qualityScore", source = "recipe", qualifiedByName = "consistentQualityScore")
    @Mapping(target = "qualityTier", source = "recipe", qualifiedByName = "consistentQualityTier")
    RecipeDetailResponse toRecipeDetailResponse(Recipe recipe);
    @Mapping(target = "author", expression = "java(com.chefkix.culinary.features.recipe.service.PlatformEditorialAuthor.response(recipe))")
    @Mapping(target = "qualityScore", source = "recipe", qualifiedByName = "consistentQualityScore")
    @Mapping(target = "qualityTier", source = "recipe", qualifiedByName = "consistentQualityTier")
    RecipeSummaryResponse toRecipeSummaryResponse(Recipe recipe);

    @Mapping(target = "steps", ignore = true)
    @Mapping(target = "fullIngredientList", ignore = true)
    void updateRecipeFromRequest(@MappingTarget Recipe recipe, RecipeRequest request);

    @Mapping(target = "xpGenerated", source = "creatorXpEarned")
    @Mapping(target = "coverImageUrl", expression = "java(extractFirstImage(recipe))")
    @Mapping(target = "difficulty", expression = "java(mapDifficulty(recipe))")
    InternalCreatorInsightsResponse.TopRecipeDto toRecipeDto(Recipe recipe);

    /**
     */
    default String extractFirstImage(Recipe recipe) {
        if (recipe.getCoverImageUrl() == null || recipe.getCoverImageUrl().isEmpty()) {
            return null;
        }
        return recipe.getCoverImageUrl().get(0);
    }

    /**
     */
    default String mapDifficulty(Recipe recipe) {
        if (recipe.getDifficulty() == null) {
            return null;
        }
        return recipe.getDifficulty().getValue();
    }
}
