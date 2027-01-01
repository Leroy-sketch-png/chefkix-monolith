package com.chefkix.culinary.features.recipe.service;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;

import com.chefkix.culinary.common.enums.RecipeStatus;
import com.chefkix.culinary.common.enums.RecipeVisibility;
import com.chefkix.culinary.common.enums.SessionStatus;
import com.chefkix.culinary.common.helper.AsyncHelper;
import com.chefkix.culinary.common.helper.RecipeHelper;
import com.chefkix.culinary.features.interaction.service.InteractionService;
import com.chefkix.culinary.features.recipe.dto.response.RecommendationResponse;
import com.chefkix.culinary.features.recipe.dto.response.RecentCookResponse;
import com.chefkix.culinary.features.recipe.dto.response.RecipeDetailResponse;
import com.chefkix.culinary.features.recipe.dto.response.RecipeSocialProofResponse;
import com.chefkix.culinary.features.recipe.entity.Recipe;
import com.chefkix.culinary.features.recipe.mapper.RecipeMapper;
import com.chefkix.culinary.features.recipe.repository.RecipeRepository;
import com.chefkix.culinary.features.recipe.repository.TonightsPickRedisRepository;
import com.chefkix.culinary.features.session.entity.CookingSession;
import com.chefkix.culinary.features.session.repository.CookingSessionRepository;
import com.chefkix.identity.api.ProfileProvider;
import com.chefkix.identity.api.dto.BasicProfileInfo;
import java.util.concurrent.CompletableFuture;
import java.time.LocalDateTime;
import java.util.List;
import java.util.Optional;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import com.chefkix.culinary.common.enums.RecipeVisibility;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.context.ApplicationEventPublisher;
import org.springframework.data.domain.PageImpl;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.core.context.SecurityContextHolder;

@ExtendWith(MockitoExtension.class)
@SuppressWarnings("null")
class RecipeServiceTest {

    @Mock
    private AsyncHelper asyncHelper;
    @Mock
    private ProfileProvider profileProvider;
    @Mock
    private RecipeMapper recipeMapper;
    @Mock
    private RecipeRepository recipeRepository;
    @Mock
    private TonightsPickRedisRepository tonightsPickRedisRepository;
    @Mock
    private RecipeHelper recipeHelper;
    @Mock
    private InteractionService interactionService;
    @Mock
    private CookingSessionRepository cookingSessionRepository;
    @Mock
    private ApplicationEventPublisher eventPublisher;

    @InjectMocks
    private RecipeService recipeService;

    @Test
    void profileIncludesFriendsOnlyOnlyWhileFriendshipVerified() {
        SecurityContextHolder.getContext().setAuthentication(
                new UsernamePasswordAuthenticationToken("viewer", null, List.of()));
        when(profileProvider.getFriendIds("viewer")).thenReturn(List.of("author", "other"))
                .thenReturn(List.of("other")).thenThrow(new IllegalStateException());
        when(recipeRepository.findAllByUserIdInAndStatusAndRecipeVisibilityInOrderByCreatedAtDesc(
                eq(List.of("author")), eq(RecipeStatus.PUBLISHED),
                eq(List.of(RecipeVisibility.PUBLIC, RecipeVisibility.FRIENDS_ONLY)), any()))
                .thenReturn(new PageImpl<>(List.of()));
        when(recipeRepository.findByUserIdAndStatusAndRecipeVisibilityOrderByCreatedAtDesc(
                eq("author"), eq(RecipeStatus.PUBLISHED), eq(RecipeVisibility.PUBLIC), any()))
                .thenReturn(new PageImpl<>(List.of()));
        recipeService.getRecipesByUser("author", 0, 10);
        recipeService.getRecipesByUser("author", 0, 10);
        recipeService.getRecipesByUser("author", 0, 10);
        org.mockito.Mockito.verify(recipeRepository, org.mockito.Mockito.times(2))
                .findByUserIdAndStatusAndRecipeVisibilityOrderByCreatedAtDesc(
                        eq("author"), eq(RecipeStatus.PUBLISHED), eq(RecipeVisibility.PUBLIC), any());
    }

    @AfterEach
    void clearSecurityContext() {
        SecurityContextHolder.clearContext();
    }

