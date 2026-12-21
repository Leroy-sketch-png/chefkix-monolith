package com.chefkix.identity.service;

import static org.assertj.core.api.Assertions.assertThat;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import com.chefkix.culinary.api.RecipeProvider;
import com.chefkix.culinary.api.SessionProvider;
import com.chefkix.culinary.api.dto.SessionInfo;
import com.chefkix.identity.dto.request.internal.InternalCompletionRequest;
import com.chefkix.identity.dto.response.RecipeCompletionResponse;
import com.chefkix.identity.entity.Statistics;
import com.chefkix.identity.entity.UserProfile;
import com.chefkix.identity.mapper.ProfileMapper;
import com.chefkix.identity.repository.UserProfileRepository;
import com.chefkix.shared.event.GamificationNotificationEvent;
import com.chefkix.shared.service.KafkaIdempotencyService;
import java.time.Duration;
import java.time.Instant;
import java.util.Optional;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.ArgumentCaptor;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.context.annotation.Lazy;
import org.springframework.data.mongodb.core.MongoTemplate;
import org.springframework.kafka.core.KafkaTemplate;

@ExtendWith(MockitoExtension.class)
class StatisticsServiceTest {

    @Mock
    private MongoTemplate mongoTemplate;
    @Mock
    private UserProfileRepository userProfileRepository;
    @Mock
    private ProfileMapper profileMapper;
    @Mock
    private KafkaTemplate<String, Object> kafkaTemplate;
    @Mock
    private SettingsService settingsService;
    @Mock
    private BlockService blockService;
    @Mock
    private KafkaIdempotencyService idempotencyService;
    @Mock
    @Lazy
    private RecipeProvider recipeProvider;
        @Mock
        private SessionProvider sessionProvider;

    @InjectMocks
    private StatisticsService statisticsService;

    @Test
    void durableCompletionAndRedeliveryShareOneReceiptWhileLinkIsSeparate() throws Exception {
        UserProfile profile = UserProfile.builder().userId("u")
                .statistics(Statistics.builder().currentXP(100.0).currentXPGoal(1000.0).currentLevel(1).build())
                .build();
        when(userProfileRepository.findByUserId("u")).thenReturn(Optional.of(profile));
        String key = com.chefkix.shared.event.CookingXpKey.of("COOKING_SESSION", "u", "s");
        InternalCompletionRequest request = InternalCompletionRequest.builder().userId("u").sessionId("s")
                .recipeId("r").xpAmount(40).idempotencyKey(key).build();
        statisticsService.updateAfterCompletion(request);
        statisticsService.updateAfterCompletion(request);
        statisticsService.rewardXpFull("u", 40, null, false, "r", "COOKING_SESSION", "s");
        statisticsService.rewardXpFull("u", 30, null, false, "r", "LINKING_POST", "s");
        statisticsService.rewardXpFull("u", 30, null, false, "r", "LINKING_POST", "s");
        assertThat(profile.getStatistics().getCurrentXP()).isEqualTo(170.0);
        assertThat(profile.getCookingXpReceipts()).hasSize(2);
        verify(userProfileRepository, org.mockito.Mockito.times(2)).save(profile);
        verify(idempotencyService, never()).tryProcess(any(), any());
        String json = new com.fasterxml.jackson.databind.ObjectMapper().findAndRegisterModules().writeValueAsString(profile);
        assertThat(json).doesNotContain("cookingXpReceipts", key);
    }

    @Test
    void creatorBonusRedeliveryDoesNotCreditOrIncrementTwice() {
        UserProfile profile = UserProfile.builder().userId("creator")
                .statistics(Statistics.builder().currentXP(100.0).currentXPGoal(1000.0).currentLevel(1).build())
                .build();
        when(userProfileRepository.findByUserId("creator")).thenReturn(Optional.of(profile));
        statisticsService.applyCreatorCookingReward("creator", 6, "s");
        statisticsService.applyCreatorCookingReward("creator", 6, "s");
        assertThat(profile.getStatistics().getCurrentXP()).isEqualTo(106.0);
        assertThat(profile.getStatistics().getTotalCooksOfYourRecipes()).isEqualTo(1L);
        verify(userProfileRepository, org.mockito.Mockito.times(1)).save(profile);
    }

