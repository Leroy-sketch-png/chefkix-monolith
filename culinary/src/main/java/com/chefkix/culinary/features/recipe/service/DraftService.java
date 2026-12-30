package com.chefkix.culinary.features.recipe.service;

import com.chefkix.culinary.features.recipe.dto.request.RecipePublishRequest;
import com.chefkix.culinary.features.recipe.dto.request.RecipeRequest;
import com.chefkix.culinary.common.dto.response.AuthorResponse;
import com.chefkix.culinary.features.recipe.dto.response.RecipeDetailResponse;
import com.chefkix.culinary.features.recipe.dto.response.RecipePublishResponse;
import com.chefkix.culinary.features.recipe.dto.response.RecipeSummaryResponse;
import com.chefkix.culinary.features.recipe.entity.Ingredient;
import com.chefkix.culinary.features.recipe.entity.Recipe;
import com.chefkix.culinary.features.recipe.entity.Step;
import com.chefkix.culinary.features.recipe.entity.StepVariation;
import com.chefkix.culinary.common.enums.RecipeStatus;
import com.chefkix.culinary.features.ai.service.AiIntegrationService;
import com.chefkix.shared.exception.AppException;
import com.chefkix.shared.exception.ErrorCode;
import com.chefkix.identity.api.EditorialAuthorVerifier;
import org.springframework.security.access.prepost.PreAuthorize;
import com.chefkix.culinary.common.enums.RecipeVisibility;
import com.chefkix.culinary.common.helper.AsyncHelper;
import com.chefkix.culinary.features.recipe.events.RecipeIndexEvent;
import com.chefkix.culinary.features.recipe.mapper.IngredientMapper;
import com.chefkix.culinary.features.recipe.mapper.RecipeMapper;
import com.chefkix.culinary.features.recipe.mapper.StepMapper;
import com.chefkix.culinary.features.recipe.repository.RecipeRepository;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.context.ApplicationEventPublisher;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.dao.OptimisticLockingFailureException;
import org.springframework.util.StringUtils;

import java.time.Instant;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.concurrent.CompletableFuture;

@Service
@RequiredArgsConstructor
@Slf4j
public class DraftService {

    private final RecipeRepository recipeRepository;
    private final RecipeMapper mapper;
    private final StepMapper stepMapper;
    private final IngredientMapper ingredientMapper;
    private final AsyncHelper asyncHelper;
    private final AiIntegrationService aiIntegrationService;
    private final ApplicationEventPublisher eventPublisher;
    @org.springframework.beans.factory.annotation.Autowired
    private EditorialAuthorVerifier editorialAuthors;

    @Transactional
    public RecipeDetailResponse createDraft() {
        String userId = SecurityContextHolder.getContext().getAuthentication().getName();

        CompletableFuture<AuthorResponse> authorFuture = asyncHelper.getProfileAsync(userId);

        Recipe draft = Recipe.builder()
                .userId(userId)
.status(RecipeStatus.DRAFT)
                .createdAt(Instant.now())
                .updatedAt(Instant.now())

                .coverImageUrl(new ArrayList<>())
                .fullIngredientList(new ArrayList<>())
                .steps(new ArrayList<>())

                .likeCount(0)
                .cookCount(0)
                .build();

        draft = recipeRepository.save(draft);

        RecipeDetailResponse response = mapper.toRecipeDetailResponse(draft);
        response.setRecipeStatus(RecipeStatus.DRAFT);

        response.setAuthor(authorFuture.join());

        response.setIsLiked(false);
        response.setIsSaved(false);

        return response;
    }

