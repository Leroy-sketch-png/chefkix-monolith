package com.chefkix.culinary.features.recipe.service;

import com.chefkix.culinary.common.dto.query.RecipeSearchQuery;
import com.chefkix.culinary.common.dto.response.AuthorResponse;
import com.chefkix.culinary.features.report.dto.internal.InternalCreatorInsightsResponse;
import com.chefkix.culinary.features.recipe.dto.request.RecipeRequest;
import com.chefkix.culinary.features.recipe.dto.response.CreatorPerformanceResponse;
import com.chefkix.culinary.features.recipe.dto.response.RecentCookResponse;
import com.chefkix.culinary.features.recipe.dto.response.RecommendationResponse;
import com.chefkix.culinary.features.recipe.dto.response.RecipeDetailResponse;
import com.chefkix.culinary.features.recipe.dto.response.RecipeSocialProofResponse;
import com.chefkix.culinary.features.recipe.dto.response.RecipeSummaryResponse;
import com.chefkix.culinary.features.recipe.dto.response.StepHeatmapResponse;
import com.chefkix.culinary.features.recipe.entity.Recipe;
import com.chefkix.culinary.common.enums.RecipeStatus;
import com.chefkix.culinary.common.enums.RecipeVisibility;
import com.chefkix.shared.exception.AppException;
import com.chefkix.shared.exception.ErrorCode;
import com.chefkix.culinary.common.helper.AsyncHelper;
import com.chefkix.culinary.common.helper.RecipeHelper;
import com.chefkix.culinary.features.recipe.events.RecipeIndexEvent;
import com.chefkix.culinary.features.recipe.mapper.RecipeMapper;
import com.chefkix.culinary.features.recipe.repository.RecipeRepository;
import com.chefkix.culinary.features.recipe.repository.projection.CreatorInsightsRecipeProjection;
import com.chefkix.culinary.features.recipe.repository.TonightsPickRedisRepository;
import com.chefkix.identity.api.ProfileProvider;
import org.springframework.context.ApplicationEventPublisher;
import com.chefkix.culinary.features.interaction.service.InteractionService;
import com.chefkix.culinary.features.session.repository.CookingSessionRepository;
import com.chefkix.culinary.features.session.entity.CookingSession;
import com.chefkix.culinary.common.enums.SessionStatus;
import com.chefkix.culinary.common.enums.Difficulty;
import com.chefkix.culinary.common.enums.TimerEventType;
import com.chefkix.identity.api.dto.BasicProfileInfo;
import lombok.AccessLevel;
import lombok.RequiredArgsConstructor;
import lombok.experimental.FieldDefaults;
import lombok.extern.slf4j.Slf4j;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Pageable;
import org.springframework.data.domain.Sort;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.dao.OptimisticLockingFailureException;

import java.time.Duration;
import java.time.LocalDate;
import java.time.ZoneOffset;
import java.time.ZonedDateTime;
import java.util.*;
import java.util.concurrent.CompletableFuture;
import java.util.stream.Collectors;

@Service
@Slf4j
@RequiredArgsConstructor
@FieldDefaults(level = AccessLevel.PRIVATE, makeFinal = true)
public class RecipeService {

    private static final int MIN_SESSIONS_FOR_STRUGGLE = 3;
    private static final double SKIP_RATE_THRESHOLD = 30.0;
    private static final double COMPLETION_RATE_THRESHOLD = 60.0;
    private static final String DELETED_USER_DISPLAY_NAME = "Deleted User";

    AsyncHelper asyncHelper;
    ProfileProvider profileProvider;
    RecipeMapper recipeMapper;
    RecipeRepository recipeRepository;
    RecipeHelper recipeHelper;
    InteractionService interactionService;
    CookingSessionRepository cookingSessionRepository;
    TonightsPickRedisRepository tonightsPickRedisRepository;
    ApplicationEventPublisher eventPublisher;

    @Transactional
    public RecipeDetailResponse updateRecipe(String recipeId, RecipeRequest request) {
        String currentUserId = SecurityContextHolder.getContext().getAuthentication().getName();
        log.info("[RECIPE_UPDATE] User {} requested update for recipe {}", currentUserId, recipeId);

        try {
            CompletableFuture<AuthorResponse> authorFuture = asyncHelper.getProfileAsync(currentUserId);

            Recipe existingRecipe = recipeRepository.findById(recipeId)
                    .orElseThrow(() -> new AppException(ErrorCode.RECIPE_NOT_FOUND));

            if (currentUserId == null || !currentUserId.equals(existingRecipe.getUserId())) {
                throw new AppException(ErrorCode.UNAUTHORIZED);
            }

            if (existingRecipe.getStatus() != RecipeStatus.DRAFT) {
                throw new AppException(ErrorCode.INVALID_ACTION);
            }

            recipeMapper.updateRecipeFromRequest(existingRecipe, request);


            authorFuture.join();
            existingRecipe = recipeRepository.save(existingRecipe);

            RecipeDetailResponse response = recipeMapper.toRecipeDetailResponse(existingRecipe);
            response.setAuthor(authorFuture.get());

            response.setIsLiked(interactionService.isLiked(recipeId, currentUserId));
            response.setIsSaved(interactionService.isSaved(recipeId, currentUserId));

            return response;

        } catch (AppException e) {
            throw e;
        } catch (OptimisticLockingFailureException e) {
            log.warn("[RECIPE_UPDATE] Concurrent update detected for recipe {}: {}", recipeId, e.getMessage());
            throw new AppException(ErrorCode.RECIPE_CONCURRENT_UPDATE);
        } catch (Exception e) {
            log.error("[RECIPE_UPDATE] Failed to update recipe ({})",
                    e.getClass().getSimpleName());
            throw new AppException(ErrorCode.INTERNAL_SERVER_ERROR, "Failed to update recipe");
        }
    }


