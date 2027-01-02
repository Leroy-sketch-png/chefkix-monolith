package com.chefkix.culinary.features.session.service;

import static org.assertj.core.api.Assertions.assertThat;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyDouble;
import static org.mockito.ArgumentMatchers.anyInt;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.contains;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.doThrow;
import static org.mockito.Mockito.lenient;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.times;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import com.chefkix.culinary.common.enums.SessionStatus;
import com.chefkix.culinary.common.helper.RecipeHelper;
import com.chefkix.culinary.features.challenge.dto.response.ChallengeRewardResult;
import com.chefkix.culinary.features.challenge.service.ChallengeService;
import com.chefkix.culinary.features.duel.service.DuelService;
import com.chefkix.culinary.features.recipe.entity.Recipe;
import com.chefkix.culinary.features.recipe.entity.Step;
import com.chefkix.culinary.features.recipe.repository.RecipeRepository;
import com.chefkix.culinary.features.room.repository.CookingRoomRedisRepository;
import com.chefkix.culinary.features.room.model.CookingRoom;
import com.chefkix.culinary.features.room.model.RoomParticipant;
import com.chefkix.culinary.features.session.dto.request.CompleteSessionRequest;
import com.chefkix.culinary.features.session.dto.request.CompleteStepRequest;
import com.chefkix.culinary.features.session.dto.request.SessionLinkingRequest;
import com.chefkix.culinary.features.session.dto.request.RecoveryDecisionRequest;
import com.chefkix.culinary.features.session.dto.request.RecoveryUndoRequest;
import com.chefkix.culinary.features.session.dto.response.CompleteStepResponse;
import com.chefkix.culinary.features.session.dto.response.SessionAbandonResponse;
import com.chefkix.culinary.features.session.dto.response.SessionCompletionResponse;
import com.chefkix.culinary.features.session.dto.response.SessionLinkingResponse;
import com.chefkix.culinary.features.session.dto.response.CurrentSessionResponse;
import com.chefkix.culinary.features.session.entity.CookingSession;
import com.chefkix.culinary.features.session.mapper.CookingSessionMapper;
import com.chefkix.culinary.features.session.repository.ActiveCookingRedisRepository;
import com.chefkix.culinary.features.session.repository.CookingSessionRepository;
import com.chefkix.shared.exception.AppException;
import com.chefkix.shared.dto.ApiResponse;
import com.chefkix.shared.exception.GlobalExceptionHandler;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.chefkix.culinary.common.enums.RecipeStatus;
import com.chefkix.culinary.common.enums.RecipeVisibility;
import com.chefkix.culinary.common.enums.TimerEventType;
import com.chefkix.culinary.common.enums.Difficulty;
import com.chefkix.culinary.features.session.dto.request.StartSessionRequest;
import com.chefkix.culinary.features.session.dto.request.TimerEventRequest;
import com.chefkix.culinary.features.session.dto.response.StartSessionResponse;
import com.chefkix.culinary.features.session.dto.response.FriendCookingActivityResponse;
import com.chefkix.culinary.features.session.dto.response.CookCardDataResponse;
import com.chefkix.culinary.features.session.model.ActiveCookingPresence;
import com.chefkix.shared.exception.ErrorCode;
import com.chefkix.identity.api.dto.BasicProfileInfo;
import com.chefkix.identity.api.dto.CompletionRequest;
import com.chefkix.identity.api.dto.CompletionResult;
import java.time.LocalDateTime;
import java.time.ZoneOffset;
import java.util.ArrayList;
import com.chefkix.identity.api.ProfileProvider;
import com.chefkix.social.api.PostProvider;
import com.chefkix.social.api.dto.PostLinkInfo;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.nio.file.Path;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.EnumSource;
import org.junit.jupiter.params.provider.ValueSource;
import org.mockito.ArgumentCaptor;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.core.context.SecurityContextHolder;

@ExtendWith(MockitoExtension.class)
class CookingSessionServiceTest {

    @Mock
    private CookingSessionRepository sessionRepository;
    @Mock
    private RecipeRepository recipeRepository;
    @Mock
    private CookingSessionMapper sessionMapper;
    @Mock
    private ChallengeService challengeService;
    @Mock
    private RecipeHelper helper;
    @Mock
    private ProfileProvider profileProvider;
    @Mock
    private PostProvider postProvider;
    @Mock
    private CookingRoomRedisRepository roomRepository;
    @Mock
    private ActiveCookingRedisRepository activeCookingRepository;
    @Mock
    private com.chefkix.culinary.features.achievement.service.AchievementService achievementService;
    @Mock
    private DuelService duelService;

    @InjectMocks
    private CookingSessionService cookingSessionService;

    @AfterEach
    void clearSecurityContext() {
        SecurityContextHolder.clearContext();
    }

    @Test
    void getCurrentSessionReturnsNullWhenNoActiveOrPausedSessionExists() {
        authenticate("user-1");
        when(sessionRepository.findFirstByUserIdAndStatusIn(
                "user-1",
                List.of(SessionStatus.IN_PROGRESS, SessionStatus.PAUSED)
        )).thenReturn(Optional.empty());

        CurrentSessionResponse response = cookingSessionService.getCurrentSession();

        assertThat(response).isNull();
        verify(recipeRepository, never()).findById(anyString());
        verify(helper, never()).mapToCurrentSessionResponse(any(), any());
    }

    @ParameterizedTest
    @EnumSource(value = SessionStatus.class, names = {"IN_PROGRESS", "PAUSED"})
    void getCurrentSessionRestoresEveryResumableStatus(SessionStatus status) {
        authenticate("user-1");
        CookingSession session = CookingSession.builder()
                .id("session-1")
                .userId("user-1")
                .recipeId("recipe-1")
                .status(status)
                .build();
        Recipe recipe = Recipe.builder().id("recipe-1").title("Spicy Noodles").build();
        CurrentSessionResponse expected = CurrentSessionResponse.builder()
                .sessionId("session-1")
                .recipeId("recipe-1")
                .status(status)
                .build();
        when(sessionRepository.findFirstByUserIdAndStatusIn(
                "user-1",
                List.of(SessionStatus.IN_PROGRESS, SessionStatus.PAUSED)
        )).thenReturn(Optional.of(session));
        when(recipeRepository.findById("recipe-1")).thenReturn(Optional.of(recipe));
        when(helper.mapToCurrentSessionResponse(session, recipe)).thenReturn(expected);

        CurrentSessionResponse response = cookingSessionService.getCurrentSession();

        assertThat(response).isSameAs(expected);
        verify(helper).calculateRemainingTime(session);
    }

    @Test
    void markLinkedPostDeletedTransitionsPostedSessions() {
        LocalDateTime linkedAt = LocalDateTime.now(ZoneOffset.UTC).minusDays(2);
        CookingSession session = CookingSession.builder()
                .id("session-1")
                .status(SessionStatus.POSTED)
                .postId("post-1")
                .baseXpAwarded(30.0)
                .remainingXpAwarded(70.0)
            .linkedAt(linkedAt)
                .build();

        when(sessionRepository.findAllByPostIdAndStatus("post-1", SessionStatus.POSTED))
                .thenReturn(List.of(session));

        int updated = cookingSessionService.markLinkedPostDeleted("post-1");

        assertThat(updated).isEqualTo(1);
        assertThat(session.getStatus()).isEqualTo(SessionStatus.POST_DELETED);
        assertThat(session.getPostId()).isNull();
        assertThat(session.getPostDeletedAt()).isNotNull();
        assertThat(session.getBaseXpAwarded()).isEqualTo(30.0);
        assertThat(session.getRemainingXpAwarded()).isEqualTo(70.0);
        assertThat(session.getLinkedAt()).isEqualTo(linkedAt);
        verify(sessionRepository).saveAll(org.mockito.ArgumentMatchers.<CookingSession>anyList());
    }

        @Test
        void markLinkedPostDeletedTransitionsAllPostedSessionsForSamePost() {
        LocalDateTime firstLinkedAt = LocalDateTime.now(ZoneOffset.UTC).minusDays(3);
        LocalDateTime secondLinkedAt = LocalDateTime.now(ZoneOffset.UTC).minusDays(1);
        CookingSession firstSession = CookingSession.builder()
            .id("session-1")
            .status(SessionStatus.POSTED)
            .postId("post-1")
            .baseXpAwarded(30.0)
            .remainingXpAwarded(70.0)
            .linkedAt(firstLinkedAt)
            .build();
        CookingSession secondSession = CookingSession.builder()
            .id("session-2")
            .status(SessionStatus.POSTED)
            .postId("post-1")
            .baseXpAwarded(25.0)
            .remainingXpAwarded(45.0)
            .linkedAt(secondLinkedAt)
            .build();

        when(sessionRepository.findAllByPostIdAndStatus("post-1", SessionStatus.POSTED))
            .thenReturn(List.of(firstSession, secondSession));

        int updated = cookingSessionService.markLinkedPostDeleted("post-1");

        assertThat(updated).isEqualTo(2);
        assertThat(firstSession.getStatus()).isEqualTo(SessionStatus.POST_DELETED);
        assertThat(secondSession.getStatus()).isEqualTo(SessionStatus.POST_DELETED);
        assertThat(firstSession.getPostId()).isNull();
        assertThat(secondSession.getPostId()).isNull();
        assertThat(firstSession.getPostDeletedAt()).isNotNull();
        assertThat(secondSession.getPostDeletedAt()).isEqualTo(firstSession.getPostDeletedAt());
        assertThat(firstSession.getLinkedAt()).isEqualTo(firstLinkedAt);
        assertThat(secondSession.getLinkedAt()).isEqualTo(secondLinkedAt);
        assertThat(firstSession.getRemainingXpAwarded()).isEqualTo(70.0);
        assertThat(secondSession.getRemainingXpAwarded()).isEqualTo(45.0);
        verify(sessionRepository).saveAll(org.mockito.ArgumentMatchers.<CookingSession>anyList());
        }

    @Test
    void markLinkedPostDeletedSkipsWhenNothingMatches() {
        when(sessionRepository.findAllByPostIdAndStatus("post-1", SessionStatus.POSTED))
                .thenReturn(List.of());

        int updated = cookingSessionService.markLinkedPostDeleted("post-1");

        assertThat(updated).isZero();
        verify(sessionRepository, never()).saveAll(org.mockito.ArgumentMatchers.<CookingSession>anyList());
    }

    @Test
    void linkSessionPublishesLinkPostXpWithRecipeContext() throws Exception {
        String userId = "user-1";
        String sessionId = "session-1";
        String postId = "post-1";
        PostLinkInfo postLinkInfo = PostLinkInfo.builder()
            .postId(postId)
            .sessionId(sessionId)
            .postType("RECENT_COOK").manualCookingPost(true)
            .userId(userId)
            .photoCount(2)
            .build();
        CookingSession session = CookingSession.builder()
            .id(sessionId)
            .userId(userId)
            .recipeId("recipe-1")
            .status(SessionStatus.COMPLETED)
            .baseXpAwarded(30.0)
            .pendingXp(70.0)
            .build();
        Recipe recipe = Recipe.builder()
            .id("recipe-1")
            .title("Spicy Noodles")
            .userId("creator-1")
            .xpReward(100)
            .rewardBadges(List.of("🔥"))
            .build();
        SessionLinkingRequest request = new SessionLinkingRequest();
        request.setPostId(postId);

        when(helper.validateSessionForLinking(sessionId, userId, postId)).thenReturn(session);
        when(helper.validateAndGetPost(postId, userId)).thenReturn(postLinkInfo);
        when(recipeRepository.findById("recipe-1")).thenReturn(Optional.of(recipe));
        when(helper.calculateFinalXpForLinking(session, postLinkInfo)).thenReturn(70);
        when(helper.processCreatorBonus(recipe, userId, sessionId)).thenReturn(false);

        CurrentSessionResponse completed = CurrentSessionResponse.builder()
            .sessionId(sessionId).recipeId(recipe.getId()).status(session.getStatus()).pendingXp(70)
            .recipe(CurrentSessionResponse.SessionRecipeInfo.builder().title(recipe.getTitle()).build())
            .build();
        SessionLinkingResponse linking = cookingSessionService.linkSession(userId, sessionId, request);

        verify(postProvider).updatePostXp(postId, 70.0);
        verify(helper).sendXpEventWithBadges(
            userId,
            70.0,
            "LINKING_POST",
            sessionId,
            "Linking Post ID: " + postId,
            List.of("🔥"),
            "recipe-1");
        assertThat(linking.getXpAwarded()).isEqualTo(70);
        assertThat(session.getStatus()).isEqualTo(SessionStatus.POSTED);
        String receiptPath = System.getProperty("cookShareReceiptPath");
        if (receiptPath != null) {
            CurrentSessionResponse posted = CurrentSessionResponse.builder()
                .sessionId(session.getId()).recipeId(session.getRecipeId()).status(session.getStatus())
                .postId(session.getPostId()).pendingXp(session.getPendingXp().intValue())
                .remainingXpAwarded(session.getRemainingXpAwarded().intValue()).build();
            GlobalExceptionHandler errors = new GlobalExceptionHandler();
            var conflict = errors.handleAppException(new AppException(ErrorCode.SESSION_ALREADY_LINKED));
            var failure = errors.handleAppException(new AppException(ErrorCode.POST_SERVICE_ERROR));
            new ObjectMapper().writeValue(Path.of(receiptPath).toFile(), Map.of(
                "completed", ApiResponse.success(completed),
                "linked", ApiResponse.success(linking),
                "posted", ApiResponse.success(posted),
                "alreadyLinked", conflict.getBody(),
                "linkFailed", failure.getBody()
            ));
        }
    }