    @Transactional
    public RecipeDetailResponse autoSaveDraft(String id, RecipeRequest request) {
        Recipe recipe = recipeRepository.findById(id)
                .orElseThrow(() -> new AppException(ErrorCode.RECIPE_NOT_FOUND));

        String currentUserId = SecurityContextHolder.getContext().getAuthentication().getName();
        if (!recipe.getUserId().equals(currentUserId)) {
            throw new AppException(ErrorCode.UNAUTHORIZED);
        }

        if (recipe.getStatus() != RecipeStatus.DRAFT) {
            throw new AppException(ErrorCode.INVALID_ACTION);
        }

        mapper.updateRecipeFromRequest(recipe, request);

        if (request.getSteps() != null) {
            var newSteps = request.getSteps().stream()
                    .map(stepMapper::toStep)
                    .toList();
            recipe.getSteps().clear();
            recipe.getSteps().addAll(newSteps);
            log.debug("Updated {} steps for draft {}", newSteps.size(), id);
        }

        if (request.getFullIngredientList() != null) {
            var newIngredients = request.getFullIngredientList().stream()
                    .map(ingredientMapper::toIngredient)
                    .toList();
            recipe.getFullIngredientList().clear();
            recipe.getFullIngredientList().addAll(newIngredients);
            log.debug("Updated {} ingredients for draft {}", newIngredients.size(), id);
        }

        recipe.setUpdatedAt(Instant.now());

        try {
            recipe = recipeRepository.save(recipe);
        } catch (OptimisticLockingFailureException e) {
            log.warn("[DRAFT_AUTOSAVE] Concurrent update conflict for draft {}: {}", id, e.getMessage());
            throw new AppException(ErrorCode.RECIPE_CONCURRENT_UPDATE);
        }

        return mapper.toRecipeDetailResponse(recipe);
    }

    public List<RecipeSummaryResponse> getMyDrafts() {
        String currentUserId = SecurityContextHolder.getContext().getAuthentication().getName();

        CompletableFuture<AuthorResponse> authorFuture = asyncHelper.getProfileAsync(currentUserId);

        List<Recipe> drafts = recipeRepository
                .findByUserIdAndStatusOrderByUpdatedAtDesc(currentUserId, RecipeStatus.DRAFT);

        if (drafts.isEmpty()) {
            return Collections.emptyList();
        }

        AuthorResponse authorProfile = authorFuture.join();

        return drafts.stream()
                .map(draft -> {
                    RecipeSummaryResponse response = mapper.toRecipeSummaryResponse(draft);

                    if (authorProfile != null) {
                        response.setAuthor(AuthorResponse.builder()
                                .userId(authorProfile.getUserId())
                                .displayName(authorProfile.getDisplayName())
                                .avatarUrl(authorProfile.getAvatarUrl())
                                .username(authorProfile.getUsername())
                                .verified(authorProfile.isVerified())
                                .build());
                    } else {
                        response.setAuthor(AuthorResponse.builder()
                                .userId(currentUserId)
                                .displayName("Me")
                                .build());
                    }

                    return response;
                })
                .toList();
    }

    public void discardDraft(String id) {
        Recipe recipe = recipeRepository.findById(id)
                .orElseThrow(() -> new AppException(ErrorCode.RECIPE_NOT_FOUND));

        String currentUserId = SecurityContextHolder.getContext().getAuthentication().getName();

        if (!recipe.getUserId().equals(currentUserId)) {
            throw new AppException(ErrorCode.UNAUTHORIZED);
        }

        if (recipe.getStatus() != RecipeStatus.DRAFT) {
            throw new AppException(ErrorCode.INVALID_ACTION);
        }

        recipeRepository.delete(recipe);
    }

    @Transactional
    public RecipePublishResponse publishRecipe(String id, RecipePublishRequest request) {
        String currentUserId = SecurityContextHolder.getContext().getAuthentication().getName();

        Recipe recipe = recipeRepository.findById(id)
                .orElseThrow(() -> new AppException(ErrorCode.RECIPE_NOT_FOUND));

        if (!recipe.getUserId().equals(currentUserId)) {
            throw new AppException(ErrorCode.UNAUTHORIZED);
        }

        return publishValidated(recipe, request, false);
    }

    /** Administrative first-party publication. Never impersonates the editorial author. */
    @Transactional
    @PreAuthorize("hasAuthority('ROLE_ADMIN') or @localEditorialAccess.isAuthorized(authentication)")
    public RecipePublishResponse publishEditorialRecipe(String id, String authorId) {
        if (!editorialAuthors.isEditorialAuthor(authorId)) throw new AppException(ErrorCode.UNAUTHORIZED);
        Recipe recipe = recipeRepository.findById(id)
                .orElseThrow(() -> new AppException(ErrorCode.RECIPE_NOT_FOUND));
        if (!authorId.equals(recipe.getUserId()) || recipe.getEditorialSourceKey() == null
                || recipe.getEditorialPayloadHash() == null || recipe.getStatus() != RecipeStatus.DRAFT) {
            throw new AppException(ErrorCode.INVALID_ACTION);
        }
        RecipePublishRequest request = new RecipePublishRequest();
        request.setVisibility(RecipeVisibility.PUBLIC);
        return publishValidated(recipe, request, true);
    }