    @Transactional
    public void deleteRecipe(String recipeId) {
        String currentUserId = SecurityContextHolder.getContext().getAuthentication().getName();

        Recipe recipe = recipeRepository.findById(recipeId)
                .orElseThrow(() -> new AppException(ErrorCode.RECIPE_NOT_FOUND));

        if (currentUserId == null || !currentUserId.equals(recipe.getUserId())) {
            throw new AppException(ErrorCode.UNAUTHORIZED);
        }

        long activeSessions = cookingSessionRepository.countByRecipeIdAndStatus(recipeId, SessionStatus.IN_PROGRESS)
                + cookingSessionRepository.countByRecipeIdAndStatus(recipeId, SessionStatus.PAUSED);
        if (activeSessions > 0) {
            throw new AppException(ErrorCode.INVALID_REQUEST);
        }

        recipe.setStatus(RecipeStatus.ARCHIVED);
        recipeRepository.save(recipe);
        eventPublisher.publishEvent(RecipeIndexEvent.remove(recipeId));
        log.info("[RECIPE_DELETE] User {} archived recipe {}", currentUserId, recipeId);
    }

    public RecipeDetailResponse getRecipeById(String recipeId) {
        var authentication = SecurityContextHolder.getContext().getAuthentication();
        String viewerId = authentication == null ? null : authentication.getName();

        Recipe recipe = recipeRepository.findById(recipeId)
                .orElseThrow(() -> new AppException(ErrorCode.RECIPE_NOT_FOUND));

        requireVisible(recipe, viewerId);

        AuthorResponse platformAuthor = PlatformEditorialAuthor.response(recipe);
        CompletableFuture<AuthorResponse> authorFuture = platformAuthor != null
                ? CompletableFuture.completedFuture(platformAuthor)
                : recipe.getUserId() == null ? CompletableFuture.completedFuture(
                        AuthorResponse.builder().displayName("Unknown Chef").build())
                : asyncHelper.getProfileAsync(recipe.getUserId())
                .exceptionally(ex -> {
                    log.error("[AUTHOR] Failed to fetch profile ({})",
                            ex.getClass().getSimpleName());
                    return AuthorResponse.builder().userId(recipe.getUserId()).displayName("Unknown Chef").build();
                });

        boolean isLiked = false;
        boolean isSaved = false;

        if (viewerId != null && !viewerId.isBlank() && !"anonymousUser".equals(viewerId)) {
            isLiked = interactionService.isLiked(recipeId, viewerId);
            isSaved = interactionService.isSaved(recipeId, viewerId);
        }

        RecipeDetailResponse response = recipeMapper.toRecipeDetailResponse(recipe);
        response.setAuthor(authorFuture.join());
        response.setIsLiked(isLiked);
        response.setIsSaved(isSaved);

        recipeHelper.incrementRecipeStats(recipeId, Map.of("viewCount", 1));

        return response;
    }

    private void requireVisible(Recipe recipe, String viewerId) {
        boolean signedIn = viewerId != null && !viewerId.isBlank() && !"anonymousUser".equals(viewerId);
        if (signedIn && viewerId.equals(recipe.getUserId())) return;
        if (recipe.getStatus() == RecipeStatus.PUBLISHED) {
            if (recipe.getRecipeVisibility() == RecipeVisibility.PUBLIC) return;
            if (signedIn && recipe.getUserId() != null && recipe.getRecipeVisibility() == RecipeVisibility.FRIENDS_ONLY) {
                var friends = profileProvider.getFriendIds(viewerId);
                if (friends != null && friends.contains(recipe.getUserId())) return;
            }
        }
        throw new AppException(ErrorCode.RECIPE_NOT_FOUND);
    }

    public Page<RecipeDetailResponse> searchRecipes(RecipeSearchQuery query, Pageable pageable) {
        query.setCurrentUserId(null);
        query.setFriendIds(List.of());
        try {
            String currentUserId = SecurityContextHolder.getContext().getAuthentication().getName();
            if (currentUserId != null && !currentUserId.isBlank() && !"anonymousUser".equals(currentUserId)) {
                query.setCurrentUserId(currentUserId);
                query.setFriendIds(profileProvider.getFriendIds(currentUserId));
            }
        } catch (Exception e) {
            log.debug("Could not resolve user context for recipe search ({})",
                    e.getClass().getSimpleName());
        }
        return recipeRepository.searchRecipes(query, pageable).map(recipeMapper::toRecipeDetailResponse);
    }

    public Page<RecipeDetailResponse> getTrendingRecipes(int page, int size) {
        Pageable pageable = PageRequest.of(page, size, Sort.by(Sort.Direction.DESC, "trendingScore"));
        return recipeRepository.findByStatusAndRecipeVisibility(RecipeStatus.PUBLISHED, RecipeVisibility.PUBLIC, pageable)
                .map(recipeMapper::toRecipeDetailResponse);
    }