    @Test
    void linkSessionPersistsDecayedPostLinkOutcomeOnSession() {
        String userId = "user-1";
        String sessionId = "session-1";
        String postId = "post-1";
        PostLinkInfo postLinkInfo = PostLinkInfo.builder()
            .postId(postId)
            .sessionId(sessionId)
            .postType("RECENT_COOK").manualCookingPost(true)
            .userId(userId)
            .photoCount(1)
            .build();
        CookingSession session = CookingSession.builder()
            .id(sessionId)
            .userId(userId)
            .recipeId("recipe-1")
            .status(SessionStatus.COMPLETED)
            .baseXpAwarded(30.0)
            .pendingXp(70.0)
            .build();
        Recipe recipe = Recipe.builder()
            .id("recipe-1")
            .title("Spicy Noodles")
            .userId("creator-1")
            .xpReward(100)
            .rewardBadges(List.of("🔥"))
            .build();
        SessionLinkingRequest request = new SessionLinkingRequest();
        request.setPostId(postId);

        when(helper.validateSessionForLinking(sessionId, userId, postId)).thenReturn(session);
        when(helper.validateAndGetPost(postId, userId)).thenReturn(postLinkInfo);
        when(recipeRepository.findById("recipe-1")).thenReturn(Optional.of(recipe));
        when(helper.calculateFinalXpForLinking(session, postLinkInfo)).thenReturn(17);
        when(helper.processCreatorBonus(recipe, userId, sessionId)).thenReturn(false);

        SessionLinkingResponse response = cookingSessionService.linkSession(userId, sessionId, request);

        assertThat(response.getSessionId()).isEqualTo(sessionId);
        assertThat(response.getPostId()).isEqualTo(postId);
        assertThat(response.getXpAwarded()).isEqualTo(17);
        assertThat(response.getTotalXpForRecipe()).isEqualTo(47);
        assertThat(response.isCreatorBonusAwarded()).isFalse();
        assertThat(response.getBadgesEarned()).containsExactly("🔥");
        assertThat(session.getStatus()).isEqualTo(SessionStatus.POSTED);
        assertThat(session.getPostId()).isEqualTo(postId);
        assertThat(session.getPendingXp()).isZero();
        assertThat(session.getRemainingXpAwarded()).isEqualTo(17.0);
        assertThat(session.getLinkedAt()).isNotNull();

        verify(postProvider).updatePostXp(postId, 17.0);
        verify(helper).updateSessionRecipeStatsOnce("recipe-1", sessionId, true, 17);
        verify(sessionRepository, times(2)).save(session);
    }

    @Test
    void linkSessionFailsBeforeAwardingXpWhenPostXpPersistenceFails() {
        String userId = "user-1";
        String sessionId = "session-1";
        String postId = "post-1";
        CookingSession session = CookingSession.builder()
            .id(sessionId)
            .userId(userId)
            .recipeId("recipe-1")
            .status(SessionStatus.COMPLETED)
            .baseXpAwarded(30.0)
            .pendingXp(70.0)
            .build();
        Recipe recipe = Recipe.builder()
            .id("recipe-1")
            .title("Spicy Noodles")
            .userId("creator-1")
            .xpReward(100)
            .rewardBadges(List.of("🔥"))
            .build();
        SessionLinkingRequest request = new SessionLinkingRequest();
        request.setPostId(postId);

        when(helper.validateSessionForLinking(sessionId, userId, postId)).thenReturn(session);
        when(helper.validateAndGetPost(postId, userId)).thenReturn(PostLinkInfo.builder()
            .postId(postId)
            .sessionId(sessionId)
            .postType("RECENT_COOK").manualCookingPost(true)
            .userId(userId)
            .photoCount(2)
            .build());
        when(recipeRepository.findById("recipe-1")).thenReturn(Optional.of(recipe));
        when(helper.calculateFinalXpForLinking(session, PostLinkInfo.builder()
            .postId(postId)
            .sessionId(sessionId)
            .postType("RECENT_COOK").manualCookingPost(true)
            .userId(userId)
            .photoCount(2)
            .build())).thenReturn(70);
        doThrow(new RuntimeException("social down"))
            .when(postProvider)
            .updatePostXp(postId, 70.0);

        AppException thrown = assertThrows(
            AppException.class,
            () -> cookingSessionService.linkSession(userId, sessionId, request));

        assertThat(thrown.getErrorCode()).isEqualTo(ErrorCode.POST_SERVICE_ERROR);
        verify(helper, never()).updateRecipeStats(any(), eq(0), eq(70));
        verify(helper, never()).sendXpEventWithBadges(any(), anyDouble(), any(), any(), any(), any(), any());
        verify(helper, never()).processCreatorBonus(any(), any(), any());
        verify(sessionRepository).save(org.mockito.ArgumentMatchers.same(session));
    }

    @Test
    void linkSessionRejectsWhenSessionAlreadyLinkedViaPostDeleted() {
        String userId = "user-1";
        String sessionId = "session-1";
        String postId = "post-2";
        SessionLinkingRequest request = new SessionLinkingRequest();
        request.setPostId(postId);

        when(helper.validateSessionForLinking(sessionId, userId, postId))
            .thenThrow(new AppException(ErrorCode.SESSION_ALREADY_LINKED));

        AppException thrown = assertThrows(
            AppException.class,
            () -> cookingSessionService.linkSession(userId, sessionId, request));

        assertThat(thrown.getErrorCode()).isEqualTo(ErrorCode.SESSION_ALREADY_LINKED);
        verify(postProvider, never()).updatePostXp(anyString(), anyDouble());
        verify(helper, never()).updateRecipeStats(anyString(), anyInt(), anyInt());
        verify(helper, never()).sendXpEventWithBadges(any(), anyDouble(), any(), any(), any(), any(), any());
        verify(helper, never()).processCreatorBonus(any(), any(), any());
        verify(sessionRepository, never()).save(any());
    }

    @Test
    void completeSessionRejectsWhenSessionIsNotInProgress() {
        String userId = "user-1";
        String sessionId = "session-1";
        CookingSession session = CookingSession.builder()
            .id(sessionId)
            .userId(userId)
            .recipeId("recipe-1")
            .status(SessionStatus.PAUSED)
            .build();

        when(sessionRepository.findById(sessionId)).thenReturn(Optional.of(session));

        AppException thrown = assertThrows(
            AppException.class,
            () -> cookingSessionService.completeSession(userId, sessionId, buildCompletionRequest()));

        assertThat(thrown.getErrorCode()).isEqualTo(ErrorCode.INVALID_ACTION);
        verify(recipeRepository, never()).findById(anyString());
        verify(profileProvider, never()).updateAfterCompletion(any());
        verify(sessionRepository, never()).save(org.mockito.ArgumentMatchers.same(session));
    }

    @Test
    void completeSessionRejectsWhenNoStepsWereCompleted() {
        String userId = "user-1";
        String sessionId = "session-1";
        CookingSession session = buildActiveSession(userId, sessionId, "recipe-1");
        Recipe recipe = buildRecipe("recipe-1", "Spicy Noodles", 100);
        session.setCompletedSteps(new ArrayList<>());

        when(sessionRepository.findById(sessionId)).thenReturn(Optional.of(session));
        when(recipeRepository.findById("recipe-1")).thenReturn(Optional.of(recipe));

        AppException thrown = assertThrows(
            AppException.class,
            () -> cookingSessionService.completeSession(userId, sessionId, buildCompletionRequest()));

        assertThat(thrown.getErrorCode()).isEqualTo(ErrorCode.INVALID_ACTION);
        verify(profileProvider, never()).updateAfterCompletion(any());
        verify(sessionRepository, never()).save(org.mockito.ArgumentMatchers.same(session));
    }

    @Test
    void privateCompletionKeepsXpButDoesNotPublishRecentCook() {
        String userId = "owner";
        String sessionId = "private-cook";
        Recipe recipe = buildRecipe("private-recipe", "Private fixture", 100);
        recipe.setRecipeVisibility(RecipeVisibility.PRIVATE);
        CookingSession session = buildActiveSession(userId, sessionId, recipe.getId());
        when(sessionRepository.findById(sessionId)).thenReturn(Optional.of(session));
        when(recipeRepository.findById(recipe.getId())).thenReturn(Optional.of(recipe));
        when(helper.calculateMasteryMultiplier(userId, recipe.getId())).thenReturn(1.0);
        lenient().when(profileProvider.isShowCookingActivity(userId)).thenReturn(true);
        lenient().when(profileProvider.getBasicProfile(userId))
            .thenReturn(BasicProfileInfo.builder().userId(userId).build());
        when(profileProvider.updateAfterCompletion(any(CompletionRequest.class)))
            .thenReturn(CompletionResult.builder().userId(userId).build());

        SessionCompletionResponse response = cookingSessionService.completeSession(userId, sessionId, buildCompletionRequest());

        assertThat(response.getXpDeliveryStatus()).isEqualTo("APPLIED");
        assertThat(response.getBaseXpAwarded()).isPositive();
        verify(profileProvider).updateAfterCompletion(any(CompletionRequest.class));
        verify(postProvider, never()).createRecentCookPost(any());
    }

    @Test
    void platformRecipeCompletesWithoutInventingACreator() {
        String userId = "cook";
        String sessionId = "session";
        Recipe recipe = buildRecipe("recipe", "Platform recipe", 0);
        recipe.setUserId(null);
        recipe.setEditorialAuthorKey("chefkix-platform");
        recipe.setRecipeVisibility(RecipeVisibility.PUBLIC);
        CookingSession session = buildActiveSession(userId, sessionId, recipe.getId());
        when(sessionRepository.findById(sessionId)).thenReturn(Optional.of(session));
        when(recipeRepository.findById(recipe.getId())).thenReturn(Optional.of(recipe));
        when(helper.calculateMasteryMultiplier(userId, recipe.getId())).thenReturn(1.0);
        when(profileProvider.isShowCookingActivity(userId)).thenReturn(false);
        when(profileProvider.updateAfterCompletion(any(CompletionRequest.class)))
                .thenReturn(CompletionResult.builder().userId(userId).build());
        var result = cookingSessionService.completeSession(userId, sessionId, buildCompletionRequest());
        assertThat(result.getStatus()).isEqualTo("COMPLETED");
        verify(helper, never()).processCreatorBonus(any(), any(), any());
    }

    @Test
    void linkingPlatformRecipeDoesNotSendCreatorBonus() {
        CookingSession session = CookingSession.builder().id("s").userId("u").recipeId("r")
                .status(SessionStatus.COMPLETED).baseXpAwarded(0.0).pendingXp(0.0).build();
        Recipe recipe = Recipe.builder().id("r").editorialAuthorKey("chefkix-platform").build();
        SessionLinkingRequest request = new SessionLinkingRequest();
        request.setPostId("p");
        when(helper.validateSessionForLinking("s", "u", "p")).thenReturn(session);
        when(helper.validateAndGetPost("p", "u")).thenReturn(PostLinkInfo.builder()
                .postId("p").userId("u").sessionId("s").postType("RECENT_COOK")
                .manualCookingPost(true).build());
        when(recipeRepository.findById("r")).thenReturn(Optional.of(recipe));
        when(helper.calculateFinalXpForLinking(session, helper.validateAndGetPost("p", "u"))).thenReturn(0);
        var response = cookingSessionService.linkSession("u", "s", request);
        assertThat(response.isCreatorBonusAwarded()).isFalse();
        verify(helper, never()).processCreatorBonus(any(), any(), any());
    }