    /** Read-only preflight using the publication safety gates without provider fallback. */
    @PreAuthorize("hasAuthority('ROLE_ADMIN') or @localEditorialAccess.isAuthorized(authentication)")
    public void checkEditorialRecipe(Recipe recipe) {
        validateMandatoryFields(recipe);
        aiIntegrationService.validateRecipeForPublish(recipe, true);
        aiIntegrationService.moderateRecipeContent(recipe, true);
    }

    private RecipePublishResponse publishValidated(Recipe recipe, RecipePublishRequest request, boolean rulesOnly) {

        validateMandatoryFields(recipe);

        if (rulesOnly) {
            aiIntegrationService.validateRecipeForPublish(recipe, true);
            aiIntegrationService.moderateRecipeContent(recipe, true);
        } else {
            aiIntegrationService.validateRecipeForPublish(recipe);
            aiIntegrationService.moderateRecipeContent(recipe);
        }

        aiIntegrationService.scoreRecipeQuality(recipe);

        recipe.setStatus(RecipeStatus.PUBLISHED);
        recipe.setPublishedAt(Instant.now());
        recipe.setRecipeVisibility(request.getVisibility());
        recipe.setUpdatedAt(Instant.now());

        if (recipe.getLikeCount() == 0) recipe.setLikeCount(0);

        var savedRecipe = recipeRepository.save(recipe);

        eventPublisher.publishEvent(RecipeIndexEvent.index(savedRecipe));

        log.info("Recipe {} published successfully", recipe.getId());

        return RecipePublishResponse.builder()
                .moderationStatus(savedRecipe.getStatus())
                .isPublished(true)
                .qualityScore(savedRecipe.getQualityScore())
                .qualityTier(savedRecipe.getQualityTier())
                .build();
    }

    /**
     */
    @Transactional
    public RecipeDetailResponse duplicateDraft(String sourceId) {
        String userId = SecurityContextHolder.getContext().getAuthentication().getName();

        Recipe source = recipeRepository.findById(sourceId)
                .orElseThrow(() -> new AppException(ErrorCode.RECIPE_NOT_FOUND));

        if (!source.getUserId().equals(userId)) {
            throw new AppException(ErrorCode.UNAUTHORIZED);
        }

        Recipe duplicate = Recipe.builder()
                .userId(userId)
                .status(RecipeStatus.DRAFT)
                .createdAt(Instant.now())
                .updatedAt(Instant.now())
                .publishedAt(null)
                .recipeVisibility(null)
                .title(source.getTitle() != null ? source.getTitle() + " (Copy)" : "Untitled (Copy)")
                .description(source.getDescription())
                .difficulty(source.getDifficulty())
                .prepTimeMinutes(source.getPrepTimeMinutes())
                .cookTimeMinutes(source.getCookTimeMinutes())
                .totalTimeMinutes(source.getTotalTimeMinutes())
                .servings(source.getServings())
                .cuisineType(source.getCuisineType())
                .caloriesPerServing(source.getCaloriesPerServing())
                .coverImageUrl(source.getCoverImageUrl() != null ? new ArrayList<>(source.getCoverImageUrl()) : new ArrayList<>())
                .videoUrl(source.getVideoUrl() != null ? new ArrayList<>(source.getVideoUrl()) : new ArrayList<>())
                .dietaryTags(source.getDietaryTags() != null ? new ArrayList<>(source.getDietaryTags()) : new ArrayList<>())
                .skillTags(source.getSkillTags() != null ? new ArrayList<>(source.getSkillTags()) : new ArrayList<>())
                .rewardBadges(source.getRewardBadges() != null ? new ArrayList<>(source.getRewardBadges()) : new ArrayList<>())
                .fullIngredientList(deepCopyIngredients(source.getFullIngredientList()))
                .steps(deepCopySteps(source.getSteps()))
                .xpReward(source.getXpReward())
                .difficultyMultiplier(source.getDifficultyMultiplier())
                .xpBreakdown(source.getXpBreakdown())
                .validation(source.getValidation())
                .enrichment(source.getEnrichment())
                .likeCount(0)
                .saveCount(0)
                .viewCount(0)
                .cookCount(0)
                .masteredByCount(0)
                .averageRating(0.0)
                .creatorXpEarned(0)
                .trendingScore(0.0)
                .build();

        duplicate = recipeRepository.save(duplicate);

        CompletableFuture<AuthorResponse> authorFuture = asyncHelper.getProfileAsync(userId);
        RecipeDetailResponse response = mapper.toRecipeDetailResponse(duplicate);
        response.setAuthor(authorFuture.join());
        response.setIsLiked(false);
        response.setIsSaved(false);

        log.info("Recipe {} duplicated as new draft {} by user {}", sourceId, duplicate.getId(), userId);

        return response;
    }