    public Page<RecipeSummaryResponse> getFriendsFeed(int page, int size) {
        String currentUserId = SecurityContextHolder.getContext().getAuthentication().getName();

        List<String> friendIds;
        try {
            friendIds = profileProvider.getFriendIds(currentUserId);
        } catch (Exception e) {
            log.error("Failed to load friend list for user {} ({})",
                    currentUserId, e.getClass().getSimpleName());
            throw new AppException(ErrorCode.EMPTY);
        }

        if (friendIds == null || friendIds.isEmpty()) {
            throw new AppException(ErrorCode.NO_FRIEND_YET);
        }

        Pageable pageable = PageRequest.of(page, size, Sort.by(Sort.Direction.DESC, "createdAt"));
        Page<Recipe> pageResult = recipeRepository.findAllByUserIdInAndStatusAndRecipeVisibilityInOrderByCreatedAtDesc(
                friendIds, RecipeStatus.PUBLISHED, List.of(RecipeVisibility.PUBLIC, RecipeVisibility.FRIENDS_ONLY), pageable);

        if (pageResult.isEmpty()) return Page.empty(pageable);

        Set<String> uniqueAuthorIds = pageResult.getContent().stream()
                .map(Recipe::getUserId)
                .collect(Collectors.toSet());

        Map<String, CompletableFuture<AuthorResponse>> profileFutureMap = uniqueAuthorIds.stream()
                .collect(Collectors.toMap(id -> id, asyncHelper::getProfileAsync));

        CompletableFuture.allOf(profileFutureMap.values().toArray(new CompletableFuture[0])).join();

        return pageResult.map(recipe -> {
            RecipeSummaryResponse response = recipeMapper.toRecipeSummaryResponse(recipe);

            response.setIsLiked(interactionService.isLiked(response.getId(), currentUserId));
            response.setIsSaved(interactionService.isSaved(response.getId(), currentUserId));

            CompletableFuture<AuthorResponse> future = profileFutureMap.get(recipe.getUserId());
            try {
                AuthorResponse authorProfile = future.getNow(null);
                response.setAuthor(authorProfile != null ? authorProfile :
                        AuthorResponse.builder().userId(recipe.getUserId()).displayName("Unknown Chef").build());
            } catch (Exception e) {
                log.error("Error mapping author {}", recipe.getId());
            }
            return response;
        });
    }


    public Page<RecipeSummaryResponse> getRecipesByUser(String targetUserId, int page, int size) {
        String currentUserId = SecurityContextHolder.getContext().getAuthentication().getName();
        Pageable pageable = PageRequest.of(page, size, Sort.by(Sort.Direction.DESC, "createdAt"));

        boolean signedIn = currentUserId != null && !currentUserId.isBlank() && !"anonymousUser".equals(currentUserId);
        Page<Recipe> recipesPage;
        if (signedIn && targetUserId.equals(currentUserId)) {
            recipesPage = recipeRepository.findByUserIdAndStatusOrderByCreatedAtDesc(
                    targetUserId, RecipeStatus.PUBLISHED, pageable);
        } else {
            boolean friend = false;
            if (signedIn) {
                try {
                    var friends = profileProvider.getFriendIds(currentUserId);
                    friend = friends != null && friends.contains(targetUserId);
                } catch (RuntimeException unavailable) {
                    log.warn("Friend lookup unavailable; returning public recipes only");
                }
            }
            recipesPage = friend
                    ? recipeRepository.findAllByUserIdInAndStatusAndRecipeVisibilityInOrderByCreatedAtDesc(
                            List.of(targetUserId), RecipeStatus.PUBLISHED,
                            List.of(RecipeVisibility.PUBLIC, RecipeVisibility.FRIENDS_ONLY), pageable)
                    : recipeRepository.findByUserIdAndStatusAndRecipeVisibilityOrderByCreatedAtDesc(
                            targetUserId, RecipeStatus.PUBLISHED, RecipeVisibility.PUBLIC, pageable);
        }

        return recipesPage.map(recipe -> {
            RecipeSummaryResponse response = recipeMapper.toRecipeSummaryResponse(recipe);
            response.setIsLiked(interactionService.isLiked(recipe.getId(), currentUserId));
            response.setIsSaved(interactionService.isSaved(recipe.getId(), currentUserId));
            return response;
        });
    }


    private static final Map<Integer, Set<String>> SEASONAL_TAGS = Map.ofEntries(
            Map.entry(3, Set.of("spring", "salad", "asparagus", "strawberry", "peas", "herbs", "fresh", "light")),
            Map.entry(4, Set.of("spring", "salad", "asparagus", "strawberry", "peas", "herbs", "fresh", "light")),
            Map.entry(5, Set.of("spring", "salad", "asparagus", "strawberry", "peas", "herbs", "fresh", "light")),
            Map.entry(6, Set.of("summer", "bbq", "grilling", "watermelon", "berries", "ice cream", "smoothie", "corn")),
            Map.entry(7, Set.of("summer", "bbq", "grilling", "watermelon", "berries", "ice cream", "smoothie", "corn")),
            Map.entry(8, Set.of("summer", "bbq", "grilling", "watermelon", "berries", "ice cream", "smoothie", "corn")),
            Map.entry(9, Set.of("fall", "autumn", "pumpkin", "squash", "apple", "cinnamon", "soup", "stew", "thanksgiving", "harvest")),
            Map.entry(10, Set.of("fall", "autumn", "pumpkin", "squash", "apple", "cinnamon", "soup", "stew", "thanksgiving", "harvest")),
            Map.entry(11, Set.of("fall", "autumn", "pumpkin", "squash", "apple", "cinnamon", "soup", "stew", "thanksgiving", "harvest")),
            Map.entry(12, Set.of("winter", "holiday", "christmas", "comfort food", "hot chocolate", "baking", "cookies", "roast")),
            Map.entry(1, Set.of("winter", "holiday", "christmas", "comfort food", "hot chocolate", "baking", "cookies", "roast")),
            Map.entry(2, Set.of("winter", "holiday", "christmas", "comfort food", "hot chocolate", "baking", "cookies", "roast"))
    );

    private static Set<Difficulty> appropriateDifficulties(int userLevel) {
        if (userLevel <= 3) return Set.of(Difficulty.BEGINNER);
        if (userLevel <= 7) return Set.of(Difficulty.BEGINNER, Difficulty.INTERMEDIATE);
        if (userLevel <= 15) return Set.of(Difficulty.INTERMEDIATE, Difficulty.ADVANCED);
        return Set.of(Difficulty.ADVANCED, Difficulty.EXPERT);
    }