    @Test
    void completeSessionContinuesWhenRecentCookAutoDraftFailsAndSyncCarriesCookingContext() {
        String userId = "user-1";
        String sessionId = "session-1";
        CookingSession session = buildActiveSession(userId, sessionId, "recipe-1");
        Recipe recipe = buildRecipe("recipe-1", "Spicy Noodles", 100);
        ChallengeRewardResult weeklyReward = ChallengeRewardResult.builder()
            .challengeKind("WEEKLY")
            .challengeId("weekly-1")
            .bonusXp(10)
            .challengeTitle("Weekly Heat")
            .build();

        when(sessionRepository.findById(sessionId)).thenReturn(Optional.of(session));
        when(recipeRepository.findById("recipe-1")).thenReturn(Optional.of(recipe));
        when(helper.calculateMasteryMultiplier(userId, "recipe-1")).thenReturn(1.0);
        when(challengeService.checkAndCompleteChallenge(userId, recipe)).thenReturn(Optional.empty());
        when(challengeService.checkAndCompleteWeeklyChallenge(userId, recipe)).thenReturn(Optional.of(weeklyReward));
        when(challengeService.checkAndAdvanceSeasonalChallenge(userId, recipe)).thenReturn(Optional.empty());
        when(profileProvider.isShowCookingActivity(userId)).thenReturn(true);
        when(profileProvider.getBasicProfile(userId)).thenReturn(BasicProfileInfo.builder()
            .userId(userId)
            .displayName("Chef Kix")
            .avatarUrl("/avatar.png")
            .build());
        doThrow(new RuntimeException("post service down"))
            .when(postProvider)
            .createRecentCookPost(any());
        when(profileProvider.updateAfterCompletion(any(CompletionRequest.class))).thenReturn(CompletionResult.builder()
            .userId(userId)
            .currentLevel(2)
            .currentXP(40)
            .currentXPGoal(1000)
            .completionCount(5)
            .xpToNextLevel(960)
            .build());
        when(achievementService.evaluateAfterCookingCompletion(userId, session, recipe)).thenReturn(List.of());

        SessionCompletionResponse response = cookingSessionService.completeSession(userId, sessionId, buildCompletionRequest());

        ArgumentCaptor<CompletionRequest> completionCaptor = ArgumentCaptor.forClass(CompletionRequest.class);
        verify(profileProvider).updateAfterCompletion(completionCaptor.capture());
        CompletionRequest completionRequest = completionCaptor.getValue();

        assertThat(completionRequest.getRecipeId()).isEqualTo("recipe-1");
        assertThat(completionRequest.isChallengeCompleted()).isTrue();
        assertThat(completionRequest.getXpAmount()).isEqualTo(40);
        assertThat(response.getStatus()).isEqualTo("COMPLETED");
        assertThat(response.getCompletedAt()).isEqualTo(session.getCompletedAt());
        assertThat(java.time.Duration.between(response.getCompletedAt(), response.getPostDeadline()).toDays())
            .isEqualTo(14);
        assertThat(response.getBaseXpAwarded()).isEqualTo(40);
        assertThat(response.getRecipeXpAwarded()).isEqualTo(30);
        assertThat(response.getCoOpBonusXp()).isZero();
        assertThat(response.getPendingXp()).isEqualTo(70);
        assertThat(response.getXpDeliveryStatus()).isEqualTo("APPLIED");
        assertThat(response.getCompletedChallengeRewards())
            .extracting(ChallengeRewardResult::getChallengeKind,
                ChallengeRewardResult::getChallengeId,
                ChallengeRewardResult::getBonusXp)
            .containsExactly(org.assertj.core.groups.Tuple.tuple("WEEKLY", "weekly-1", 10));
        assertThat(session.getStatus()).isEqualTo(SessionStatus.COMPLETED);
    }

    @Test
    void completeSessionFallsBackToKafkaWithRecipeAndChallengeContextWhenSyncFails() {
        String userId = "user-1";
        String sessionId = "session-1";
        CookingSession session = buildActiveSession(userId, sessionId, "recipe-1");
        Recipe recipe = buildRecipe("recipe-1", "Spicy Noodles", 100);
        ChallengeRewardResult seasonalReward = ChallengeRewardResult.builder()
            .challengeKind("SEASONAL")
            .challengeId("season-1")
            .bonusXp(20)
            .challengeTitle("Season Sprint")
            .build();

        when(sessionRepository.findById(sessionId)).thenReturn(Optional.of(session));
        when(recipeRepository.findById("recipe-1")).thenReturn(Optional.of(recipe));
        when(helper.calculateMasteryMultiplier(userId, "recipe-1")).thenReturn(1.0);
        when(challengeService.checkAndCompleteChallenge(userId, recipe)).thenReturn(Optional.empty());
        when(challengeService.checkAndCompleteWeeklyChallenge(userId, recipe)).thenReturn(Optional.empty());
        when(challengeService.checkAndAdvanceSeasonalChallenge(userId, recipe)).thenReturn(Optional.of(seasonalReward));
        when(profileProvider.isShowCookingActivity(userId)).thenReturn(false);
        when(profileProvider.updateAfterCompletion(any(CompletionRequest.class)))
            .thenThrow(new RuntimeException("identity down"));
        when(achievementService.evaluateAfterCookingCompletion(userId, session, recipe)).thenReturn(List.of());

        SessionCompletionResponse response = cookingSessionService.completeSession(userId, sessionId, buildCompletionRequest());

        verify(helper).sendXpEventWithChallenge(
            eq(userId),
            eq(50.0),
            eq("COOKING_SESSION"),
            eq(sessionId),
            contains("Season Sprint"),
            eq(true),
            eq("recipe-1"));
        assertThat(response.getBaseXpAwarded()).isEqualTo(50);
        assertThat(response.getRecipeXpAwarded()).isEqualTo(30);
        assertThat(response.getCoOpBonusXp()).isZero();
        assertThat(response.getPendingXp()).isEqualTo(70);
        assertThat(response.getCurrentXp()).isNull();
        assertThat(response.getXpDeliveryStatus()).isEqualTo("QUEUED");
        assertThat(response.getMessage()).contains("XP is processing").doesNotContain("XP earned");
        assertThat(response.getCompletedChallengeRewards()).singleElement()
            .satisfies(reward -> {
                assertThat(reward.getChallengeKind()).isEqualTo("SEASONAL");
                assertThat(reward.getChallengeId()).isEqualTo("season-1");
                assertThat(reward.getBonusXp()).isEqualTo(20);
            });
    }

    private static void authenticate(String userId) {
        SecurityContextHolder.getContext().setAuthentication(
                new UsernamePasswordAuthenticationToken(userId, null)
        );
    }

    @Test
    void completeSessionReturnsAnEmptyChallengeRewardListWhenNoneComplete() {
        String userId = "user-1";
        String sessionId = "session-1";
        CookingSession session = buildActiveSession(userId, sessionId, "recipe-1");
        Recipe recipe = buildRecipe("recipe-1", "Spicy Noodles", 100);

        when(sessionRepository.findById(sessionId)).thenReturn(Optional.of(session));
        when(recipeRepository.findById("recipe-1")).thenReturn(Optional.of(recipe));
        when(helper.calculateMasteryMultiplier(userId, "recipe-1")).thenReturn(1.0);
        when(challengeService.checkAndCompleteChallenge(userId, recipe)).thenReturn(Optional.empty());
        when(challengeService.checkAndCompleteWeeklyChallenge(userId, recipe)).thenReturn(Optional.empty());
        when(challengeService.checkAndAdvanceSeasonalChallenge(userId, recipe)).thenReturn(Optional.empty());
        when(profileProvider.isShowCookingActivity(userId)).thenReturn(false);
        when(profileProvider.updateAfterCompletion(any(CompletionRequest.class))).thenReturn(CompletionResult.builder()
            .userId(userId).currentLevel(1).currentXP(30).currentXPGoal(1000)
            .completionCount(1).xpToNextLevel(970).build());
        when(achievementService.evaluateAfterCookingCompletion(userId, session, recipe)).thenReturn(List.of());

        SessionCompletionResponse response = cookingSessionService.completeSession(
            userId, sessionId, buildCompletionRequest());

        assertThat(response.getCompletedChallengeRewards()).isEmpty();
        assertThat(response.getRecipeXpAwarded()).isEqualTo(30);
        assertThat(response.getCoOpBonusXp()).isZero();
        assertThat(response.getBaseXpAwarded()).isEqualTo(30);
        assertThat(response.getXpDeliveryStatus()).isEqualTo("APPLIED");
        assertThat(response.getMessage()).contains("XP earned");
    }

    @Test
    void completeSessionReconcilesSimultaneousChallengeAndDuoRewards() {
        String userId = "user-1";
        String sessionId = "session-1";
        CookingSession session = buildActiveSession(userId, sessionId, "recipe-1");
        session.setRoomCode("ROOM1");
        Recipe recipe = buildRecipe("recipe-1", "Spicy Noodles", 100);

        ChallengeRewardResult daily = ChallengeRewardResult.builder()
            .challengeKind("DAILY").challengeId("daily-1")
            .challengeTitle("Daily Heat").bonusXp(10).completed(true).build();
        ChallengeRewardResult weekly = ChallengeRewardResult.builder()
            .challengeKind("WEEKLY").challengeId("weekly-1")
            .challengeTitle("Weekly Heat").bonusXp(20).completed(true).build();
        ChallengeRewardResult seasonal = ChallengeRewardResult.builder()
            .challengeKind("SEASONAL").challengeId("season-1")
            .challengeTitle("Season Heat").bonusXp(30).completed(true).build();
        CookingRoom room = CookingRoom.builder()
            .roomCode("ROOM1")
            .participants(List.of(
                RoomParticipant.builder().userId(userId).role("COOK").build(),
                RoomParticipant.builder().userId("user-2").role("COOK").build()))
            .build();

        when(sessionRepository.findById(sessionId)).thenReturn(Optional.of(session));
        when(recipeRepository.findById("recipe-1")).thenReturn(Optional.of(recipe));
        when(helper.calculateMasteryMultiplier(userId, "recipe-1")).thenReturn(1.0);
        when(challengeService.checkAndCompleteChallenge(userId, recipe)).thenReturn(Optional.of(daily));
        when(challengeService.checkAndCompleteWeeklyChallenge(userId, recipe)).thenReturn(Optional.of(weekly));
        when(challengeService.checkAndAdvanceSeasonalChallenge(userId, recipe)).thenReturn(Optional.of(seasonal));
        when(roomRepository.findByRoomCode("ROOM1")).thenReturn(Optional.of(room));
        when(profileProvider.isShowCookingActivity(userId)).thenReturn(false);
        when(profileProvider.updateAfterCompletion(any(CompletionRequest.class))).thenReturn(CompletionResult.builder()
            .userId(userId).currentLevel(1).currentXP(108).currentXPGoal(1000)
            .completionCount(1).xpToNextLevel(892).build());
        when(achievementService.evaluateAfterCookingCompletion(userId, session, recipe)).thenReturn(List.of());

        SessionCompletionResponse response = cookingSessionService.completeSession(
            userId, sessionId, buildCompletionRequest());

        assertThat(response.getRecipeXpAwarded()).isEqualTo(30);
        assertThat(response.getCompletedChallengeRewards()).extracting(ChallengeRewardResult::getBonusXp)
            .containsExactly(10, 20, 30);
        assertThat(response.getCoOpBonusXp()).isEqualTo(18);
        assertThat(response.getBaseXpAwarded()).isEqualTo(108);
        assertThat(response.getPendingXp()).isEqualTo(84);
        assertThat(response.getXpMultiplier()).isEqualTo(1.2);
        assertThat(response.getXpDeliveryStatus()).isEqualTo("APPLIED");
        assertThat(response.getRecipeXpAwarded()
            + response.getCompletedChallengeRewards().stream().mapToInt(ChallengeRewardResult::getBonusXp).sum()
            + response.getCoOpBonusXp()).isEqualTo(response.getBaseXpAwarded());
    }

    @Test
    void pauseSessionRejectsWhenActiveTimersAreRunning() {
        String userId = "user-1";
        String sessionId = "session-1";
        setAuthenticatedUser(userId);

        CookingSession.ActiveTimer activeTimer = CookingSession.ActiveTimer.builder()
            .stepNumber(2)
            .totalSeconds(600)
            .remainingSeconds(420)
            .startedAt(LocalDateTime.now(ZoneOffset.UTC).minusMinutes(3))
            .build();
        CookingSession session = CookingSession.builder()
            .id(sessionId)
            .userId(userId)
            .status(SessionStatus.IN_PROGRESS)
            .activeTimers(new ArrayList<>(List.of(activeTimer)))
            .build();

        when(sessionRepository.findById(sessionId)).thenReturn(Optional.of(session));

        AppException thrown = assertThrows(
            AppException.class,
            () -> cookingSessionService.pauseSession(sessionId));

        assertThat(thrown.getErrorCode()).isEqualTo(ErrorCode.CANNOT_PAUSE_WITH_ACTIVE_TIMERS);
        verify(sessionRepository, never()).save(org.mockito.ArgumentMatchers.same(session));
        verify(activeCookingRepository, never()).removeActive(userId);
    }

    @Test
    void pauseSessionMarksPausedAndSetsThreeHourResumeDeadline() {
        String userId = "user-1";
        String sessionId = "session-1";
        setAuthenticatedUser(userId);

        CookingSession session = CookingSession.builder()
            .id(sessionId)
            .userId(userId)
            .status(SessionStatus.IN_PROGRESS)
            .activeTimers(new ArrayList<>())
            .build();

        when(sessionRepository.findById(sessionId)).thenReturn(Optional.of(session));

        cookingSessionService.pauseSession(sessionId);

        assertThat(session.getStatus()).isEqualTo(SessionStatus.PAUSED);
        assertThat(session.getPausedAt()).isNotNull();
        assertThat(session.getResumeDeadline()).isEqualTo(session.getPausedAt().plusHours(3));
        verify(sessionRepository).save(session);
        verify(activeCookingRepository).removeActive(userId);
    }