    private List<Ingredient> deepCopyIngredients(List<Ingredient> source) {
        if (source == null || source.isEmpty()) return new ArrayList<>();
        return source.stream().map(i -> {
            Ingredient copy = new Ingredient();
            copy.setName(i.getName());
            copy.setQuantity(i.getQuantity());
            copy.setUnit(i.getUnit());
            copy.setIdentity(RecipeIngredientIdentityResolver.resolve(i.getName()));
            return copy;
        }).collect(java.util.stream.Collectors.toList());
    }

    private List<Step> deepCopySteps(List<Step> source) {
        if (source == null || source.isEmpty()) return new ArrayList<>();
        return source.stream().map(s -> {
            Step copy = new Step();
            copy.setStepNumber(s.getStepNumber());
            copy.setTitle(s.getTitle());
            copy.setDescription(s.getDescription());
            copy.setAction(s.getAction());
            copy.setTimerSeconds(s.getTimerSeconds());
            copy.setImageUrl(s.getImageUrl());
            copy.setTips(s.getTips());
            copy.setIngredients(s.getIngredients() != null ? deepCopyIngredients(s.getIngredients()) : null);
            copy.setChefTip(s.getChefTip());
            copy.setTechniqueExplanation(s.getTechniqueExplanation());
            copy.setCommonMistake(s.getCommonMistake());
            copy.setEstimatedHandsOnTime(s.getEstimatedHandsOnTime());
            copy.setEquipmentNeeded(s.getEquipmentNeeded() != null ? new ArrayList<>(s.getEquipmentNeeded()) : null);
            copy.setVisualCues(s.getVisualCues());
            copy.setVariations(s.getVariations() != null
                    ? s.getVariations().stream().map(this::deepCopyVariation).toList()
                    : null);
            return copy;
        }).collect(java.util.stream.Collectors.toList());
    }

    private StepVariation deepCopyVariation(StepVariation source) {
        StepVariation copy = new StepVariation();
        copy.setId(source.getId());
        copy.setOriginalForm(source.getOriginalForm());
        copy.setAlternativeForm(source.getAlternativeForm());
        copy.setInstruction(source.getInstruction());
        return copy;
    }

    /**
     */
    private void validateMandatoryFields(Recipe recipe) {
        List<String> errors = new ArrayList<>();

        if (!StringUtils.hasText(recipe.getTitle())) {
            errors.add("Title is required");
        }

        if (recipe.getCoverImageUrl() == null || recipe.getCoverImageUrl().isEmpty()) {
            errors.add("At least one cover image is required");
        }

        if (recipe.getFullIngredientList() == null || recipe.getFullIngredientList().isEmpty()) {
            errors.add("Ingredient list cannot be empty");
        }

        if (recipe.getSteps() == null || recipe.getSteps().isEmpty()) {
            errors.add("At least one cooking step is required");
        } else {
            for (int stepIndex = 0; stepIndex < recipe.getSteps().size(); stepIndex++) {
                Step step = recipe.getSteps().get(stepIndex);
                if (step.getVariations() == null) continue;
                for (int variationIndex = 0; variationIndex < step.getVariations().size(); variationIndex++) {
                    StepVariation variation = step.getVariations().get(variationIndex);
                    if (variation == null
                            || !StringUtils.hasText(variation.getId())
                            || !StringUtils.hasText(variation.getOriginalForm())
                            || !StringUtils.hasText(variation.getAlternativeForm())
                            || !StringUtils.hasText(variation.getInstruction())) {
                        errors.add("Step " + (stepIndex + 1) + " variation " + (variationIndex + 1)
                                + " must include both ingredient forms and its instruction");
                    }
                }
            }
        }

        if (recipe.getServings() <= 0) {
            errors.add("Servings must be greater than 0");
        }

        if (!errors.isEmpty()) {
            log.warn("Draft {} failed mandatory validation: {}", recipe.getId(), errors);
            throw new AppException(ErrorCode.DRAFT_VALIDATION_FAILED, String.join("; ", errors));
        }
    }
}