    /**
     */
    @Transactional(readOnly = true)
    public RecommendationResponse getTonightsPick() {
        String rawUserId;
        try {
            rawUserId = SecurityContextHolder.getContext().getAuthentication().getName();
        } catch (Exception e) {
            log.debug("Could not resolve user from security context for tonight's pick ({})",
                    e.getClass().getSimpleName());
            rawUserId = null;
        }
        final String currentUserId = rawUserId;
        final boolean authenticated = currentUserId != null && !"anonymousUser".equals(currentUserId);
        final String cacheKey = buildTonightsPickCacheKey(currentUserId, authenticated);

        Optional<RecommendationResponse> cachedRecommendation = tonightsPickRedisRepository.find(cacheKey);
        if (cachedRecommendation.isPresent()) {
            RecommendationResponse cached = cachedRecommendation.get();
            if (isCurrentRecipeRecommendation(cached)) {
                return cached;
            }
            String staleRecipeId = cached.getRecipe() != null ? cached.getRecipe().getId() : null;
            log.warn("[TONIGHTS_PICK] Ignoring stale cached recommendation for key {} and recipe {}",
                    cacheKey, staleRecipeId);
        }

        Set<String> userPreferences = Set.of();
        Set<String> cookedRecipeIds = Set.of();
        Set<String> historyCuisines = Set.of();
        int userLevel = 1;

        if (authenticated) {
            try {
                List<String> prefs = profileProvider.getUserPreferences(currentUserId);
                userPreferences = new HashSet<>(prefs);
            } catch (Exception e) {
                log.debug("[TONIGHTS_PICK] Could not load preferences for {} ({})",
                        currentUserId, e.getClass().getSimpleName());
            }

            try {
                userLevel = profileProvider.getUserLevel(currentUserId);
            } catch (Exception e) {
                log.debug("[TONIGHTS_PICK] Could not load level for {} ({})",
                        currentUserId, e.getClass().getSimpleName());
            }

            List<CookingSession> recentSessions = cookingSessionRepository
                    .findTop20ByUserIdOrderByStartedAtDesc(currentUserId);
            if (!recentSessions.isEmpty()) {
                cookedRecipeIds = recentSessions.stream()
                        .map(CookingSession::getRecipeId)
                        .filter(Objects::nonNull)
                        .collect(Collectors.toSet());

                List<Recipe> cookedRecipes = recipeRepository.findAllByIdIn(new ArrayList<>(cookedRecipeIds));
                historyCuisines = cookedRecipes.stream()
                        .map(Recipe::getCuisineType)
                        .filter(Objects::nonNull)
                        .map(String::toLowerCase)
                        .collect(Collectors.toSet());
            }
        }

        int currentMonth = java.time.LocalDate.now(java.time.ZoneOffset.UTC).getMonthValue();
        Set<String> seasonalTags = SEASONAL_TAGS.getOrDefault(currentMonth, Set.of());

        Page<Recipe> candidatePage = recipeRepository.findByStatusAndRecipeVisibility(
                RecipeStatus.PUBLISHED, RecipeVisibility.PUBLIC,
                PageRequest.of(0, 50, Sort.by(Sort.Direction.DESC, "trendingScore")));

        if (candidatePage.isEmpty()) {
            throw new AppException(ErrorCode.RECIPE_NOT_FOUND);
        }

        final Set<String> finalCookedIds = cookedRecipeIds;
        final Set<String> finalPrefs = userPreferences;
        final Set<String> finalHistoryCuisines = historyCuisines;
        final Set<Difficulty> targetDifficulties = appropriateDifficulties(userLevel);

        double maxTrending = candidatePage.getContent().stream()
                .mapToDouble(r -> r.getTrendingScore() != null ? r.getTrendingScore() : 0.0)
                .max().orElse(1.0);
        if (maxTrending == 0.0) maxTrending = 1.0;
        final double normTrending = maxTrending;

        List<Map.Entry<Recipe, Double>> scoredCandidates = candidatePage.getContent().stream()
            .filter(r -> !authenticated || !Objects.equals(r.getUserId(), currentUserId))
            .filter(r -> !finalCookedIds.contains(r.getId()))
            .map(r -> Map.entry(
                r,
                scoreTonightsPick(
                    r,
                    finalPrefs,
                    finalHistoryCuisines,
                    seasonalTags,
                    targetDifficulties,
                    normTrending
                )
            ))
            .toList();

        Map.Entry<Recipe, Double> pickEntry = scoredCandidates.stream()
            .max(Map.Entry.comparingByValue())
            .orElse(null);

        Recipe pick = pickEntry != null ? pickEntry.getKey() : null;

        if (pick == null) {
            pick = candidatePage.getContent().get(0);
        }

        RecipeDetailResponse response = recipeMapper.toRecipeDetailResponse(pick);
        if (response.getAuthor() == null) {
            response.setAuthor(AuthorResponse.builder()
                    .userId(pick.getUserId()).displayName("Chef").build());
        }

        List<String> signals = new ArrayList<>();
        double totalScore = pickEntry != null && pickEntry.getKey().getId().equals(pick.getId())
            ? pickEntry.getValue()
            : scoreTonightsPick(pick, finalPrefs, finalHistoryCuisines,
            seasonalTags, targetDifficulties, normTrending);

        String cuisine = pick.getCuisineType() != null ? pick.getCuisineType() : "";
        if (!finalPrefs.isEmpty() && finalPrefs.contains(cuisine.toLowerCase())) {
            signals.add("Matches your taste preferences");
        }
        if (!finalHistoryCuisines.isEmpty() && finalHistoryCuisines.contains(cuisine.toLowerCase())) {
            signals.add("Similar to cuisines you've cooked before");
        }
        if (!seasonalTags.isEmpty()) {
            List<String> recipeTags = new ArrayList<>();
            if (pick.getDietaryTags() != null) recipeTags.addAll(pick.getDietaryTags());
            if (pick.getSkillTags() != null) recipeTags.addAll(pick.getSkillTags());
            boolean seasonal = recipeTags.stream().anyMatch(t -> seasonalTags.contains(t.toLowerCase()));
            if (seasonal) signals.add("Perfect for the season");
        }
        if (pick.getDifficulty() != null && targetDifficulties.contains(pick.getDifficulty())) {
            signals.add("Right difficulty for your skill level");
        }
        if (pick.getTrendingScore() != null && pick.getTrendingScore() > 0) {
            signals.add("Trending in the community");
        }
        if (signals.isEmpty()) {
            signals.add("Recommended for you");
        }

        String whyRecommended = signals.get(0);
        if (signals.size() > 1) {
            whyRecommended = signals.get(0) + " and " + (signals.size() - 1) + " more reason" + (signals.size() > 2 ? "s" : "");
        }

        RecommendationResponse recommendation = RecommendationResponse.builder()
                .recipe(response)
                .whyRecommended(whyRecommended)
                .matchSignals(signals)
                .confidenceScore(totalScore)
                .build();

        tonightsPickRedisRepository.save(cacheKey, recommendation, ttlUntilNextUtcMidnight());

        return recommendation;
    }