    @Test
    void pauseSessionRejectsWhenSessionIsNotInProgress() {
        String userId = "user-1";
        String sessionId = "session-1";
        setAuthenticatedUser(userId);

        CookingSession session = CookingSession.builder()
            .id(sessionId)
            .userId(userId)
            .status(SessionStatus.PAUSED)
            .activeTimers(new ArrayList<>())
            .build();

        when(sessionRepository.findById(sessionId)).thenReturn(Optional.of(session));

        AppException thrown = assertThrows(
            AppException.class,
            () -> cookingSessionService.pauseSession(sessionId));

        assertThat(thrown.getErrorCode()).isEqualTo(ErrorCode.INVALID_ACTION);
        verify(sessionRepository, never()).save(org.mockito.ArgumentMatchers.same(session));
        verify(activeCookingRepository, never()).removeActive(userId);
    }

    @Test
    void pauseSessionAllowsNullActiveTimersAndStillSetsPauseState() {
        String userId = "user-1";
        String sessionId = "session-1";
        setAuthenticatedUser(userId);

        CookingSession session = CookingSession.builder()
            .id(sessionId)
            .userId(userId)
            .status(SessionStatus.IN_PROGRESS)
            .activeTimers(null)
            .build();

        when(sessionRepository.findById(sessionId)).thenReturn(Optional.of(session));

        cookingSessionService.pauseSession(sessionId);

        assertThat(session.getStatus()).isEqualTo(SessionStatus.PAUSED);
        assertThat(session.getPausedAt()).isNotNull();
        assertThat(session.getResumeDeadline()).isEqualTo(session.getPausedAt().plusHours(3));
        verify(sessionRepository).save(session);
        verify(activeCookingRepository).removeActive(userId);
    }

    @ParameterizedTest
    @ValueSource(booleans = {true, false})
    void resumeSessionClearsPauseMetadataAndHonorsActivityPreference(boolean shareActivity) {
        String userId = "user-1";
        String sessionId = "session-1";
        String recipeId = "recipe-1";
        setAuthenticatedUser(userId);

        LocalDateTime pausedAt = LocalDateTime.now(ZoneOffset.UTC).minusMinutes(20);
        LocalDateTime resumeDeadline = pausedAt.plusHours(3);
        CookingSession session = CookingSession.builder()
            .id(sessionId)
            .userId(userId)
            .recipeId(recipeId)
            .recipeTitle("Spicy Noodles")
            .coverImageUrl(List.of("/cover.jpg"))
            .startedAt(pausedAt.minusMinutes(12))
            .currentStep(3)
            .status(SessionStatus.PAUSED)
            .pausedAt(pausedAt)
            .resumeDeadline(resumeDeadline)
            .build();
        Recipe recipe = Recipe.builder()
            .id(recipeId)
            .status(RecipeStatus.PUBLISHED)
            .recipeVisibility(RecipeVisibility.PUBLIC)
            .steps(List.of())
            .build();

        when(sessionRepository.findById(sessionId)).thenReturn(Optional.of(session));
        when(recipeRepository.findById(recipeId)).thenReturn(Optional.of(recipe));
        when(profileProvider.isShowCookingActivity(userId)).thenReturn(shareActivity);
        if (shareActivity) when(profileProvider.getBasicProfile(userId)).thenReturn(BasicProfileInfo.builder()
            .userId(userId)
            .username("chefkix")
            .displayName("Chef Kix")
            .avatarUrl("/avatar.png")
            .build());

        cookingSessionService.resumeSession(sessionId);

        assertThat(session.getStatus()).isEqualTo(SessionStatus.IN_PROGRESS);
        assertThat(session.getPausedAt()).isNull();
        assertThat(session.getResumeDeadline()).isNull();
        verify(sessionRepository).save(session);
        verify(activeCookingRepository, times(shareActivity ? 1 : 0)).setActive(any());
        verify(activeCookingRepository, times(shareActivity ? 0 : 1)).removeActive(userId);
    }

    @Test
    void resumeSessionRejectsWhenSessionIsNotPaused() {
        String userId = "user-1";
        String sessionId = "session-1";
        setAuthenticatedUser(userId);

        CookingSession session = CookingSession.builder()
            .id(sessionId)
            .userId(userId)
            .status(SessionStatus.IN_PROGRESS)
            .build();

        when(sessionRepository.findById(sessionId)).thenReturn(Optional.of(session));

        AppException thrown = assertThrows(
            AppException.class,
            () -> cookingSessionService.resumeSession(sessionId));

        assertThat(thrown.getErrorCode()).isEqualTo(ErrorCode.INVALID_ACTION);
        verify(sessionRepository, never()).save(org.mockito.ArgumentMatchers.same(session));
        verify(activeCookingRepository, never()).setActive(any());
    }

    @Test
    void resumeSessionAllowsNullResumeDeadlineAndStillRestoresPresence() {
        String userId = "user-1";
        String sessionId = "session-1";
        String recipeId = "recipe-1";
        setAuthenticatedUser(userId);

        LocalDateTime pausedAt = LocalDateTime.now(ZoneOffset.UTC).minusMinutes(20);
        CookingSession session = CookingSession.builder()
            .id(sessionId)
            .userId(userId)
            .recipeId(recipeId)
            .recipeTitle("Spicy Noodles")
            .coverImageUrl(List.of("/cover.jpg"))
            .startedAt(pausedAt.minusMinutes(12))
            .currentStep(3)
            .status(SessionStatus.PAUSED)
            .pausedAt(pausedAt)
            .resumeDeadline(null)
            .build();
        Recipe recipe = Recipe.builder()
            .id(recipeId)
            .status(RecipeStatus.PUBLISHED)
            .recipeVisibility(RecipeVisibility.PUBLIC)
            .steps(List.of())
            .build();

        when(sessionRepository.findById(sessionId)).thenReturn(Optional.of(session));
        when(recipeRepository.findById(recipeId)).thenReturn(Optional.of(recipe));
        when(profileProvider.isShowCookingActivity(userId)).thenReturn(true);
        when(profileProvider.getBasicProfile(userId)).thenReturn(BasicProfileInfo.builder()
            .userId(userId)
            .username("chefkix")
            .displayName("Chef Kix")
            .avatarUrl("/avatar.png")
            .build());

        cookingSessionService.resumeSession(sessionId);

        assertThat(session.getStatus()).isEqualTo(SessionStatus.IN_PROGRESS);
        assertThat(session.getPausedAt()).isNull();
        assertThat(session.getResumeDeadline()).isNull();
        verify(sessionRepository).save(session);
        verify(activeCookingRepository).setActive(any());
    }

    @Test
    void resumeSessionRejectsExpiredPauseDeadline() {
        String userId = "user-1";
        String sessionId = "session-1";
        setAuthenticatedUser(userId);

        CookingSession session = CookingSession.builder()
            .id(sessionId)
            .userId(userId)
            .status(SessionStatus.PAUSED)
            .pausedAt(LocalDateTime.now(ZoneOffset.UTC).minusHours(4))
            .resumeDeadline(LocalDateTime.now(ZoneOffset.UTC).minusMinutes(1))
            .build();

        when(sessionRepository.findById(sessionId)).thenReturn(Optional.of(session));

        AppException thrown = assertThrows(
            AppException.class,
            () -> cookingSessionService.resumeSession(sessionId));

        assertThat(thrown.getErrorCode()).isEqualTo(ErrorCode.SESSION_EXPIRED);
        verify(sessionRepository, never()).save(org.mockito.ArgumentMatchers.same(session));
        verify(activeCookingRepository, never()).setActive(any());
    }

    private void setAuthenticatedUser(String userId) {
        SecurityContextHolder.getContext().setAuthentication(
            new UsernamePasswordAuthenticationToken(userId, null));
    }

    private CookingSession buildActiveSession(String userId, String sessionId, String recipeId) {
        return CookingSession.builder()
            .id(sessionId)
            .userId(userId)
            .recipeId(recipeId)
            .status(SessionStatus.IN_PROGRESS)
            .startedAt(LocalDateTime.now(ZoneOffset.UTC).minusMinutes(42))
            .completedSteps(new ArrayList<>(List.of(1)))
            .build();
    }

    private Recipe buildRecipe(String recipeId, String title, int xpReward) {
        return Recipe.builder()
            .id(recipeId)
            .title(title)
            .xpReward(xpReward)
            .status(RecipeStatus.PUBLISHED)
            .recipeVisibility(RecipeVisibility.PUBLIC)
            .coverImageUrl(List.of("/cover.jpg"))
            .rewardBadges(List.of())
            .steps(List.of())
            .build();
    }

    private CompleteSessionRequest buildCompletionRequest() {
        CompleteSessionRequest request = new CompleteSessionRequest();
        request.setRating(5);
        request.setNotes("Completed cleanly");
        return request;
    }

    private Recipe buildRecipeWithSteps(String recipeId, String title, int stepCount) {
        List<Step> steps = new ArrayList<>();
        for (int i = 1; i <= stepCount; i++) {
            Step s = new Step();
            s.setStepNumber(i);
            s.setTitle("Step " + i);
            steps.add(s);
        }
        return Recipe.builder()
            .id(recipeId)
            .title(title)
            .xpReward(100)
            .coverImageUrl(List.of("/cover.jpg"))
            .rewardBadges(List.of())
            .steps(steps)
            .build();
    }
@Test
    void completeSessionRejectsWhenUserDoesNotMatchSessionOwner() {
        String ownerId = "user-1";
        String attackerId = "attacker-1";
        String sessionId = "session-1";
        CookingSession session = buildActiveSession(ownerId, sessionId, "recipe-1");

        when(sessionRepository.findById(sessionId)).thenReturn(Optional.of(session));

        AppException thrown = assertThrows(
            AppException.class,
            () -> cookingSessionService.completeSession(attackerId, sessionId, buildCompletionRequest()));

        assertThat(thrown.getErrorCode()).isEqualTo(ErrorCode.UNAUTHORIZED);
        verify(recipeRepository, never()).findById(anyString());
        verify(profileProvider, never()).updateAfterCompletion(any());
        verify(sessionRepository, never()).save(org.mockito.ArgumentMatchers.same(session));
    }

    @Test
    void completeSessionReturnsNoNewXpWhenLegacySessionAlreadyCompleted() {
        String userId = "user-1";
        String sessionId = "session-1";
        CookingSession session = CookingSession.builder()
            .id(sessionId)
            .userId(userId)
            .recipeId("recipe-1")
            .status(SessionStatus.COMPLETED)
            .build();

        when(sessionRepository.findById(sessionId)).thenReturn(Optional.of(session));

        SessionCompletionResponse response = cookingSessionService.completeSession(userId, sessionId, buildCompletionRequest());
        assertThat(response.getBaseXpAwarded()).isZero();
        verify(recipeRepository, never()).findById(anyString());
        verify(profileProvider, never()).updateAfterCompletion(any());
        verify(sessionRepository, never()).save(org.mockito.ArgumentMatchers.same(session));
    }

    @Test
    void linkSessionRejectsWhenUserDoesNotMatchSessionOwner() {
        String sessionId = "session-1";
        String attackerId = "attacker-1";
        SessionLinkingRequest request = new SessionLinkingRequest();
        request.setPostId("post-1");

        when(helper.validateSessionForLinking(sessionId, attackerId, "post-1"))
            .thenThrow(new AppException(ErrorCode.DO_NOT_HAVE_PERMISSION));

        AppException thrown = assertThrows(
            AppException.class,
            () -> cookingSessionService.linkSession(attackerId, sessionId, request));

        assertThat(thrown.getErrorCode()).isEqualTo(ErrorCode.DO_NOT_HAVE_PERMISSION);
        verify(postProvider, never()).updatePostXp(anyString(), anyDouble());
        verify(sessionRepository, never()).save(any());
    }

    @Test
    void linkSessionRejectsWhenSessionIsNotCompleted() {
        String sessionId = "session-1";
        String userId = "user-1";
        SessionLinkingRequest request = new SessionLinkingRequest();
        request.setPostId("post-1");

        when(helper.validateSessionForLinking(sessionId, userId, "post-1"))
            .thenThrow(new AppException(ErrorCode.INVALID_ACTION, "Session must be COMPLETED"));

        AppException thrown = assertThrows(
            AppException.class,
            () -> cookingSessionService.linkSession(userId, sessionId, request));

        assertThat(thrown.getErrorCode()).isEqualTo(ErrorCode.INVALID_ACTION);
        verify(postProvider, never()).updatePostXp(anyString(), anyDouble());
        verify(sessionRepository, never()).save(any());
    }