    @Test
    void conflictingProfileSaveCanRetryAgainstTheWinningReceipt() {
        UserProfile stale = UserProfile.builder().userId("u")
                .statistics(Statistics.builder().currentXP(100.0).currentXPGoal(1000.0).currentLevel(1).build()).build();
        UserProfile winner = UserProfile.builder().userId("u")
                .statistics(Statistics.builder().currentXP(130.0).currentXPGoal(1000.0).currentLevel(1).build()).build();
        CookingXpReceipt.mark(winner, "LINKING_POST", "s");
        when(userProfileRepository.findByUserId("u")).thenReturn(Optional.of(stale), Optional.of(winner));
        when(userProfileRepository.save(stale)).thenThrow(new org.springframework.dao.OptimisticLockingFailureException("race"));
        assertThrows(org.springframework.dao.OptimisticLockingFailureException.class,
                () -> statisticsService.rewardXpFull("u", 30, null, false, "r", "LINKING_POST", "s"));
        statisticsService.rewardXpFull("u", 30, null, false, "r", "LINKING_POST", "s");
        assertThat(winner.getStatistics().getCurrentXP()).isEqualTo(130.0);
        verify(userProfileRepository, never()).save(winner);
    }

    @Test
    void updateAfterCompletionSkipsDuplicateIdempotencyKeyWithoutSavingAgain() {
        String userId = "user-1";
        String idempotencyKey = "xp:COOKING_SESSION:user-1:session-1";
        Statistics stats = Statistics.builder()
                .currentLevel(3)
                .currentXP(275.0)
                .currentXPGoal(500.0)
                .completionCount(7L)
                .build();
        UserProfile profile = UserProfile.builder()
                .userId(userId)
                .statistics(stats)
                .build();
        InternalCompletionRequest request = InternalCompletionRequest.builder()
                .userId(userId)
                .xpAmount(90)
                .idempotencyKey(idempotencyKey)
                .build();

        when(idempotencyService.tryProcess(idempotencyKey, "xp-delivery")).thenReturn(false);
        when(userProfileRepository.findByUserId(userId)).thenReturn(Optional.of(profile));

        RecipeCompletionResponse response = statisticsService.updateAfterCompletion(request);

        assertThat(response.getCurrentLevel()).isEqualTo(3);
        assertThat(response.getCurrentXP()).isEqualTo(275);
        assertThat(response.getCompletionCount()).isEqualTo(7L);
        assertThat(response.getLeveledUp()).isFalse();
        verify(userProfileRepository, never()).save(any(UserProfile.class));
        verify(idempotencyService, never()).removeProcessed(any(), any());
    }

    @Test
    void updateAfterCompletionRemovesReservationWhenSaveFails() {
        String userId = "user-1";
        String idempotencyKey = "xp:COOKING_SESSION:user-1:session-1";
        Statistics stats = Statistics.builder()
                .currentLevel(1)
                .currentXP(0.0)
                .currentXPGoal(1000.0)
                .completionCount(0L)
                .build();
        UserProfile profile = UserProfile.builder()
                .userId(userId)
                .statistics(stats)
                .build();
        InternalCompletionRequest request = InternalCompletionRequest.builder()
                .userId(userId)
                .xpAmount(120)
                .idempotencyKey(idempotencyKey)
                .build();

        when(idempotencyService.tryProcess(idempotencyKey, "xp-delivery")).thenReturn(true);
        when(userProfileRepository.findByUserId(userId)).thenReturn(Optional.of(profile));
        when(userProfileRepository.save(profile)).thenThrow(new RuntimeException("db write failed"));

        assertThrows(RuntimeException.class, () -> statisticsService.updateAfterCompletion(request));

        verify(idempotencyService).removeProcessed(idempotencyKey, "xp-delivery");
    }