    @Test
    void platformAttributionIsPublicOnlyAndNeverMatchesAnAnonymousOwner() {
        var recipe = Recipe.builder().id("platform-recipe").editorialAuthorKey(PlatformEditorialAuthor.KEY)
                .status(RecipeStatus.DRAFT).build();
        when(recipeRepository.findById("platform-recipe")).thenReturn(Optional.of(recipe));
        SecurityContextHolder.clearContext();
        org.junit.jupiter.api.Assertions.assertThrows(com.chefkix.shared.exception.AppException.class,
                () -> recipeService.getRecipeById("platform-recipe"));
        recipe.setStatus(RecipeStatus.PUBLISHED);
        recipe.setRecipeVisibility(RecipeVisibility.PUBLIC);
        SecurityContextHolder.getContext().setAuthentication(
                new UsernamePasswordAuthenticationToken("anonymousUser", null, List.of()));
        when(recipeMapper.toRecipeDetailResponse(recipe)).thenReturn(new RecipeDetailResponse());
        var response = recipeService.getRecipeById("platform-recipe");
        assertThat(response.getAuthor().getType()).isEqualTo(PlatformEditorialAuthor.TYPE);
        assertThat(response.getAuthor().getDisplayName()).isEqualTo("Bếp ChefKix");
        assertThat(response.getAuthor().getUserId()).isNull();
        verifyNoInteractions(asyncHelper);
    }

    @Test
    void platformRecipeCannotBeEditedByAnOrdinaryUser() {
        var recipe = Recipe.builder().id("platform-recipe").editorialAuthorKey(PlatformEditorialAuthor.KEY)
                .status(RecipeStatus.DRAFT).build();
        when(recipeRepository.findById("platform-recipe")).thenReturn(Optional.of(recipe));
        SecurityContextHolder.getContext().setAuthentication(
                UsernamePasswordAuthenticationToken.authenticated("ordinary-user", null, List.of()));
        var error = org.junit.jupiter.api.Assertions.assertThrows(com.chefkix.shared.exception.AppException.class,
                () -> recipeService.updateRecipe("platform-recipe", null));
        assertThat(error.getErrorCode()).isEqualTo(com.chefkix.shared.exception.ErrorCode.UNAUTHORIZED);
        verify(recipeRepository, never()).save(recipe);
    }

    @Test
    void updateRecipeThrowsRecipeConcurrentUpdateOnOptimisticLockingFailure() {
        SecurityContextHolder.getContext().setAuthentication(
                new UsernamePasswordAuthenticationToken("author-1", null, List.of()));

        Recipe existingRecipe = Recipe.builder()
                .id("recipe-1")
                .userId("author-1")
                .status(RecipeStatus.DRAFT)
                .title("Initial Draft")
                .version(1L)
                .build();

        com.chefkix.culinary.features.recipe.dto.request.RecipeRequest request =
                new com.chefkix.culinary.features.recipe.dto.request.RecipeRequest();
        request.setTitle("Updated Title");

        when(asyncHelper.getProfileAsync("author-1"))
                .thenReturn(CompletableFuture.completedFuture(
                        com.chefkix.culinary.common.dto.response.AuthorResponse.builder().userId("author-1").build()));
        when(recipeRepository.findById("recipe-1")).thenReturn(Optional.of(existingRecipe));
        when(recipeRepository.save(existingRecipe)).thenThrow(
                new org.springframework.dao.OptimisticLockingFailureException("Row updated by concurrent transaction"));

        org.assertj.core.api.Assertions.assertThatThrownBy(() -> recipeService.updateRecipe("recipe-1", request))
                .isInstanceOf(com.chefkix.shared.exception.AppException.class)
                .hasFieldOrPropertyWithValue("errorCode", com.chefkix.shared.exception.ErrorCode.RECIPE_CONCURRENT_UPDATE);
    }