    @Test
    void completeSessionAppliesGroupMultiplierForThreeOrMoreCooks() {
        String userId = "user-1";
        String sessionId = "session-group";
        CookingSession session = buildActiveSession(userId, sessionId, "recipe-group");
        session.setRoomCode("ROOM_GROUP_3");
        Recipe recipe = buildRecipe("recipe-group", "Group Stew", 100);

        CookingRoom room = CookingRoom.builder()
            .roomCode("ROOM_GROUP_3")
            .participants(List.of(
                RoomParticipant.builder().userId(userId).role("COOK").build(),
                RoomParticipant.builder().userId("user-2").role("COOK").build(),
                RoomParticipant.builder().userId("user-3").role("COOK").build()))
            .build();

        when(sessionRepository.findById(sessionId)).thenReturn(Optional.of(session));
        when(recipeRepository.findById("recipe-group")).thenReturn(Optional.of(recipe));
        when(helper.calculateMasteryMultiplier(userId, "recipe-group")).thenReturn(1.0);
        when(challengeService.checkAndCompleteChallenge(userId, recipe)).thenReturn(Optional.empty());
        when(challengeService.checkAndCompleteWeeklyChallenge(userId, recipe)).thenReturn(Optional.empty());
        when(challengeService.checkAndAdvanceSeasonalChallenge(userId, recipe)).thenReturn(Optional.empty());
        when(roomRepository.findByRoomCode("ROOM_GROUP_3")).thenReturn(Optional.of(room));
        when(profileProvider.isShowCookingActivity(userId)).thenReturn(false);
        when(profileProvider.updateAfterCompletion(any(CompletionRequest.class))).thenReturn(CompletionResult.builder()
            .userId(userId).currentLevel(1).currentXP(33).currentXPGoal(1000)
            .completionCount(1).xpToNextLevel(967).build());
        when(achievementService.evaluateAfterCookingCompletion(userId, session, recipe)).thenReturn(List.of());

        SessionCompletionResponse response = cookingSessionService.completeSession(
            userId, sessionId, buildCompletionRequest());

        assertThat(response.getXpMultiplier()).isEqualTo(1.1);
        assertThat(response.getXpMultiplierReason()).isEqualTo("CO_OP_GROUP");
        assertThat(response.getBaseXpAwarded()).isEqualTo(33); // 30 * 1.1 = 33
        assertThat(response.getCoOpBonusXp()).isEqualTo(3);
    }

    @Test
    void completeSessionIgnoresSpectatorParticipantsForCoOpMultiplier() {
        String userId = "user-1";
        String sessionId = "session-specs";
        CookingSession session = buildActiveSession(userId, sessionId, "recipe-specs");
        session.setRoomCode("ROOM_SPECS");
        Recipe recipe = buildRecipe("recipe-specs", "Solo Cook With Fans", 100);

        CookingRoom room = CookingRoom.builder()
            .roomCode("ROOM_SPECS")
            .participants(List.of(
                RoomParticipant.builder().userId(userId).role("COOK").build(),
                RoomParticipant.builder().userId("fan-1").role("SPECTATOR").build(),
                RoomParticipant.builder().userId("fan-2").role("SPECTATOR").build()))
            .build();

        when(sessionRepository.findById(sessionId)).thenReturn(Optional.of(session));
        when(recipeRepository.findById("recipe-specs")).thenReturn(Optional.of(recipe));
        when(helper.calculateMasteryMultiplier(userId, "recipe-specs")).thenReturn(1.0);
        when(challengeService.checkAndCompleteChallenge(userId, recipe)).thenReturn(Optional.empty());
        when(challengeService.checkAndCompleteWeeklyChallenge(userId, recipe)).thenReturn(Optional.empty());
        when(challengeService.checkAndAdvanceSeasonalChallenge(userId, recipe)).thenReturn(Optional.empty());
        when(roomRepository.findByRoomCode("ROOM_SPECS")).thenReturn(Optional.of(room));
        when(profileProvider.isShowCookingActivity(userId)).thenReturn(false);
        when(profileProvider.updateAfterCompletion(any(CompletionRequest.class))).thenReturn(CompletionResult.builder()
            .userId(userId).currentLevel(1).currentXP(30).currentXPGoal(1000)
            .completionCount(1).xpToNextLevel(970).build());
        when(achievementService.evaluateAfterCookingCompletion(userId, session, recipe)).thenReturn(List.of());

        SessionCompletionResponse response = cookingSessionService.completeSession(
            userId, sessionId, buildCompletionRequest());

        assertThat(response.getXpMultiplier()).isNull();
        assertThat(response.getXpMultiplierReason()).isNull();
        assertThat(response.getBaseXpAwarded()).isEqualTo(30);
        assertThat(response.getCoOpBonusXp()).isEqualTo(0);
    }

    @Test
    void completeSessionGracefullyHandlesMissingRoom() {
        String userId = "user-1";
        String sessionId = "session-room-gone";
        CookingSession session = buildActiveSession(userId, sessionId, "recipe-vanished");
        session.setRoomCode("EXPIRED_ROOM");
        Recipe recipe = buildRecipe("recipe-vanished", "Recipe No Room", 100);

        when(sessionRepository.findById(sessionId)).thenReturn(Optional.of(session));
        when(recipeRepository.findById("recipe-vanished")).thenReturn(Optional.of(recipe));
        when(helper.calculateMasteryMultiplier(userId, "recipe-vanished")).thenReturn(1.0);
        when(challengeService.checkAndCompleteChallenge(userId, recipe)).thenReturn(Optional.empty());
        when(challengeService.checkAndCompleteWeeklyChallenge(userId, recipe)).thenReturn(Optional.empty());
        when(challengeService.checkAndAdvanceSeasonalChallenge(userId, recipe)).thenReturn(Optional.empty());
        when(roomRepository.findByRoomCode("EXPIRED_ROOM")).thenReturn(Optional.empty());
        when(profileProvider.isShowCookingActivity(userId)).thenReturn(false);
        when(profileProvider.updateAfterCompletion(any(CompletionRequest.class))).thenReturn(CompletionResult.builder()
            .userId(userId).currentLevel(1).currentXP(30).currentXPGoal(1000)
            .completionCount(1).xpToNextLevel(970).build());
        when(achievementService.evaluateAfterCookingCompletion(userId, session, recipe)).thenReturn(List.of());

        SessionCompletionResponse response = cookingSessionService.completeSession(
            userId, sessionId, buildCompletionRequest());

        assertThat(response.getXpMultiplier()).isNull();
        assertThat(response.getXpMultiplierReason()).isNull();
        assertThat(response.getBaseXpAwarded()).isEqualTo(30);
        assertThat(response.getCoOpBonusXp()).isEqualTo(0);
    }

    @Test
    void completeSessionAppliesDuoMultiplierForTwoCooks() {
        String userId = "user-1";
        String sessionId = "session-duo";
        CookingSession session = buildActiveSession(userId, sessionId, "recipe-duo");
        session.setRoomCode("DUO_ROOM");
        Recipe recipe = buildRecipe("recipe-duo", "Duo Pasta", 100);

        CookingRoom room = CookingRoom.builder()
            .roomCode("DUO_ROOM")
            .participants(List.of(
                RoomParticipant.builder().userId(userId).role("COOK").build(),
                RoomParticipant.builder().userId("user-2").role("COOK").build()))
            .build();

        when(sessionRepository.findById(sessionId)).thenReturn(Optional.of(session));
        when(recipeRepository.findById("recipe-duo")).thenReturn(Optional.of(recipe));
        when(helper.calculateMasteryMultiplier(userId, "recipe-duo")).thenReturn(1.0);
        when(challengeService.checkAndCompleteChallenge(userId, recipe)).thenReturn(Optional.empty());
        when(challengeService.checkAndCompleteWeeklyChallenge(userId, recipe)).thenReturn(Optional.empty());
        when(challengeService.checkAndAdvanceSeasonalChallenge(userId, recipe)).thenReturn(Optional.empty());
        when(roomRepository.findByRoomCode("DUO_ROOM")).thenReturn(Optional.of(room));
        when(profileProvider.isShowCookingActivity(userId)).thenReturn(false);
        when(profileProvider.updateAfterCompletion(any(CompletionRequest.class))).thenReturn(CompletionResult.builder()
            .userId(userId).currentLevel(1).currentXP(36).currentXPGoal(1000)
            .completionCount(1).xpToNextLevel(964).build());
        when(achievementService.evaluateAfterCookingCompletion(userId, session, recipe)).thenReturn(List.of());

        SessionCompletionResponse response = cookingSessionService.completeSession(
            userId, sessionId, buildCompletionRequest());

        assertThat(response.getXpMultiplier()).isEqualTo(1.2);
        assertThat(response.getXpMultiplierReason()).isEqualTo("CO_OP_DUO");
        assertThat(response.getBaseXpAwarded()).isEqualTo(36);
        assertThat(response.getPendingXp()).isEqualTo(84);
        assertThat(response.getCoOpBonusXp()).isEqualTo(6);

        ArgumentCaptor<CompletionRequest> captor = ArgumentCaptor.forClass(CompletionRequest.class);
        verify(profileProvider).updateAfterCompletion(captor.capture());
        CompletionRequest completionReq = captor.getValue();
        assertThat(completionReq.getXpAmount()).isEqualTo(36);
        assertThat(completionReq.getSessionId()).isEqualTo(sessionId);
        assertThat(completionReq.isChallengeCompleted()).isFalse();
        assertThat(completionReq.getRecipeId()).isEqualTo("recipe-duo");
    }

    @Test
    void completeStepHappyPathAddsStepAndDetectsAllStepsComplete() {
        String userId = "user-1";
        setAuthenticatedUser(userId);
        String sessionId = "session-step-1";
        CookingSession session = buildActiveSession(userId, sessionId, "recipe-multi-step");
        session.setCompletedSteps(new ArrayList<>());
        session.setActiveTimers(new ArrayList<>(List.of(
            CookingSession.ActiveTimer.builder().stepNumber(1).remainingSeconds(10).build())));
        Recipe recipe = buildRecipeWithSteps("recipe-multi-step", "Two Step Stew", 2);

        when(sessionRepository.findById(sessionId)).thenReturn(Optional.of(session));
        when(recipeRepository.findById("recipe-multi-step")).thenReturn(Optional.of(recipe));

        // Step 1
        CompleteStepRequest step1Req = CompleteStepRequest.builder().stepNumber(1).build();
        CompleteStepResponse resp1 = cookingSessionService.completeStep(sessionId, step1Req);

        assertThat(resp1.getSessionId()).isEqualTo(sessionId);
        assertThat(resp1.getCompletedStep()).isEqualTo(1);
        assertThat(resp1.getCompletedSteps()).containsExactly(1);
        assertThat(resp1.getTotalSteps()).isEqualTo(2);
        assertThat(resp1.isAllStepsComplete()).isFalse();
        assertThat(session.getActiveTimers()).isEmpty();
        assertThat(resp1.isAlreadyCompleted()).isFalse();
        verify(sessionRepository, times(1)).save(session);

        // Step 2
        CompleteStepRequest step2Req = CompleteStepRequest.builder().stepNumber(2).build();
        CompleteStepResponse resp2 = cookingSessionService.completeStep(sessionId, step2Req);

        assertThat(resp2.getCompletedStep()).isEqualTo(2);
        assertThat(resp2.getCompletedSteps()).containsExactly(1, 2);
        assertThat(resp2.getTotalSteps()).isEqualTo(2);
        assertThat(resp2.isAllStepsComplete()).isTrue();
        assertThat(resp2.isAlreadyCompleted()).isFalse();
        verify(sessionRepository, times(2)).save(session);

        // Idempotent re-completion of Step 1
        CompleteStepResponse resp1Again = cookingSessionService.completeStep(sessionId, step1Req);
        assertThat(resp1Again.getCompletedStep()).isEqualTo(1);
        assertThat(resp1Again.getCompletedSteps()).containsExactly(1, 2);
        assertThat(resp1Again.getTotalSteps()).isEqualTo(2);
        assertThat(resp1Again.isAllStepsComplete()).isTrue();
        assertThat(resp1Again.isAlreadyCompleted()).isTrue();
        // save count should NOT increase
        verify(sessionRepository, times(2)).save(session);
    }

    @Test
    void completeStepRejectsOutOfBoundsStepNumber() {
        String userId = "user-1";
        setAuthenticatedUser(userId);
        String sessionId = "session-bounds";
        CookingSession session = buildActiveSession(userId, sessionId, "recipe-bounds");
        Recipe recipe = buildRecipeWithSteps("recipe-bounds", "Two Step Dish", 2);

        when(sessionRepository.findById(sessionId)).thenReturn(Optional.of(session));
        when(recipeRepository.findById("recipe-bounds")).thenReturn(Optional.of(recipe));

        // Step number 0
        CompleteStepRequest zeroStep = CompleteStepRequest.builder().stepNumber(0).build();
        AppException thrownZero = assertThrows(
            AppException.class,
            () -> cookingSessionService.completeStep(sessionId, zeroStep));
        assertThat(thrownZero.getErrorCode()).isEqualTo(ErrorCode.INVALID_TARGET_STEP);

        // Step number 3 (exceeds total steps 2)
        CompleteStepRequest exceedStep = CompleteStepRequest.builder().stepNumber(3).build();
        AppException thrownExceed = assertThrows(
            AppException.class,
            () -> cookingSessionService.completeStep(sessionId, exceedStep));
        assertThat(thrownExceed.getErrorCode()).isEqualTo(ErrorCode.INVALID_TARGET_STEP);

        verify(sessionRepository, never()).save(any());
    }

    @Test
    void completeStepRejectsWhenSessionNotActive() {
        String userId = "user-1";
        setAuthenticatedUser(userId);
        String sessionId = "session-inactive";
        CookingSession pausedSession = buildActiveSession(userId, sessionId, "recipe-inactive");
        pausedSession.setStatus(SessionStatus.PAUSED);

        when(sessionRepository.findById(sessionId)).thenReturn(Optional.of(pausedSession));

        CompleteStepRequest request = CompleteStepRequest.builder().stepNumber(1).build();
        AppException thrown = assertThrows(
            AppException.class,
            () -> cookingSessionService.completeStep(sessionId, request));
        assertThat(thrown.getErrorCode()).isEqualTo(ErrorCode.INVALID_ACTION);

        verify(recipeRepository, never()).findById(anyString());
        verify(sessionRepository, never()).save(any());
    }