    private boolean isCurrentRecipeRecommendation(RecommendationResponse recommendation) {
        if (recommendation == null || recommendation.getRecipe() == null) {
            return false;
        }

        String recipeId = recommendation.getRecipe().getId();
        return recipeId != null && !recipeId.isBlank() && recipeRepository.findByIdAndStatusAndRecipeVisibility(
                recipeId, RecipeStatus.PUBLISHED, RecipeVisibility.PUBLIC).isPresent();
    }

    private String buildTonightsPickCacheKey(String userId, boolean authenticated) {
        String scope = authenticated ? userId : "guest";
        LocalDate today = LocalDate.now(ZoneOffset.UTC);
        return "recipe:tonights-pick:" + today + ":" + scope;
    }

    private Duration ttlUntilNextUtcMidnight() {
        ZonedDateTime now = ZonedDateTime.now(ZoneOffset.UTC);
        ZonedDateTime nextMidnight = now.toLocalDate().plusDays(1).atStartOfDay(ZoneOffset.UTC);
        Duration ttl = Duration.between(now, nextMidnight);
        return ttl.isNegative() || ttl.isZero() ? Duration.ofMinutes(5) : ttl;
    }

    /**
     *
     */
    private double scoreTonightsPick(Recipe recipe, Set<String> userPrefs,
                                     Set<String> historyCuisines, Set<String> seasonalTags,
                                     Set<Difficulty> targetDifficulties, double maxTrending) {

        double tasteScore = 0.0;
        String cuisine = recipe.getCuisineType() != null ? recipe.getCuisineType().toLowerCase() : "";
        List<String> recipeTags = new ArrayList<>();
        if (recipe.getDietaryTags() != null) recipeTags.addAll(recipe.getDietaryTags());
        if (recipe.getSkillTags() != null) recipeTags.addAll(recipe.getSkillTags());
        if (!cuisine.isEmpty()) recipeTags.add(cuisine);

        if (!userPrefs.isEmpty()) {
            long prefMatches = recipeTags.stream()
                    .filter(tag -> userPrefs.contains(tag.toLowerCase()))
                    .count();
            if (userPrefs.contains(cuisine)) prefMatches++;
            tasteScore = Math.min(prefMatches * 0.4, 1.0);
        }
        if (!historyCuisines.isEmpty() && historyCuisines.contains(cuisine)) {
tasteScore = Math.max(tasteScore, 0.6);
        }

        double trendingScore = (recipe.getTrendingScore() != null ? recipe.getTrendingScore() : 0.0) / maxTrending;

        double seasonalScore = 0.0;
        if (!seasonalTags.isEmpty()) {
            long seasonMatches = recipeTags.stream()
                    .filter(tag -> seasonalTags.contains(tag.toLowerCase()))
                    .count();
            seasonalScore = Math.min(seasonMatches * 0.4, 1.0);
        }

        double difficultyScore = 0.0;
        if (recipe.getDifficulty() != null && targetDifficulties.contains(recipe.getDifficulty())) {
            difficultyScore = 1.0;
        } else if (recipe.getDifficulty() == Difficulty.BEGINNER) {
difficultyScore = 0.5;
        }

        double qualityScore = 0.0;
        if (recipe.getAverageRating() != null && recipe.getAverageRating() > 0) {
            qualityScore += (recipe.getAverageRating() / 5.0) * 0.6;
        }
        if (recipe.getCookCount() > 0) {
            qualityScore += Math.min(recipe.getCookCount() / 50.0, 1.0) * 0.4;
        }

        return (tasteScore * 0.30)
                + (trendingScore * 0.20)
                + (seasonalScore * 0.20)
                + (difficultyScore * 0.15)
                + (qualityScore * 0.15);
    }