    @Test
    void getTonightsPickReturnsWithoutUnusedAuthorEnrichment() {
        SecurityContextHolder.getContext().setAuthentication(
                new UsernamePasswordAuthenticationToken("viewer-1", null, List.of()));

        Recipe recipe = Recipe.builder()
                .id("recipe-1")
                .userId("author-1")
                .status(RecipeStatus.PUBLISHED)
                .title("Weeknight Noodles")
                .build();
        RecipeDetailResponse mappedRecipe = RecipeDetailResponse.builder()
                .id("recipe-1")
                .title("Weeknight Noodles")
                .build();

        when(tonightsPickRedisRepository.find(any())).thenReturn(Optional.empty());
        when(profileProvider.getUserPreferences("viewer-1")).thenReturn(List.of());
        when(profileProvider.getUserLevel("viewer-1")).thenReturn(1);
        when(cookingSessionRepository.findTop20ByUserIdOrderByStartedAtDesc("viewer-1"))
                .thenReturn(List.of());
        when(recipeRepository.findByStatusAndRecipeVisibility(eq(RecipeStatus.PUBLISHED),
                eq(com.chefkix.culinary.common.enums.RecipeVisibility.PUBLIC), any()))
                .thenReturn(new PageImpl<>(List.of(recipe)));
        when(recipeMapper.toRecipeDetailResponse(recipe)).thenReturn(mappedRecipe);

        RecommendationResponse response = recipeService.getTonightsPick();

        assertThat(response.getRecipe()).isSameAs(mappedRecipe);
        assertThat(response.getRecipe().getAuthor().getUserId()).isEqualTo("author-1");
        assertThat(response.getRecipe().getAuthor().getDisplayName()).isEqualTo("Chef");
        verifyNoInteractions(asyncHelper);
    }

    @Test
    void getTonightsPickToleratesPublishedRecipeWithoutOwnerId() {
        SecurityContextHolder.getContext().setAuthentication(
                new UsernamePasswordAuthenticationToken("viewer-1", null, List.of()));

        Recipe recipe = Recipe.builder()
                .id("recipe-1")
                .status(RecipeStatus.PUBLISHED)
                .title("Community Stew")
                .build();
        RecipeDetailResponse mappedRecipe = RecipeDetailResponse.builder()
                .id("recipe-1")
                .title("Community Stew")
                .build();

        when(tonightsPickRedisRepository.find(any())).thenReturn(Optional.empty());
        when(profileProvider.getUserPreferences("viewer-1")).thenReturn(List.of());
        when(profileProvider.getUserLevel("viewer-1")).thenReturn(1);
        when(cookingSessionRepository.findTop20ByUserIdOrderByStartedAtDesc("viewer-1"))
                .thenReturn(List.of());
        when(recipeRepository.findByStatusAndRecipeVisibility(eq(RecipeStatus.PUBLISHED),
                eq(com.chefkix.culinary.common.enums.RecipeVisibility.PUBLIC), any()))
                .thenReturn(new PageImpl<>(List.of(recipe)));
        when(recipeMapper.toRecipeDetailResponse(recipe)).thenReturn(mappedRecipe);

        RecommendationResponse response = recipeService.getTonightsPick();

        assertThat(response.getRecipe()).isSameAs(mappedRecipe);
        assertThat(response.getRecipe().getAuthor().getDisplayName()).isEqualTo("Chef");
    }

    @Test
    void getRecipeSocialProofRedactsDeletedCookerIdentity() {
        SecurityContextHolder.getContext().setAuthentication(
                new UsernamePasswordAuthenticationToken("viewer-1", null, List.of()));

        Recipe recipe = Recipe.builder()
                .id("recipe-1")
                .userId("author-1")
                .status(RecipeStatus.PUBLISHED)
                .recipeVisibility(RecipeVisibility.PUBLIC)
                .cookCount(12)
                .averageRating(4.6)
                .build();
        CookingSession deletedSession = CookingSession.builder()
                .id("session-1")
                .userId("deleted-user")
                .recipeId("recipe-1")
                .status(SessionStatus.POST_DELETED)
                .completedAt(LocalDateTime.of(2026, 4, 23, 10, 0))
                .userDeleted(true)
                .build();

        when(recipeRepository.findById("recipe-1")).thenReturn(java.util.Optional.of(recipe));
        when(cookingSessionRepository.countByRecipeIdAndStatus("recipe-1", SessionStatus.POSTED)).thenReturn(0L);
        when(cookingSessionRepository.findByRecipeIdAndStatusIn(eq("recipe-1"), any(List.class), any()))
                .thenReturn(new PageImpl<>(List.of(deletedSession)));

        RecipeSocialProofResponse response = recipeService.getRecipeSocialProof("recipe-1");

        assertThat(response.getRecentCookers()).hasSize(1);
        assertThat(response.getRecentCookers().get(0).getUserId()).isNull();
        assertThat(response.getRecentCookers().get(0).getDisplayName()).isEqualTo("Deleted User");
        assertThat(response.getRecentCookers().get(0).getUsername()).isNull();
        assertThat(response.getRecentCookers().get(0).getAvatarUrl()).isNull();
        verify(profileProvider, never()).getBasicProfile("deleted-user");
    }