    @Test
    void completeStepRejectsUnauthorizedCaller() {
        String ownerId = "user-owner";
        String intruderId = "user-intruder";
        setAuthenticatedUser(intruderId);
        String sessionId = "session-intruder";
        CookingSession session = buildActiveSession(ownerId, sessionId, "recipe-intruder");

        when(sessionRepository.findById(sessionId)).thenReturn(Optional.of(session));

        CompleteStepRequest request = CompleteStepRequest.builder().stepNumber(1).build();
        AppException thrown = assertThrows(
            AppException.class,
            () -> cookingSessionService.completeStep(sessionId, request));
        assertThat(thrown.getErrorCode()).isEqualTo(ErrorCode.DO_NOT_HAVE_PERMISSION);

        verify(recipeRepository, never()).findById(anyString());
        verify(sessionRepository, never()).save(any());
    }

    @Test
    void completeStepRejectsWhenSessionOrRecipeNotFound() {
        String userId = "user-1";
        setAuthenticatedUser(userId);
        String sessionId = "session-missing";

        when(sessionRepository.findById(sessionId)).thenReturn(Optional.empty());

        CompleteStepRequest request = CompleteStepRequest.builder().stepNumber(1).build();
        AppException thrown = assertThrows(
            AppException.class,
            () -> cookingSessionService.completeStep(sessionId, request));
        assertThat(thrown.getErrorCode()).isEqualTo(ErrorCode.SESSION_NOT_FOUND);

        CookingSession session = buildActiveSession(userId, sessionId, "recipe-missing");
        when(sessionRepository.findById(sessionId)).thenReturn(Optional.of(session));
        when(recipeRepository.findById("recipe-missing")).thenReturn(Optional.empty());

        AppException thrownRecipe = assertThrows(
            AppException.class,
            () -> cookingSessionService.completeStep(sessionId, request));
        assertThat(thrownRecipe.getErrorCode()).isEqualTo(ErrorCode.RECIPE_NOT_FOUND);
    }

    @Test
    void abandonSessionTransitionsActiveSessionToAbandonedAndCleansUpPresence() {
        String userId = "user-1";
        setAuthenticatedUser(userId);
        String sessionId = "session-abandon";
        CookingSession session = buildActiveSession(userId, sessionId, "recipe-abandon");
        session.setStatus(SessionStatus.IN_PROGRESS);

        when(sessionRepository.findById(sessionId)).thenReturn(Optional.of(session));

        SessionAbandonResponse response = cookingSessionService.abandonSession(sessionId);

        assertThat(response.getSessionId()).isEqualTo(sessionId);
        assertThat(response.getStatus()).isEqualTo("abandoned");
        assertThat(response.isAbandoned()).isTrue();
        assertThat(response.getAbandonedAt()).isNotNull();

        assertThat(session.getStatus()).isEqualTo(SessionStatus.ABANDONED);
        assertThat(session.getAbandonedAt()).isNotNull();

        verify(sessionRepository).save(session);
        verify(activeCookingRepository).removeActive(userId);
    }

    @Test
    void abandonSessionIsIdempotentWhenAlreadyAbandoned() {
        String userId = "user-1";
        setAuthenticatedUser(userId);
        String sessionId = "session-already-abandoned";
        CookingSession session = buildActiveSession(userId, sessionId, "recipe-abandon");
        session.setStatus(SessionStatus.ABANDONED);

        when(sessionRepository.findById(sessionId)).thenReturn(Optional.of(session));

        SessionAbandonResponse response = cookingSessionService.abandonSession(sessionId);

        assertThat(response.getSessionId()).isEqualTo(sessionId);
        assertThat(response.getStatus()).isEqualTo("abandoned");
        assertThat(response.isAbandoned()).isTrue();

        verify(sessionRepository, never()).save(any());
        verify(activeCookingRepository, never()).removeActive(anyString());
    }

    @Test
    void abandonSessionRejectsCompletedSession() {
        String userId = "user-1";
        setAuthenticatedUser(userId);
        String sessionId = "session-completed";
        CookingSession session = buildActiveSession(userId, sessionId, "recipe-completed");
        session.setStatus(SessionStatus.COMPLETED);

        when(sessionRepository.findById(sessionId)).thenReturn(Optional.of(session));

        AppException thrown = assertThrows(
            AppException.class,
            () -> cookingSessionService.abandonSession(sessionId));
        assertThat(thrown.getErrorCode()).isEqualTo(ErrorCode.SESSION_COMPLETED);

        // Also verify for POSTED session
        session.setStatus(SessionStatus.POSTED);
        AppException thrownPosted = assertThrows(
            AppException.class,
            () -> cookingSessionService.abandonSession(sessionId));
        assertThat(thrownPosted.getErrorCode()).isEqualTo(ErrorCode.SESSION_COMPLETED);

        // Also verify for POST_DELETED session
        session.setStatus(SessionStatus.POST_DELETED);
        AppException thrownPostDeleted = assertThrows(
            AppException.class,
            () -> cookingSessionService.abandonSession(sessionId));
        assertThat(thrownPostDeleted.getErrorCode()).isEqualTo(ErrorCode.SESSION_COMPLETED);

        verify(sessionRepository, never()).save(any());
        verify(activeCookingRepository, never()).removeActive(anyString());
    }

    @Test
    void abandonSessionRejectsUnauthorizedCaller() {
        String ownerId = "user-owner";
        String intruderId = "user-intruder";
        setAuthenticatedUser(intruderId);
        String sessionId = "session-owner";
        CookingSession session = buildActiveSession(ownerId, sessionId, "recipe-1");

        when(sessionRepository.findById(sessionId)).thenReturn(Optional.of(session));

        AppException thrown = assertThrows(
            AppException.class,
            () -> cookingSessionService.abandonSession(sessionId));
        assertThat(thrown.getErrorCode()).isEqualTo(ErrorCode.DO_NOT_HAVE_PERMISSION);

        verify(sessionRepository, never()).save(any());
        verify(activeCookingRepository, never()).removeActive(anyString());
    }

    @Test
    void abandonActiveSessionFindsActiveSessionAndAbandonsIt() {
        String userId = "user-1";
        setAuthenticatedUser(userId);
        String sessionId = "session-active-abandon";
        CookingSession session = buildActiveSession(userId, sessionId, "recipe-1");
        session.setStatus(SessionStatus.IN_PROGRESS);

        when(sessionRepository.findFirstByUserIdAndStatusIn(
            eq(userId),
            eq(List.of(SessionStatus.IN_PROGRESS, SessionStatus.PAUSED))))
            .thenReturn(Optional.of(session));
        when(sessionRepository.findById(sessionId)).thenReturn(Optional.of(session));

        SessionAbandonResponse response = cookingSessionService.abandonActiveSession();

        assertThat(response.getSessionId()).isEqualTo(sessionId);
        assertThat(response.getStatus()).isEqualTo("abandoned");
        assertThat(response.isAbandoned()).isTrue();
        assertThat(session.getStatus()).isEqualTo(SessionStatus.ABANDONED);

        verify(sessionRepository).save(session);
        verify(activeCookingRepository).removeActive(userId);
    }

    @Test
    void abandonActiveSessionReturnsNoneWhenNoActiveSession() {
        String userId = "user-1";
        setAuthenticatedUser(userId);

        when(sessionRepository.findFirstByUserIdAndStatusIn(
            eq(userId),
            eq(List.of(SessionStatus.IN_PROGRESS, SessionStatus.PAUSED))))
            .thenReturn(Optional.empty());

        SessionAbandonResponse response = cookingSessionService.abandonActiveSession();

        assertThat(response.getSessionId()).isNull();
        assertThat(response.getStatus()).isEqualTo("none");
        assertThat(response.getAbandonedAt()).isNull();
        assertThat(response.isAbandoned()).isFalse();

        verify(sessionRepository, never()).save(any());
        verify(activeCookingRepository, never()).removeActive(anyString());
    }

    // =========================================================================
    // START SESSION TESTS
    // =========================================================================

    @Test
    void startSessionRejectsWhenActiveSessionAlreadyExists() {
        String userId = "user-1";
        StartSessionRequest request = StartSessionRequest.builder().recipeId("recipe-1").build();

        when(sessionRepository.findFirstByUserIdAndStatusIn(
            eq(userId),
            eq(List.of(SessionStatus.IN_PROGRESS, SessionStatus.PAUSED, SessionStatus.COMPLETING))))
            .thenReturn(Optional.of(CookingSession.builder().id("session-existing").build()));

        AppException ex = assertThrows(AppException.class,
            () -> cookingSessionService.startSession(userId, request));

        assertThat(ex.getErrorCode()).isEqualTo(ErrorCode.SESSION_ALREADY_ACTIVE);
        verify(recipeRepository, never()).findById(anyString());
        verify(sessionRepository, never()).save(any());
    }

    @Test
    void startSessionRejectsWhenRecipeNotFound() {
        String userId = "user-1";
        StartSessionRequest request = StartSessionRequest.builder().recipeId("recipe-missing").build();

        when(sessionRepository.findFirstByUserIdAndStatusIn(
            eq(userId),
            eq(List.of(SessionStatus.IN_PROGRESS, SessionStatus.PAUSED, SessionStatus.COMPLETING))))
            .thenReturn(Optional.empty());
        when(recipeRepository.findById("recipe-missing")).thenReturn(Optional.empty());

        AppException ex = assertThrows(AppException.class,
            () -> cookingSessionService.startSession(userId, request));

        assertThat(ex.getErrorCode()).isEqualTo(ErrorCode.RECIPE_NOT_FOUND);
        verify(sessionRepository, never()).save(any());
    }

    @Test
    void startSessionRejectsWhenRecipeNotPublishedAndUserNotOwner() {
        String userId = "user-1";
        StartSessionRequest request = StartSessionRequest.builder().recipeId("recipe-draft").build();

        Recipe draftRecipe = Recipe.builder()
            .id("recipe-draft")
            .userId("other-user")
            .status(RecipeStatus.DRAFT)
            .title("Draft Recipe")
            .build();

        when(sessionRepository.findFirstByUserIdAndStatusIn(
            eq(userId),
            eq(List.of(SessionStatus.IN_PROGRESS, SessionStatus.PAUSED, SessionStatus.COMPLETING))))
            .thenReturn(Optional.empty());
        when(recipeRepository.findById("recipe-draft")).thenReturn(Optional.of(draftRecipe));

        AppException ex = assertThrows(AppException.class,
            () -> cookingSessionService.startSession(userId, request));

        assertThat(ex.getErrorCode()).isEqualTo(ErrorCode.RECIPE_NOT_FOUND);
        verify(sessionRepository, never()).save(any());
    }

    @Test
    void startSessionHappyPathBuildsSessionSavesAndSetsPresence() {
        String userId = "user-1";
        String recipeId = "recipe-published";
        StartSessionRequest request = StartSessionRequest.builder().recipeId(recipeId).build();

        Recipe recipe = Recipe.builder()
            .id(recipeId)
            .userId("creator-1")
            .status(RecipeStatus.PUBLISHED)
            .recipeVisibility(RecipeVisibility.PUBLIC)
            .title("Pho Bo")
            .coverImageUrl(List.of("https://example.com/pho.jpg"))
            .build();

        when(sessionRepository.findFirstByUserIdAndStatusIn(
            eq(userId),
            eq(List.of(SessionStatus.IN_PROGRESS, SessionStatus.PAUSED, SessionStatus.COMPLETING))))
            .thenReturn(Optional.empty());
        when(recipeRepository.findById(recipeId)).thenReturn(Optional.of(recipe));
        when(profileProvider.isShowCookingActivity(userId)).thenReturn(true);
        when(profileProvider.getBasicProfile(userId)).thenReturn(
            BasicProfileInfo.builder()
                .username("cook1")
                .displayName("Cook One")
                .avatarUrl("avatar.jpg")
                .build()
        );

        StartSessionResponse expectedResponse = StartSessionResponse.builder()
            .sessionId("session-pho")
            .recipeId(recipeId)
            .status("IN_PROGRESS")
            .currentStep(1)
            .build();

        when(sessionMapper.toStartSessionResponse(any(CookingSession.class), eq(recipe)))
            .thenReturn(expectedResponse);

        StartSessionResponse response = cookingSessionService.startSession(userId, request);

        assertThat(response).isNotNull();
        assertThat(response.getSessionId()).isEqualTo("session-pho");
        assertThat(response.getStatus()).isEqualTo("IN_PROGRESS");

        ArgumentCaptor<CookingSession> sessionCaptor = ArgumentCaptor.forClass(CookingSession.class);
        verify(sessionRepository).save(sessionCaptor.capture());
        CookingSession savedSession = sessionCaptor.getValue();
        assertThat(savedSession.getUserId()).isEqualTo(userId);
        assertThat(savedSession.getRecipeId()).isEqualTo(recipeId);
        assertThat(savedSession.getRecipeTitle()).isEqualTo("Pho Bo");
        assertThat(savedSession.getStatus()).isEqualTo(SessionStatus.IN_PROGRESS);
        assertThat(savedSession.getCurrentStep()).isEqualTo(1);

        verify(activeCookingRepository).setActive(any(ActiveCookingPresence.class));
    }