    /**
     */
    @Transactional(readOnly = true)
    public Page<RecipeDetailResponse> getSimilarRecipes(String recipeId, int size) {
        Recipe source = recipeRepository.findByIdAndStatusAndRecipeVisibility(
                        recipeId, RecipeStatus.PUBLISHED, RecipeVisibility.PUBLIC)
                .orElseThrow(() -> new AppException(ErrorCode.RECIPE_NOT_FOUND));

        RecipeSearchQuery query = new RecipeSearchQuery();
        if (source.getCuisineType() != null) {
            query.setCuisineType(source.getCuisineType());
        }
        if (source.getDifficulty() != null) {
            query.setDifficulty(source.getDifficulty());
        }

        Pageable pageable = PageRequest.of(0, size + 1, Sort.by(Sort.Direction.DESC, "trendingScore"));
        Page<RecipeDetailResponse> results = recipeRepository.searchRecipes(query, pageable)
                .map(recipeMapper::toRecipeDetailResponse);

        List<RecipeDetailResponse> filtered = results.getContent().stream()
                .filter(r -> !r.getId().equals(recipeId))
                .limit(size)
                .toList();

        return new org.springframework.data.domain.PageImpl<>(filtered, PageRequest.of(0, size), filtered.size());
    }

    public InternalCreatorInsightsResponse getRecipeWithAboveTenCooks(String userId) {
        List<CreatorInsightsRecipeProjection> allRecipes = recipeRepository.findByUserIdAndStatus(
            userId,
            RecipeStatus.PUBLISHED,
            CreatorInsightsRecipeProjection.class);
        
        if (allRecipes.isEmpty()) {
            return InternalCreatorInsightsResponse.builder()
                .totalRecipesPublished(0)
                    .topRecipe(null)
                    .highPerformingRecipes(List.of())
                    .avgRating(null)
                    .build();
        }
        
        CreatorInsightsRecipeProjection top = allRecipes.stream()
                .max((r1, r2) -> Long.compare(r1.getCookCount(), r2.getCookCount()))
                .orElse(allRecipes.get(0));
        
        List<CreatorInsightsRecipeProjection> performantRecipes = allRecipes.stream()
                .filter(r -> r.getCookCount() >= 10)
            .sorted((left, right) -> Long.compare(right.getCookCount(), left.getCookCount()))
                .toList();
        
        Double avgRating = allRecipes.stream()
                .filter(r -> r.getAverageRating() != null && r.getAverageRating() > 0)
            .mapToDouble(CreatorInsightsRecipeProjection::getAverageRating)
                .average()
                .orElse(0.0);

        return InternalCreatorInsightsResponse.builder()
            .totalRecipesPublished(allRecipes.size())
            .topRecipe(toCreatorInsightsRecipeDto(top))
            .highPerformingRecipes(performantRecipes.stream().map(this::toCreatorInsightsRecipeDto).toList())
                .avgRating(avgRating > 0 ? avgRating : null)
                .build();
    }

        private InternalCreatorInsightsResponse.TopRecipeDto toCreatorInsightsRecipeDto(
            CreatorInsightsRecipeProjection recipe) {
        String coverImageUrl = null;
        if (recipe.getCoverImageUrl() != null && !recipe.getCoverImageUrl().isEmpty()) {
            coverImageUrl = recipe.getCoverImageUrl().get(0);
        }

        return InternalCreatorInsightsResponse.TopRecipeDto.builder()
            .id(recipe.getId())
            .title(recipe.getTitle())
            .cookCount(recipe.getCookCount())
            .xpGenerated(recipe.getCreatorXpEarned() != null ? recipe.getCreatorXpEarned() : 0.0)
            .coverImageUrl(coverImageUrl)
            .cookTimeMinutes(recipe.getCookTimeMinutes() != null ? recipe.getCookTimeMinutes() : 0)
            .difficulty(recipe.getDifficulty() != null ? recipe.getDifficulty().getValue() : null)
            .averageRating(recipe.getAverageRating() != null ? recipe.getAverageRating() : 0.0)
            .build();
        }


    /**
     */
    @Transactional(readOnly = true)
    public CreatorPerformanceResponse getCreatorPerformance() {
        String userId = SecurityContextHolder.getContext().getAuthentication().getName();
        List<Recipe> recipes = recipeRepository.findByUserIdAndStatus(userId, RecipeStatus.PUBLISHED);

        List<CreatorPerformanceResponse.RecipePerformanceItem> items = recipes.stream()
                .map(r -> CreatorPerformanceResponse.RecipePerformanceItem.builder()
                        .id(r.getId())
                        .title(r.getTitle())
                        .coverImageUrl(r.getCoverImageUrl())
                        .difficulty(r.getDifficulty() != null ? r.getDifficulty().toString() : null)
                        .xpReward(r.getXpReward())
                        .cookCount(r.getCookCount())
                        .masteredByCount(r.getMasteredByCount())
                        .averageRating(r.getAverageRating())
                        .creatorXpEarned(r.getCreatorXpEarned())
                        .likeCount(r.getLikeCount())
                        .saveCount(r.getSaveCount())
                        .viewCount(r.getViewCount())
                        .build())
                .sorted((a, b) -> Long.compare(b.getCookCount(), a.getCookCount()))
                .toList();

        long totalCooks = recipes.stream().mapToLong(Recipe::getCookCount).sum();
        long totalViews = recipes.stream().mapToLong(Recipe::getViewCount).sum();
        long totalLikes = recipes.stream().mapToLong(Recipe::getLikeCount).sum();
        double avgRating = recipes.stream()
                .filter(r -> r.getAverageRating() != null && r.getAverageRating() > 0)
                .mapToDouble(Recipe::getAverageRating)
                .average().orElse(0.0);

        return CreatorPerformanceResponse.builder()
                .recipes(items)
                .summary(CreatorPerformanceResponse.CreatorSummary.builder()
                        .totalRecipes(recipes.size())
                        .totalCooks(totalCooks)
                        .totalViews(totalViews)
                        .totalLikes(totalLikes)
                        .averageRating(Math.round(avgRating * 10.0) / 10.0)
                        .build())
                .build();
    }