        @Test
        void updateAfterCompletionAppliesCookingAndChallengeProgression() {
                String userId = "user-1";
                String idempotencyKey = "xp:COOKING_SESSION:user-1:session-1";
                Instant now = Instant.now();
                Statistics stats = Statistics.builder()
                                .currentLevel(1)
                                .currentXP(100.0)
                                .currentXPGoal(1000.0)
                                .completionCount(2L)
                                .streakCount(2)
                                .longestStreak(2)
                                .challengeStreak(1)
                                .lastCookAt(now.minus(Duration.ofHours(24)))
                                .lastChallengeAt(now.minus(Duration.ofHours(12)))
                                .build();
                UserProfile profile = UserProfile.builder()
                                .userId(userId)
                                .statistics(stats)
                                .build();
                InternalCompletionRequest request = InternalCompletionRequest.builder()
                                .userId(userId)
                                .xpAmount(120)
                                .recipeId("recipe-1")
                                .challengeCompleted(true)
                                .idempotencyKey(idempotencyKey)
                                .build();

                when(idempotencyService.tryProcess(idempotencyKey, "xp-delivery")).thenReturn(true);
                when(userProfileRepository.findByUserId(userId)).thenReturn(Optional.of(profile));
                when(userProfileRepository.save(profile)).thenReturn(profile);

                RecipeCompletionResponse response = statisticsService.updateAfterCompletion(request);

                assertThat(stats.getCompletionCount()).isEqualTo(3L);
                assertThat(stats.getStreakCount()).isEqualTo(3);
                assertThat(stats.getLongestStreak()).isEqualTo(3);
                assertThat(stats.getChallengeStreak()).isEqualTo(2);
                assertThat(stats.getLastCookAt()).isNotNull();
                assertThat(stats.getLastChallengeAt()).isNotNull();
                assertThat(stats.getRecipeCookCounts()).containsEntry("recipe-1", 1);
                assertThat(stats.getRecipesCooked()).isEqualTo(1L);
                assertThat(stats.getRecipesMastered()).isZero();
                assertThat(response.getCompletionCount()).isEqualTo(3L);
                verify(userProfileRepository).save(profile);
        }

    @Test
    void updateAfterCompletionSendsCookingSessionNotificationWithSessionMetadata() {
        String userId = "user-1";
        String idempotencyKey = "xp:COOKING_SESSION:user-1:session-1";
        Statistics stats = Statistics.builder()
                .currentLevel(1)
                .currentXP(100.0)
                .currentXPGoal(1000.0)
                .completionCount(2L)
                .streakCount(1)
                .longestStreak(1)
                .build();
        UserProfile profile = UserProfile.builder()
                .userId(userId)
                .displayName("Chef Kix")
                .statistics(stats)
                .build();
        InternalCompletionRequest request = InternalCompletionRequest.builder()
                .userId(userId)
                .xpAmount(120)
                .recipeId("recipe-1")
                .sessionId("session-1")
                .challengeCompleted(false)
                .idempotencyKey(idempotencyKey)
                .build();

        when(idempotencyService.tryProcess(idempotencyKey, "xp-delivery")).thenReturn(true);
        when(userProfileRepository.findByUserId(userId)).thenReturn(Optional.of(profile));
        when(userProfileRepository.save(profile)).thenReturn(profile);
        when(sessionProvider.getSession("session-1")).thenReturn(SessionInfo.builder()
                .id("session-1")
                .recipeId("recipe-1")
                .recipeTitle("Miso Ramen")
                .pendingXp(280.0)
                .build());

        statisticsService.updateAfterCompletion(request);

        ArgumentCaptor<GamificationNotificationEvent> eventCaptor = ArgumentCaptor.forClass(GamificationNotificationEvent.class);
        verify(kafkaTemplate).send(eq("gamification-delivery"), eventCaptor.capture());
        GamificationNotificationEvent event = eventCaptor.getValue();
        assertThat(event.getSource()).isEqualTo("COOKING_SESSION");
        assertThat(event.getSessionId()).isEqualTo("session-1");
        assertThat(event.getRecipeId()).isEqualTo("recipe-1");
        assertThat(event.getRecipeTitle()).isEqualTo("Miso Ramen");
        assertThat(event.getPendingXp()).isEqualTo(280.0);
    }
}