    // =========================================================================
    // LOG TIMER EVENT TESTS
    // =========================================================================

    @Test
    void logTimerEventRejectsWhenSessionNotFound() {
        String userId = "user-1";
        String sessionId = "session-missing";
        TimerEventRequest request = new TimerEventRequest();
        request.setStepNumber(1);
        request.setEvent(TimerEventType.START);
        request.setClientTimestamp(LocalDateTime.now(ZoneOffset.UTC));

        when(sessionRepository.findById(sessionId)).thenReturn(Optional.empty());

        AppException ex = assertThrows(AppException.class,
            () -> cookingSessionService.logTimerEvent(userId, sessionId, request));

        assertThat(ex.getErrorCode()).isEqualTo(ErrorCode.SESSION_NOT_FOUND);
        verify(sessionRepository, never()).save(any());
    }

    @Test
    void logTimerEventRejectsWhenSessionNotInProgress() {
        String userId = "user-1";
        String sessionId = "session-paused";
        TimerEventRequest request = new TimerEventRequest();
        request.setStepNumber(1);
        request.setEvent(TimerEventType.START);
        request.setClientTimestamp(LocalDateTime.now(ZoneOffset.UTC));

        CookingSession pausedSession = CookingSession.builder()
            .id(sessionId)
            .userId(userId)
            .status(SessionStatus.PAUSED)
            .build();

        when(sessionRepository.findById(sessionId)).thenReturn(Optional.of(pausedSession));

        AppException ex = assertThrows(AppException.class,
            () -> cookingSessionService.logTimerEvent(userId, sessionId, request));

        assertThat(ex.getErrorCode()).isEqualTo(ErrorCode.INVALID_ACTION);
        verify(sessionRepository, never()).save(any());
    }

    @Test
    void logTimerEventHappyPathAppendsEventAndHandlesTimerStart() {
        String userId = "user-1";
        String sessionId = "session-timer-1";
        String recipeId = "recipe-timer";
        LocalDateTime clientTime = LocalDateTime.now(ZoneOffset.UTC).minusSeconds(5);

        TimerEventRequest request = new TimerEventRequest();
        request.setStepNumber(2);
        request.setEvent(TimerEventType.START);
        request.setClientTimestamp(clientTime);

        CookingSession session = CookingSession.builder()
            .id(sessionId)
            .userId(userId)
            .recipeId(recipeId)
            .status(SessionStatus.IN_PROGRESS)
            .timerEvents(new ArrayList<>())
            .build();

        Recipe recipe = Recipe.builder().id(recipeId).build();

        when(sessionRepository.findById(sessionId)).thenReturn(Optional.of(session));
        when(helper.validateAndParseTimerEvent(userId, session, request)).thenReturn(TimerEventType.START);
        when(recipeRepository.findById(recipeId)).thenReturn(Optional.of(recipe));

        cookingSessionService.logTimerEvent(userId, sessionId, request);

        assertThat(session.getTimerEvents()).hasSize(1);
        CookingSession.TimerEvent logged = session.getTimerEvents().get(0);
        assertThat(logged.getStepNumber()).isEqualTo(2);
        assertThat(logged.getEvent()).isEqualTo(TimerEventType.START);
        assertThat(logged.getClientTimestamp()).isEqualTo(clientTime);
        assertThat(logged.getServerTimestamp()).isNotNull();

        verify(helper).handleTimerStart(eq(session), eq(recipe), eq(2), any(LocalDateTime.class));
        verify(sessionRepository).save(session);
    }

    // =========================================================================
    // GET FRIENDS ACTIVE COOKING TESTS
    // =========================================================================

    @Test
    void getFriendsActiveCookingReturnsEmptyWhenNoFollowing() {
        String userId = "user-1";
        setAuthenticatedUser(userId);

        when(profileProvider.getFollowingIds(userId)).thenReturn(List.of());

        FriendCookingActivityResponse response = cookingSessionService.getFriendsActiveCooking();

        assertThat(response).isNotNull();
        assertThat(response.getFriends()).isEmpty();
        assertThat(response.getTotalActive()).isEqualTo(0);
        verify(activeCookingRepository, never()).getActiveForUsers(any());
    }

    @Test
    void getFriendsActiveCookingReturnsMappedPresences() {
        String userId = "user-1";
        setAuthenticatedUser(userId);

        List<String> following = List.of("friend-a", "friend-b");
        when(profileProvider.getFollowingIds(userId)).thenReturn(following);

        ActiveCookingPresence presence = ActiveCookingPresence.builder()
            .userId("friend-a")
            .username("chefa")
            .displayName("Chef A")
            .avatarUrl("avatar-a.jpg")
            .recipeId("recipe-a")
            .recipeTitle("Ramen")
            .currentStep(3)
            .totalSteps(5)
            .startedAt(LocalDateTime.now(ZoneOffset.UTC).minusMinutes(10))
            .build();

        ActiveCookingPresence stalePrivate = ActiveCookingPresence.builder()
            .userId("friend-b").recipeId("private-recipe").recipeTitle("Private fixture").build();
        when(activeCookingRepository.getActiveForUsers(following)).thenReturn(List.of(presence, stalePrivate));
        Recipe privateRecipe = buildRecipe("private-recipe", "Private fixture", 100);
        privateRecipe.setRecipeVisibility(RecipeVisibility.PRIVATE);
        when(recipeRepository.findAllById(any()))
            .thenReturn(List.of(buildRecipe("recipe-a", "Ramen", 100), privateRecipe));

        FriendCookingActivityResponse response = cookingSessionService.getFriendsActiveCooking();

        assertThat(response).isNotNull();
        assertThat(response.getTotalActive()).isEqualTo(1);
        assertThat(response.getFriends()).hasSize(1);
        FriendCookingActivityResponse.ActiveFriend friend = response.getFriends().get(0);
        assertThat(friend.getUserId()).isEqualTo("friend-a");
        assertThat(friend.getUsername()).isEqualTo("chefa");
        assertThat(friend.getDisplayName()).isEqualTo("Chef A");
        assertThat(friend.getRecipeTitle()).isEqualTo("Ramen");
        assertThat(friend.getCurrentStep()).isEqualTo(3);
        assertThat(friend.getTotalSteps()).isEqualTo(5);
    }

    // =========================================================================
    // GET COOK CARD DATA TESTS
    // =========================================================================

    @Test
    void getCookCardDataRejectsWhenSessionNotFound() {
        String userId = "user-1";
        setAuthenticatedUser(userId);
        String sessionId = "session-missing";

        when(sessionRepository.findById(sessionId)).thenReturn(Optional.empty());

        AppException ex = assertThrows(AppException.class,
            () -> cookingSessionService.getCookCardData(sessionId));

        assertThat(ex.getErrorCode()).isEqualTo(ErrorCode.SESSION_NOT_FOUND);
    }

    @Test
    void getCookCardDataRejectsWhenCallerNotOwner() {
        String userId = "user-1";
        setAuthenticatedUser(userId);
        String sessionId = "session-other";

        CookingSession session = CookingSession.builder()
            .id(sessionId)
            .userId("other-user")
            .status(SessionStatus.COMPLETED)
            .build();

        when(sessionRepository.findById(sessionId)).thenReturn(Optional.of(session));

        AppException ex = assertThrows(AppException.class,
            () -> cookingSessionService.getCookCardData(sessionId));

        assertThat(ex.getErrorCode()).isEqualTo(ErrorCode.DO_NOT_HAVE_PERMISSION);
    }

    @Test
    void getCookCardDataRejectsWhenSessionNotCompletedCook() {
        String userId = "user-1";
        setAuthenticatedUser(userId);
        String sessionId = "session-in-progress";

        CookingSession session = CookingSession.builder()
            .id(sessionId)
            .userId(userId)
            .status(SessionStatus.IN_PROGRESS)
            .build();

        when(sessionRepository.findById(sessionId)).thenReturn(Optional.of(session));

        AppException ex = assertThrows(AppException.class,
            () -> cookingSessionService.getCookCardData(sessionId));

        assertThat(ex.getErrorCode()).isEqualTo(ErrorCode.INVALID_ACTION);
    }

    @ParameterizedTest
    @ValueSource(strings = {"owner", "session", "post", "missing-session", "automatic", "ambiguous"})
    void linkRejectsMismatchedPostIdentityBeforeAnyWrite(String mismatch) {
        CookingSession session = CookingSession.builder().id("s").userId("u").recipeId("r")
                .status(SessionStatus.COMPLETED).build();
        SessionLinkingRequest request = new SessionLinkingRequest();
        request.setPostId("p");
        when(helper.validateSessionForLinking("s", "u", "p")).thenReturn(session);
        when(helper.validateAndGetPost("p", "u")).thenReturn(PostLinkInfo.builder()
                .userId(mismatch.equals("owner") ? "other" : "u")
                .postId(mismatch.equals("post") ? "other" : "p")
                .sessionId(mismatch.equals("missing-session") ? null : mismatch.equals("session") ? "other" : "s")
                .postType("RECENT_COOK").manualCookingPost(mismatch.equals("ambiguous") ? null : !mismatch.equals("automatic"))
                .build());
        assertThrows(AppException.class, () -> cookingSessionService.linkSession("u", "s", request));
        verify(sessionRepository, never()).save(any());
        verify(postProvider, never()).updatePostXp(anyString(), anyDouble());
        verify(helper, never()).processCreatorBonus(any(), any(), any());
    }

    @Test
    void interruptedLinkRecoversButCompletedSamePostReplayDoesNotRepeatEffects() {
        CookingSession session = CookingSession.builder().id("s").userId("u").recipeId("r")
                .status(SessionStatus.COMPLETED).baseXpAwarded(30.0).pendingXp(70.0).build();
        Recipe recipe = Recipe.builder().id("r").userId("creator").build();
        PostLinkInfo post = PostLinkInfo.builder().postId("p").userId("u").sessionId("s")
                .postType("RECENT_COOK").manualCookingPost(true).build();
        SessionLinkingRequest request = new SessionLinkingRequest();
        request.setPostId("p");
        when(helper.validateSessionForLinking("s", "u", "p")).thenReturn(session);
        when(helper.validateAndGetPost("p", "u")).thenReturn(post);
        when(recipeRepository.findById("r")).thenReturn(Optional.of(recipe));
        when(helper.calculateFinalXpForLinking(session, post)).thenReturn(70);
        doThrow(new RuntimeException("unavailable")).doNothing().when(postProvider).updatePostXp("p", 70);
        assertThrows(AppException.class, () -> cookingSessionService.linkSession("u", "s", request));
        assertThat(session.isLinkDeliveryPending()).isTrue();
        SessionLinkingResponse recovered = cookingSessionService.linkSession("u", "s", request);
        assertThat(recovered.getXpAwarded()).isZero();
        assertThat(session.isLinkDeliveryPending()).isFalse();
        cookingSessionService.linkSession("u", "s", request);
        verify(helper, times(1)).updateSessionRecipeStatsOnce("r", "s", true, 70);
        verify(helper, times(1)).sendXpEventWithBadges(eq("u"), eq(70.0), eq("LINKING_POST"),
                eq("s"), anyString(), any(), eq("r"));
        verify(helper, times(1)).processCreatorBonus(recipe, "u", "s");
    }

    @Test
    void concurrentDifferentPostCannotWinOrDispatchRewards() {
        CookingSession stale = CookingSession.builder().id("s").userId("u").recipeId("r")
                .status(SessionStatus.COMPLETED).pendingXp(70.0).build();
        CookingSession winner = CookingSession.builder().id("s").userId("u").recipeId("r")
                .status(SessionStatus.POSTED).postId("other").build();
        Recipe recipe = Recipe.builder().id("r").build();
        PostLinkInfo post = PostLinkInfo.builder().postId("p").userId("u").sessionId("s")
                .postType("RECENT_COOK").manualCookingPost(true).build();
        SessionLinkingRequest request = new SessionLinkingRequest();
        request.setPostId("p");
        when(helper.validateSessionForLinking("s", "u", "p")).thenReturn(stale);
        when(helper.validateAndGetPost("p", "u")).thenReturn(post);
        when(recipeRepository.findById("r")).thenReturn(Optional.of(recipe));
        when(helper.calculateFinalXpForLinking(stale, post)).thenReturn(70);
        doThrow(new org.springframework.dao.OptimisticLockingFailureException("race"))
                .when(sessionRepository).save(stale);
        when(sessionRepository.findById("s")).thenReturn(Optional.of(winner));
        AppException ex = assertThrows(AppException.class, () -> cookingSessionService.linkSession("u", "s", request));
        assertThat(ex.getErrorCode()).isEqualTo(ErrorCode.SESSION_ALREADY_LINKED);
        verify(postProvider, never()).updatePostXp(anyString(), anyDouble());
        verify(helper, never()).processCreatorBonus(any(), any(), any());
    }