    /**
     */
    @Transactional(readOnly = true)
    public RecentCookResponse getRecentCooksOfMyRecipes(int page, int size) {
        String userId = SecurityContextHolder.getContext().getAuthentication().getName();
        List<Recipe> myRecipes = recipeRepository.findByUserIdAndStatus(userId, RecipeStatus.PUBLISHED);

        if (myRecipes.isEmpty()) {
            return RecentCookResponse.builder().cooks(List.of()).totalCount(0).build();
        }

        List<String> recipeIds = myRecipes.stream().map(Recipe::getId).toList();
        Pageable pageable = PageRequest.of(page, size, Sort.by(Sort.Direction.DESC, "completedAt"));

        Page<CookingSession> sessionsPage = cookingSessionRepository
                .findByRecipeIdInAndStatus(recipeIds, SessionStatus.COMPLETED, pageable);

        List<RecentCookResponse.RecentCookItem> cooks = sessionsPage.getContent().stream()
.filter(s -> !userId.equals(s.getUserId()))
                .map(session -> {
                    RecentCookResponse.RecentCookItem.RecentCookItemBuilder item =
                            RecentCookResponse.RecentCookItem.builder()
                                    .sessionId(session.getId())
                                    .recipeId(session.getRecipeId())
                                    .recipeTitle(session.getRecipeTitle())
                                    .coverImageUrl(session.getCoverImageUrl())
                                    .completedAt(session.getCompletedAt())
                                    .rating(session.getRating())
                                    .xpEarned(session.getBaseXpAwarded());

                if (session.isUserDeleted()) {
                return item
                    .cookDisplayName(DELETED_USER_DISPLAY_NAME)
                    .build();
                }

                item.cookUserId(session.getUserId());

                    try {
                        BasicProfileInfo cookerProfile = profileProvider.getBasicProfile(session.getUserId());
                        if (cookerProfile != null) {
                            item.cookDisplayName(cookerProfile.getDisplayName())
                                .cookAvatarUrl(cookerProfile.getAvatarUrl())
                                .cookUsername(cookerProfile.getUsername());
                        }
                    } catch (Exception e) {
                        log.warn("Failed to resolve profile for cooker {} ({})",
                                session.getUserId(), e.getClass().getSimpleName());
                        item.cookDisplayName("Chef");
                    }

                    return item.build();
                })
                .toList();

        return RecentCookResponse.builder()
                .cooks(cooks)
                .totalCount(sessionsPage.getTotalElements())
                .build();
    }


    /**
     */
    @Transactional(readOnly = true)
    public StepHeatmapResponse getStepHeatmap(String recipeId) {
        String userId = SecurityContextHolder.getContext().getAuthentication().getName();

        Recipe recipe = recipeRepository.findById(recipeId)
                .orElseThrow(() -> new AppException(ErrorCode.RECIPE_NOT_FOUND));

        if (userId == null || !userId.equals(recipe.getUserId())) {
            throw new AppException(ErrorCode.UNAUTHORIZED);
        }

        int totalSteps = recipe.getSteps().size();
        if (totalSteps == 0) {
            return StepHeatmapResponse.builder()
                    .recipeId(recipeId)
                    .recipeTitle(recipe.getTitle())
                    .totalSessions(0)
                    .steps(List.of())
                    .build();
        }

        List<CookingSession> sessions = cookingSessionRepository.findByRecipeIdAndStatusIn(
            recipeId, List.of(SessionStatus.COMPLETED, SessionStatus.POSTED, SessionStatus.POST_DELETED, SessionStatus.ABANDONED),
                PageRequest.of(0, 500, Sort.by(Sort.Direction.DESC, "completedAt"))).getContent();

        int totalSessions = sessions.size();
        if (totalSessions == 0) {
            List<StepHeatmapResponse.StepAnalytics> emptySteps = recipe.getSteps().stream()
                    .map(step -> StepHeatmapResponse.StepAnalytics.builder()
                            .stepNumber(step.getStepNumber())
                            .title(step.getTitle() != null ? step.getTitle() : "Step " + step.getStepNumber())
                            .completionRate(0)
                            .skipRate(0)
                            .avgTimeSeconds(null)
                            .estimatedTimeSeconds(step.getTimerSeconds())
                            .strugglePoint(false)
                            .abandonedAtCount(0)
                            .build())
                    .toList();

            return StepHeatmapResponse.builder()
                    .recipeId(recipeId)
                    .recipeTitle(recipe.getTitle())
                    .totalSessions(0)
                    .steps(emptySteps)
                    .build();
        }

int[] completionCount = new int[totalSteps + 1];
        int[] skipCount = new int[totalSteps + 1];
        long[] totalTimeMs = new long[totalSteps + 1];
        int[] timeEntryCount = new int[totalSteps + 1];
        int[] abandonedAt = new int[totalSteps + 1];

        for (CookingSession session : sessions) {
            if (session.getCompletedSteps() != null) {
                for (Integer stepNum : session.getCompletedSteps()) {
                    if (stepNum >= 1 && stepNum <= totalSteps) {
                        completionCount[stepNum]++;
                    }
                }
            }

            if (session.getTimerEvents() != null) {
                Map<Integer, List<CookingSession.TimerEvent>> eventsByStep = session.getTimerEvents().stream()
                        .filter(e -> e.getStepNumber() != null && e.getStepNumber() >= 1 && e.getStepNumber() <= totalSteps)
                        .collect(Collectors.groupingBy(CookingSession.TimerEvent::getStepNumber));

                for (var entry : eventsByStep.entrySet()) {
                    int stepNum = entry.getKey();
                    List<CookingSession.TimerEvent> events = entry.getValue();

                    CookingSession.TimerEvent startEvent = events.stream()
                            .filter(e -> e.getEvent() == TimerEventType.START)
                            .findFirst().orElse(null);
                    CookingSession.TimerEvent endEvent = events.stream()
                            .filter(e -> e.getEvent() == TimerEventType.COMPLETE || e.getEvent() == TimerEventType.SKIP)
                            .findFirst().orElse(null);

                    if (endEvent != null && endEvent.getEvent() == TimerEventType.SKIP) {
                        skipCount[stepNum]++;
                    }

                    if (startEvent != null && endEvent != null
                            && startEvent.getServerTimestamp() != null && endEvent.getServerTimestamp() != null) {
                        long durationMs = java.time.Duration.between(
                                startEvent.getServerTimestamp(), endEvent.getServerTimestamp()).toMillis();
if (durationMs > 0 && durationMs < 7200000) {
                            totalTimeMs[stepNum] += durationMs;
                            timeEntryCount[stepNum]++;
                        }
                    }
                }
            }

            if (session.getStatus() == SessionStatus.ABANDONED && session.getCurrentStep() != null) {
                int step = session.getCurrentStep();
                if (step >= 1 && step <= totalSteps) {
                    abandonedAt[step]++;
                }
            }
        }

        List<StepHeatmapResponse.StepAnalytics> stepAnalytics = recipe.getSteps().stream()
                .map(step -> {
                    int sn = step.getStepNumber();
                    double compRate = totalSessions > 0 ? (completionCount[sn] * 100.0 / totalSessions) : 0;
                    double skRate = totalSessions > 0 ? (skipCount[sn] * 100.0 / totalSessions) : 0;
                    Double avgTime = timeEntryCount[sn] > 0
                            ? (totalTimeMs[sn] / (double) timeEntryCount[sn]) / 1000.0
                            : null;

                    boolean struggle = totalSessions >= MIN_SESSIONS_FOR_STRUGGLE
                            && (skRate > SKIP_RATE_THRESHOLD || compRate < COMPLETION_RATE_THRESHOLD);

                    return StepHeatmapResponse.StepAnalytics.builder()
                            .stepNumber(sn)
                            .title(step.getTitle() != null ? step.getTitle() : "Step " + sn)
                            .completionRate(Math.round(compRate * 10.0) / 10.0)
                            .skipRate(Math.round(skRate * 10.0) / 10.0)
                            .avgTimeSeconds(avgTime != null ? Math.round(avgTime * 10.0) / 10.0 : null)
                            .estimatedTimeSeconds(step.getTimerSeconds())
                            .strugglePoint(struggle)
                            .abandonedAtCount(abandonedAt[sn])
                            .build();
                })
                .toList();

        return StepHeatmapResponse.builder()
                .recipeId(recipeId)
                .recipeTitle(recipe.getTitle())
                .totalSessions(totalSessions)
                .steps(stepAnalytics)
                .build();
    }