    @Test
    void getRecipeSocialProofKeepsDistinctRecentCookersOnly() {
        SecurityContextHolder.getContext().setAuthentication(
                new UsernamePasswordAuthenticationToken("viewer-1", null, List.of()));

        Recipe recipe = Recipe.builder()
                .id("recipe-1")
                .userId("author-1")
                .status(RecipeStatus.PUBLISHED)
                .recipeVisibility(RecipeVisibility.PUBLIC)
                .cookCount(80)
                .averageRating(4.2)
                .build();
        CookingSession newestCook = CookingSession.builder()
                .id("session-1")
                .userId("user-1")
                .recipeId("recipe-1")
                .status(SessionStatus.POSTED)
                .completedAt(LocalDateTime.of(2026, 4, 24, 12, 0))
                .build();
        CookingSession duplicateCook = CookingSession.builder()
                .id("session-2")
                .userId("user-1")
                .recipeId("recipe-1")
                .status(SessionStatus.COMPLETED)
                .completedAt(LocalDateTime.of(2026, 4, 24, 11, 30))
                .build();
        CookingSession secondCooker = CookingSession.builder()
                .id("session-3")
                .userId("user-2")
                .recipeId("recipe-1")
                .status(SessionStatus.COMPLETED)
                .completedAt(LocalDateTime.of(2026, 4, 24, 11, 0))
                .build();

        when(recipeRepository.findById("recipe-1")).thenReturn(Optional.of(recipe));
        when(cookingSessionRepository.countByRecipeIdAndStatus("recipe-1", SessionStatus.POSTED)).thenReturn(1L);
        when(cookingSessionRepository.findByRecipeIdAndStatusIn(eq("recipe-1"), any(List.class), any()))
                .thenReturn(new PageImpl<>(List.of(newestCook, duplicateCook, secondCooker)));
        when(profileProvider.getBasicProfile("user-1")).thenReturn(
                BasicProfileInfo.builder().username("user1").displayName("User One").avatarUrl(null).build());
        when(profileProvider.getBasicProfile("user-2")).thenReturn(
                BasicProfileInfo.builder().username("user2").displayName("User Two").avatarUrl(null).build());

        RecipeSocialProofResponse response = recipeService.getRecipeSocialProof("recipe-1");

        assertThat(response.getRecentCookers()).hasSize(2);
        assertThat(response.getRecentCookers())
                .extracting(RecipeSocialProofResponse.RecentCooker::getUserId)
                .containsExactly("user-1", "user-2");
        assertThat(response.getRecentCookers().get(0).getCompletedAt())
                .isEqualTo(LocalDateTime.of(2026, 4, 24, 12, 0));
    }

    @Test
    void getRecentCooksOfMyRecipesRedactsDeletedCookerIdentity() {
        SecurityContextHolder.getContext().setAuthentication(
                new UsernamePasswordAuthenticationToken("author-1", null, List.of()));

        Recipe recipe = Recipe.builder()
                .id("recipe-1")
                .userId("author-1")
                .status(RecipeStatus.PUBLISHED)
                .build();
        CookingSession deletedSession = CookingSession.builder()
                .id("session-1")
                .userId("deleted-user")
                .recipeId("recipe-1")
                .recipeTitle("Braised Beans")
                .status(SessionStatus.COMPLETED)
                .completedAt(LocalDateTime.of(2026, 4, 23, 10, 0))
                .baseXpAwarded(45.0)
                .rating(4)
                .userDeleted(true)
                .build();

        when(recipeRepository.findByUserIdAndStatus("author-1", RecipeStatus.PUBLISHED)).thenReturn(List.of(recipe));
        when(cookingSessionRepository.findByRecipeIdInAndStatus(eq(List.of("recipe-1")), eq(SessionStatus.COMPLETED), any()))
                .thenReturn(new PageImpl<>(List.of(deletedSession)));

        RecentCookResponse response = recipeService.getRecentCooksOfMyRecipes(0, 10);

        assertThat(response.getCooks()).hasSize(1);
        assertThat(response.getCooks().get(0).getCookUserId()).isNull();
        assertThat(response.getCooks().get(0).getCookDisplayName()).isEqualTo("Deleted User");
        assertThat(response.getCooks().get(0).getCookUsername()).isNull();
        assertThat(response.getCooks().get(0).getCookAvatarUrl()).isNull();
        verify(profileProvider, never()).getBasicProfile("deleted-user");
    }
}