    @Test
    void concurrentCompletionClaimFailureDoesNotRunChallengesOrRewards() {
        CookingSession session = buildActiveSession("u", "s", "r");
        session.setCompletedSteps(List.of(1));
        when(sessionRepository.findById("s")).thenReturn(Optional.of(session));
        when(recipeRepository.findById("r")).thenReturn(Optional.of(buildRecipe("r", "Recipe", 100)));
        doThrow(new org.springframework.dao.OptimisticLockingFailureException("race"))
                .when(sessionRepository).save(session);
        assertThrows(AppException.class, () -> cookingSessionService.completeSession("u", "s", buildCompletionRequest()));
        verify(challengeService, never()).checkAndCompleteChallenge(anyString(), any());
        verify(profileProvider, never()).updateAfterCompletion(any());
    }

    @Test
    void getCookCardDataHappyPathReturnsEnrichedCookCard() {
        String userId = "user-1";
        setAuthenticatedUser(userId);
        String sessionId = "session-completed-card";
        String recipeId = "recipe-pho";

        LocalDateTime started = LocalDateTime.now(ZoneOffset.UTC).minusMinutes(45);
        LocalDateTime completed = LocalDateTime.now(ZoneOffset.UTC);

        CookingSession session = CookingSession.builder()
            .id(sessionId)
            .userId(userId)
            .recipeId(recipeId)
            .recipeTitle("Traditional Beef Pho")
            .coverImageUrl(List.of("https://example.com/pho.jpg"))
            .status(SessionStatus.COMPLETED)
            .startedAt(started)
            .completedAt(completed)
            .baseXpAwarded(30.0)
            .remainingXpAwarded(20.0)
            .rating(5)
            .completedSteps(List.of(1, 2, 3, 4))
            .build();

        Recipe recipe = Recipe.builder()
            .id(recipeId)
            .difficulty(Difficulty.ADVANCED)
            .steps(List.of(new Step(), new Step(), new Step(), new Step()))
            .build();

        BasicProfileInfo profile = BasicProfileInfo.builder()
            .displayName("Master Chef")
            .avatarUrl("avatar.png")
            .build();

        when(sessionRepository.findById(sessionId)).thenReturn(Optional.of(session));
        when(recipeRepository.findById(recipeId)).thenReturn(Optional.of(recipe));
        when(profileProvider.getBasicProfile(userId)).thenReturn(profile);

        CookCardDataResponse card = cookingSessionService.getCookCardData(sessionId);

        assertThat(card).isNotNull();
        assertThat(card.getSessionId()).isEqualTo(sessionId);
        assertThat(card.getRecipeId()).isEqualTo(recipeId);
        assertThat(card.getRecipeTitle()).isEqualTo("Traditional Beef Pho");
        assertThat(card.getXpEarned()).isEqualTo(50);
        assertThat(card.getStepsCompleted()).isEqualTo(4);
        assertThat(card.getTotalSteps()).isEqualTo(4);
        assertThat(card.getDifficulty()).isEqualTo("Advanced");
        assertThat(card.getDisplayName()).isEqualTo("Master Chef");
        assertThat(card.getAvatarUrl()).isEqualTo("avatar.png");
        assertThat(card.getCookingTimeMinutes()).isEqualTo(45L);
        assertThat(card.getShareUrl()).isEqualTo("https://chefkix.app/recipes/" + recipeId);
    }

    @Test
    void reviewedSupplyFreeRecoveryVerifiesSourceProfileRoomAndPersistedReplay() {
        var steps = List.of(
                "Wash the cucumber, trim the ends and peel it lengthwise into thin ribbons. Place the ribbons in a bowl.",
                "Whisk the lime juice, sesame oil, honey and salt in a small cup until blended.",
                "Pour the dressing over the cucumber ribbons, toss gently and divide between two plates. Serve immediately.");
        var recipe = Recipe.builder().id("6b22661193280c328018af8d").fullIngredientList(List.of(
                new com.chefkix.culinary.features.recipe.entity.Ingredient("cucumber", "1", "large"),
                new com.chefkix.culinary.features.recipe.entity.Ingredient("fresh lime juice", "1", "tablespoon"),
                new com.chefkix.culinary.features.recipe.entity.Ingredient("toasted sesame oil", "1", "teaspoon"),
                new com.chefkix.culinary.features.recipe.entity.Ingredient("honey", "1", "teaspoon"),
                new com.chefkix.culinary.features.recipe.entity.Ingredient("salt", "1", "pinch")))
                .steps(java.util.stream.IntStream.range(0, steps.size()).mapToObj(i -> {
                    var step = new com.chefkix.culinary.features.recipe.entity.Step();
                    step.setStepNumber(i + 1);
                    step.setDescription(steps.get(i));
                    return step;
                }).toList()).build();
        var session = CookingSession.builder().id("s").recipeId(recipe.getId()).userId("owner")
                .status(SessionStatus.IN_PROGRESS).currentStep(2).completedSteps(List.of(1)).build();
        var allowed = new ProfileProvider.PantryRestrictions(List.of(), List.of(), List.of("eggs", "cereals_gluten"));
        when(sessionRepository.findById("s")).thenReturn(Optional.of(session));
        when(recipeRepository.findById(recipe.getId())).thenReturn(Optional.of(recipe));
        when(profileProvider.findPantryRestrictions("owner")).thenReturn(Optional.of(allowed));
        var request = recoveryRequest(recipe);
        request.setIntent(ReviewedRecoveryTechnique.RE_EMULSIFY);
        request.setSupplyIndexes(List.of());
        request.setSupplyQualifiers(List.of());
        request.setProfileRevision(cookingSessionService.getReviewedRecoveryTechnique("owner", "s").profileRevision());
        when(profileProvider.findPantryRestrictions("owner")).thenReturn(Optional.empty());
        assertThrows(AppException.class, () -> cookingSessionService.saveRecoveryDecision("other", "s", request));
        assertThat(cookingSessionService.getReviewedRecoveryTechnique("owner", "s")).isNull();
        assertThrows(AppException.class, () -> cookingSessionService.saveRecoveryDecision("owner", "s", request));
        when(profileProvider.findPantryRestrictions("owner")).thenReturn(Optional.of(allowed));
        session.setRoomCode("ROOM");
        assertThrows(AppException.class, () -> cookingSessionService.saveRecoveryDecision("owner", "s", request));
        session.setRoomCode(null);
        recipe.getSteps().get(2).setMicroSteps(List.of("Add egg"));
        assertThrows(AppException.class, () -> cookingSessionService.saveRecoveryDecision("owner", "s", request));
        recipe.getSteps().get(2).setMicroSteps(null);
        assertThat(cookingSessionService.getReviewedRecoveryTechnique("owner", "s").futureStep()).isEqualTo(3);
        var subset = new ProfileProvider.PantryRestrictions(List.of(), List.of(), List.of("eggs"));
        when(profileProvider.findPantryRestrictions("owner")).thenReturn(Optional.of(subset));
        assertThat(cookingSessionService.getReviewedRecoveryTechnique("owner", "s")).isNotNull();
        assertThrows(AppException.class, () -> cookingSessionService.saveRecoveryDecision("owner", "s", request));
        when(profileProvider.findPantryRestrictions("owner")).thenReturn(Optional.of(allowed));
        assertThat(cookingSessionService.saveRecoveryDecision("owner", "s", request).getSupplyIndexes()).isEmpty();
        session.setCurrentStep(3);
        assertThat(cookingSessionService.getReviewedRecoveryTechnique("owner", "s")).isNotNull();
        when(profileProvider.findPantryRestrictions("owner")).thenReturn(Optional.of(subset));
        assertThat(cookingSessionService.getReviewedRecoveryTechnique("owner", "s")).isNull();
        when(profileProvider.findPantryRestrictions("owner")).thenReturn(Optional.of(
                new ProfileProvider.PantryRestrictions(List.of(), List.of(), List.of("eggs", "cereals_gluten", "sesame"))));
        assertThat(cookingSessionService.getReviewedRecoveryTechnique("owner", "s")).isNull();
        var undo = new RecoveryUndoRequest();
        undo.setOperationId(java.util.UUID.randomUUID().toString());
        undo.setExpectedDecisionRevision(1L);
        cookingSessionService.undoRecoveryDecision("owner", "s", undo);
        assertThat(session.getRecoveryDecision()).isNull();
    }

    private RecoveryDecisionRequest recoveryRequest(Recipe recipe) {
        RecoveryDecisionRequest request = new RecoveryDecisionRequest();
        request.setOperationId(java.util.UUID.randomUUID().toString());
        request.setRecipeRevision(com.chefkix.culinary.features.session.entity.RecoveryRecipe.from(recipe).revision());
        request.setCurrentStep(2);
        request.setIntent("oversalted");
        request.setSupplyIndexes(List.of(0));
        request.setSupplyQualifiers(List.of("unseasoned"));
        request.setExpectedDecisionRevision(0L);
        return request;
    }

    private Recipe recoveryRecipe() {
        Recipe recipe = buildRecipe("r", "Filling", 100);
        recipe.setSteps(List.of(new Step(), new Step(), new Step()));
        recipe.setFullIngredientList(List.of(new com.chefkix.culinary.features.recipe.entity.Ingredient("Cabbage", "1", "")));
        when(recipeRepository.findById("r")).thenReturn(Optional.of(recipe));
        return recipe;
    }

    @Test
    void recoveryGuardsVersionsIncludingAfterUndo() {
        CookingSession session = buildActiveSession("owner", "s", "r");
        session.setCurrentStep(2);
        when(sessionRepository.findById("s")).thenReturn(Optional.of(session));
        Recipe recipe = recoveryRecipe();
        var request = recoveryRequest(recipe);
        assertThrows(AppException.class, () -> cookingSessionService.saveRecoveryDecision("other", "s", request));
        request.setRecipeRevision("stale");
        assertThrows(AppException.class, () -> cookingSessionService.saveRecoveryDecision("owner", "s", request));
        var first = recoveryRequest(recipe);
        var saved = cookingSessionService.saveRecoveryDecision("owner", "s", first);
        assertThat(cookingSessionService.saveRecoveryDecision("owner", "s", first)).isSameAs(saved);
        verify(sessionRepository, times(1)).save(session);
        var undo = new RecoveryUndoRequest();
        undo.setOperationId(java.util.UUID.randomUUID().toString());
        undo.setExpectedDecisionRevision(1L);
        assertThrows(AppException.class, () -> cookingSessionService.undoRecoveryDecision("other", "s", undo));
        cookingSessionService.undoRecoveryDecision("owner", "s", undo);
        cookingSessionService.undoRecoveryDecision("owner", "s", undo);
        assertThrows(AppException.class, () -> cookingSessionService.saveRecoveryDecision("owner", "s", first));
        var second = recoveryRequest(recipe);
        second.setExpectedDecisionRevision(2L);
        assertThat(cookingSessionService.saveRecoveryDecision("owner", "s", second).getDecisionRevision()).isEqualTo(3);
        assertThrows(AppException.class, () -> cookingSessionService.undoRecoveryDecision("owner", "s", undo));
        session.setStatus(SessionStatus.COMPLETED);
        assertThrows(AppException.class, () -> cookingSessionService.saveRecoveryDecision("owner", "s", second));
    }

    @Test
    @org.junit.jupiter.api.condition.EnabledIfSystemProperty(named = "recovery.mongo", matches = "true")
    void recoveryMongoRoundTripThroughAuthenticatedController() {
        try (var client = com.mongodb.client.MongoClients.create("mongodb://127.0.0.1:37266/?serverSelectionTimeoutMS=3000")) {
            var mongo = new org.springframework.data.mongodb.core.MongoTemplate(client, "recovery_" + System.nanoTime());
            var session = buildActiveSession("owner", "s", "r");
            session.setCurrentStep(2);
            mongo.insert(session);
            when(sessionRepository.findById("s")).thenAnswer(i -> Optional.ofNullable(mongo.findById("s", CookingSession.class)));
            when(sessionRepository.save(any(CookingSession.class))).thenAnswer(i -> mongo.save((CookingSession) i.getArgument(0)));
            var recipe = recoveryRecipe();
            when(helper.mapToCurrentSessionResponse(any(), any())).thenCallRealMethod();
            var controller = new com.chefkix.culinary.features.session.controller.CookingSessionController(cookingSessionService);
            setAuthenticatedUser("owner");
            var request = recoveryRequest(recipe);
            controller.saveRecoveryDecision("s", request);
            assertThrows(org.springframework.dao.OptimisticLockingFailureException.class, () -> mongo.save(session));
            var loaded = controller.getSessionBySessionId("s").getData();
            assertThat(loaded.getRecoveryDecision().getSupplyQualifiers()).containsExactly("unseasoned");
            assertThat(loaded.getRecoveryRevision()).isEqualTo(1);
            setAuthenticatedUser("other");
            assertThrows(AppException.class, () -> controller.getSessionBySessionId("s"));
            setAuthenticatedUser("owner");
            var undo = new RecoveryUndoRequest();
            undo.setOperationId(java.util.UUID.randomUUID().toString());
            undo.setExpectedDecisionRevision(1L);
            controller.undoRecoveryDecision("s", undo);
            var cleared = controller.getSessionBySessionId("s").getData();
            assertThat(cleared.getRecoveryDecision()).isNull();
            assertThat(cleared.getRecoveryRevision()).isEqualTo(2);
        }
    }
}