    /**
     */
    @Transactional(readOnly = true)
    public RecipeSocialProofResponse getRecipeSocialProof(String recipeId) {
        String viewerId = SecurityContextHolder.getContext().getAuthentication().getName();

        Recipe recipe = recipeRepository.findById(recipeId)
                .orElseThrow(() -> new AppException(ErrorCode.RECIPE_NOT_FOUND));

        requireVisible(recipe, viewerId);

        long postCount = cookingSessionRepository.countByRecipeIdAndStatus(recipeId, SessionStatus.POSTED);

        Pageable recentCookersWindow = PageRequest.of(0, 25, Sort.by(Sort.Direction.DESC, "completedAt"));
        Page<CookingSession> recentSessions = cookingSessionRepository
            .findByRecipeIdAndStatusIn(recipeId, List.of(SessionStatus.COMPLETED, SessionStatus.POSTED, SessionStatus.POST_DELETED), recentCookersWindow);

        LinkedHashMap<String, RecipeSocialProofResponse.RecentCooker> uniqueRecentCookers = new LinkedHashMap<>();
        for (CookingSession session : recentSessions.getContent()) {
            String uniqueCookerKey = session.isUserDeleted() || session.getUserId() == null || session.getUserId().isBlank()
                    ? "deleted:" + session.getId()
                    : session.getUserId();

            if (uniqueRecentCookers.containsKey(uniqueCookerKey)) {
                continue;
            }

            RecipeSocialProofResponse.RecentCooker.RecentCookerBuilder cooker =
                    RecipeSocialProofResponse.RecentCooker.builder()
                            .completedAt(session.getCompletedAt());

            if (session.isUserDeleted()) {
                uniqueRecentCookers.put(uniqueCookerKey, cooker.displayName(DELETED_USER_DISPLAY_NAME).build());
            } else {
                cooker.userId(session.getUserId());
                try {
                    BasicProfileInfo profile = profileProvider.getBasicProfile(session.getUserId());
                    if (profile != null) {
                        cooker.username(profile.getUsername())
                              .displayName(profile.getDisplayName())
                              .avatarUrl(profile.getAvatarUrl());
                    }
                } catch (Exception e) {
                        log.warn("Failed to resolve profile for cooker {} ({})",
                                session.getUserId(), e.getClass().getSimpleName());
                    cooker.displayName("Chef");
                }
                uniqueRecentCookers.put(uniqueCookerKey, cooker.build());
            }

            if (uniqueRecentCookers.size() == 5) {
                break;
            }
        }

        List<RecipeSocialProofResponse.RecentCooker> recentCookers = List.copyOf(uniqueRecentCookers.values());

        return RecipeSocialProofResponse.builder()
                .cookCount(recipe.getCookCount())
                .postCount(postCount)
                .averageRating(recipe.getAverageRating())
                .recentCookers(recentCookers)
                .build();
    }
}
