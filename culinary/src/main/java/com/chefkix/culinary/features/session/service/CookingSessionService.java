package com.chefkix.culinary.features.session.service;

import com.chefkix.social.api.PostProvider;
import com.chefkix.social.api.dto.RecentCookRequest;
import com.chefkix.identity.api.ProfileProvider;
import com.chefkix.identity.api.dto.BasicProfileInfo;
import com.chefkix.identity.api.dto.CompletionRequest;
import com.chefkix.identity.api.dto.CompletionResult;
import com.chefkix.social.api.dto.PostLinkInfo;
import com.chefkix.culinary.common.dto.query.SessionHistoryQuery;
import com.chefkix.culinary.features.challenge.dto.response.ChallengeRewardResult;
import com.chefkix.culinary.features.session.entity.CookingSession;
import com.chefkix.culinary.features.session.entity.RecoveryRecipe;
import com.chefkix.culinary.features.session.model.ActiveCookingPresence;
import com.chefkix.culinary.features.recipe.entity.Recipe;
import com.chefkix.culinary.common.enums.RecipeStatus;
import com.chefkix.culinary.common.enums.RecipeVisibility;
import com.chefkix.culinary.common.enums.SessionStatus;
import com.chefkix.culinary.common.enums.TimerEventType;
import com.chefkix.shared.exception.AppException;
import com.chefkix.shared.exception.ErrorCode;
import com.chefkix.culinary.common.helper.RecipeHelper;
import com.chefkix.culinary.features.session.dto.request.*;
import com.chefkix.culinary.features.session.dto.response.*;
import com.chefkix.culinary.features.session.mapper.CookingSessionMapper;
import com.chefkix.culinary.features.session.repository.ActiveCookingRedisRepository;
import com.chefkix.culinary.features.session.repository.CookingSessionRepository;
import com.chefkix.culinary.features.recipe.repository.RecipeRepository;
import com.chefkix.culinary.features.challenge.service.ChallengeService;
import com.chefkix.culinary.features.duel.service.DuelService;
import com.chefkix.culinary.features.room.model.CookingRoom;
import com.chefkix.culinary.features.room.repository.CookingRoomRedisRepository;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.dao.OptimisticLockingFailureException;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;
import java.time.ZoneOffset;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Objects;
import java.util.Optional;

@Service
@Slf4j
@RequiredArgsConstructor
public class CookingSessionService {

    private static final String SHARE_URL_BASE = "https://chefkix.app/recipes/";
    private static final int COMPLETION_CLAIM_MINUTES = 2;

    private final CookingSessionRepository sessionRepository;
    private final RecipeRepository recipeRepository;
    private final CookingSessionMapper sessionMapper;
    private final ChallengeService challengeService;
    private final RecipeHelper helper;
    private final ProfileProvider profileProvider;
    private final PostProvider postProvider;
    private final CookingRoomRedisRepository roomRepository;
    private final ActiveCookingRedisRepository activeCookingRepository;
    private final com.chefkix.culinary.features.achievement.service.AchievementService achievementService;
    private final DuelService duelService;

    private static final List<String> RECOVERY_INTENTS = List.of(
            "liquid_thin", "liquid_thick", "oversalted", "dry_dough", "early_grainy_cream");
    private static final List<String> RECOVERY_QUALIFIERS = List.of("unseasoned", "plain", "exact");

    public ReviewedRecoveryTechnique.Offer getReviewedRecoveryTechnique(String userId, String sessionId) {
        CookingSession session = sessionRepository.findById(sessionId)
                .orElseThrow(() -> new AppException(ErrorCode.SESSION_NOT_FOUND));
        requireRecoveryOwner(session, userId);
        if (session.getRoomCode() != null) return null;
        Recipe recipe = recipeRepository.findById(session.getRecipeId())
                .orElseThrow(() -> new AppException(ErrorCode.RECIPE_NOT_FOUND));
        return reviewedTechnique(session, recipe, RecoveryRecipe.from(recipe).revision(), userId);
    }

    private ReviewedRecoveryTechnique.Offer reviewedTechnique(CookingSession session, Recipe recipe,
            String revision, String userId) {
        if (session.getRoomCode() != null || session.getCompletedSteps() == null) return null;
        var offer = ReviewedRecoveryTechnique.verify(recipe, revision,
                profileProvider.findPantryRestrictions(userId).orElse(null));
        if (offer == null || session.getCompletedSteps().contains(offer.futureStep())) return null;
        for (int step = 1; step < offer.currentStep(); step++) {
            if (!session.getCompletedSteps().contains(step)) return null;
        }
        var decision = session.getRecoveryDecision();
        if (decision == null) {
            return Objects.equals(session.getCurrentStep(), offer.currentStep()) &&
                    !session.getCompletedSteps().contains(offer.currentStep()) ? offer : null;
        }
        return offer.intent().equals(decision.getIntent()) && offer.recipeRevision().equals(decision.getRecipeRevision()) &&
                offer.profileRevision().equals(decision.getProfileRevision()) &&
                Objects.equals(decision.getCurrentStep(), offer.currentStep()) &&
                Objects.equals(decision.getDecisionRevision(), session.getRecoveryRevision()) &&
                List.of().equals(decision.getSupplyIndexes()) && List.of().equals(decision.getSupplyQualifiers()) &&
                List.of(offer.currentStep(), offer.futureStep()).contains(session.getCurrentStep()) ? offer : null;
    }

    @Transactional
    public CookingSession.RecoveryDecision saveRecoveryDecision(
            String userId, String sessionId, RecoveryDecisionRequest request) {
        CookingSession session = sessionRepository.findById(sessionId)
                .orElseThrow(() -> new AppException(ErrorCode.SESSION_NOT_FOUND));
        requireRecoveryOwner(session, userId);
        validateRecoveryRequest(request);
        Recipe recipe = recipeRepository.findById(session.getRecipeId())
                .orElseThrow(() -> new AppException(ErrorCode.RECIPE_NOT_FOUND));
        RecoveryRecipe source = RecoveryRecipe.from(recipe);
        if (!source.revision().equals(request.getRecipeRevision()))
            throw new AppException(ErrorCode.RECIPE_CONCURRENT_UPDATE);
        if (ReviewedRecoveryTechnique.RE_EMULSIFY.equals(request.getIntent())) {
            var offer = reviewedTechnique(session, recipe, source.revision(), userId);
            if (offer == null || !offer.profileRevision().equals(request.getProfileRevision()) ||
                    !Objects.equals(request.getCurrentStep(), offer.currentStep()))
                throw new AppException(ErrorCode.INVALID_ACTION);
        }
        if (request.getSupplyIndexes().stream().anyMatch(i -> i >= source.ingredients().size()
                || source.ingredients().get(i).isBlank())) throw new AppException(ErrorCode.INVALID_INPUT);
        CookingSession.RecoveryDecision existing = session.getRecoveryDecision();
        long current = session.getRecoveryRevision();
        if (existing != null && Objects.equals(existing.getOperationId(), request.getOperationId())
                && sameRecovery(existing, request) && Objects.equals(request.getExpectedDecisionRevision(), current - 1))
            return existing;
        if (existing != null || !Objects.equals(request.getExpectedDecisionRevision(), current)
                || !Objects.equals(session.getCurrentStep(), request.getCurrentStep())
                || recipe.getSteps() == null || request.getCurrentStep() > recipe.getSteps().size()
                || session.getCompletedSteps() != null && session.getCompletedSteps().contains(request.getCurrentStep()))
            throw new AppException(ErrorCode.RECIPE_CONCURRENT_UPDATE);
        CookingSession.RecoveryDecision next = CookingSession.RecoveryDecision.builder()
                .operationId(request.getOperationId().trim())
                .recipeRevision(request.getRecipeRevision().trim())
                .profileRevision(request.getProfileRevision())
                .currentStep(request.getCurrentStep())
                .intent(request.getIntent().trim())
                .supplyIndexes(List.copyOf(request.getSupplyIndexes()))
                .supplyQualifiers(List.copyOf(request.getSupplyQualifiers()))
                .decisionRevision(current + 1)
                .build();
        session.setRecoveryRevision(current + 1);
        session.setLastUndoId(null);
        session.setRecoveryDecision(next);
        try {
            sessionRepository.save(session);
            return next;
        } catch (OptimisticLockingFailureException e) {
            throw new AppException(ErrorCode.RECIPE_CONCURRENT_UPDATE);
        }
    }

    @Transactional
    public CookingSession.RecoveryDecision undoRecoveryDecision(
            String userId, String sessionId, RecoveryUndoRequest request) {
        CookingSession session = sessionRepository.findById(sessionId)
                .orElseThrow(() -> new AppException(ErrorCode.SESSION_NOT_FOUND));
        requireRecoveryOwner(session, userId);
        if (!validOperation(request.getOperationId()) || request.getExpectedDecisionRevision() == null)
            throw new AppException(ErrorCode.INVALID_INPUT);
        if (session.getRecoveryDecision() == null && request.getOperationId().equals(session.getLastUndoId())
                && request.getExpectedDecisionRevision() == session.getRecoveryRevision() - 1) return null;
        if (session.getRecoveryDecision() == null || request.getExpectedDecisionRevision() != session.getRecoveryRevision())
            throw new AppException(ErrorCode.RECIPE_CONCURRENT_UPDATE);
        session.setLastUndoId(request.getOperationId());
        session.setRecoveryRevision(session.getRecoveryRevision() + 1);
        session.setRecoveryDecision(null);
        try {
            sessionRepository.save(session);
            return null;
        } catch (OptimisticLockingFailureException e) {
            throw new AppException(ErrorCode.RECIPE_CONCURRENT_UPDATE);
        }
    }

    private void requireRecoveryOwner(CookingSession session, String userId) {
        if (userId == null || userId.isBlank() || !userId.equals(session.getUserId()))
            throw new AppException(ErrorCode.UNAUTHORIZED);
        if (session.getStatus() != SessionStatus.IN_PROGRESS || session.isUserDeleted())
            throw new AppException(ErrorCode.INVALID_ACTION);
    }

    private boolean validOperation(String id) {
        return id != null && id.matches("[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}");
    }

    private void validateRecoveryRequest(RecoveryDecisionRequest request) {
        var indexes = request.getSupplyIndexes();
        var qualifiers = request.getSupplyQualifiers();
        boolean technique = ReviewedRecoveryTechnique.RE_EMULSIFY.equals(request.getIntent());
        if (!validOperation(request.getOperationId()) || request.getCurrentStep() == null || request.getCurrentStep() < 1
                || request.getIntent() == null || !technique && !RECOVERY_INTENTS.contains(request.getIntent())
                || (technique ? request.getProfileRevision() == null || !request.getProfileRevision().matches("[a-f0-9]{64}")
                              : request.getProfileRevision() != null)
                || indexes == null || qualifiers == null || indexes.size() != qualifiers.size()
                || indexes.size() > 10 || (technique != indexes.isEmpty()) || new HashSet<>(indexes).size() != indexes.size()
                || indexes.stream().anyMatch(i -> i == null || i < 0 || i > 100)
                || qualifiers.stream().anyMatch(q -> q == null || !RECOVERY_QUALIFIERS.contains(q))
                || (qualifiers.contains("unseasoned") && (!"oversalted".equals(request.getIntent())
                    || qualifiers.stream().anyMatch(q -> !"unseasoned".equals(q)))))
            throw new AppException(ErrorCode.INVALID_INPUT);
    }

    private boolean sameRecovery(CookingSession.RecoveryDecision existing, RecoveryDecisionRequest request) {
        return Objects.equals(existing.getRecipeRevision(), request.getRecipeRevision())
                && Objects.equals(existing.getProfileRevision(), request.getProfileRevision())
                && Objects.equals(existing.getCurrentStep(), request.getCurrentStep())
                && Objects.equals(existing.getIntent(), request.getIntent())
                && Objects.equals(existing.getSupplyIndexes(), request.getSupplyIndexes())
                && Objects.equals(existing.getSupplyQualifiers(), request.getSupplyQualifiers());
    }

    @Transactional
    public StartSessionResponse startSession(String userId, StartSessionRequest request) {
        Optional<CookingSession> activeSessionOpt = sessionRepository
                .findFirstByUserIdAndStatusIn(userId, List.of(SessionStatus.IN_PROGRESS, SessionStatus.PAUSED, SessionStatus.COMPLETING));

        if (activeSessionOpt.isPresent()) {
            throw new AppException(ErrorCode.SESSION_ALREADY_ACTIVE);
        }

        Recipe recipe = recipeRepository.findById(request.getRecipeId())
                .orElseThrow(() -> new AppException(ErrorCode.RECIPE_NOT_FOUND));
        if (!userId.equals(recipe.getUserId())
                && (recipe.getStatus() != RecipeStatus.PUBLISHED
                    || recipe.getRecipeVisibility() == RecipeVisibility.PRIVATE)) {
            throw new AppException(ErrorCode.RECIPE_NOT_FOUND);
        }

        CookingSession session = CookingSession.builder()
                .userId(userId)
                .recipeId(request.getRecipeId())
                .recipeTitle(recipe.getTitle())
                .coverImageUrl(recipe.getCoverImageUrl())
                .status(SessionStatus.IN_PROGRESS)
            .startedAt(utcNow())
                .currentStep(1)
                .completedSteps(new ArrayList<>())
                .activeTimers(new ArrayList<>())
                .flagged(false)
                .build();

        sessionRepository.save(session);
        setActiveCookingPresence(userId, session, recipe);
        return sessionMapper.toStartSessionResponse(session, recipe);
    }

    @Transactional
    public void logTimerEvent(String userId, String sessionId, TimerEventRequest request) {
        CookingSession session = sessionRepository.findById(sessionId)
                .orElseThrow(() -> new AppException(ErrorCode.SESSION_NOT_FOUND));

        if (session.getStatus() != SessionStatus.IN_PROGRESS) {
            throw new AppException(ErrorCode.INVALID_ACTION);
        }

        TimerEventType eventType = helper.validateAndParseTimerEvent(userId, session, request);
        Recipe recipe = recipeRepository.findById(session.getRecipeId())
                .orElseThrow(() -> new AppException(ErrorCode.RECIPE_NOT_FOUND));

        LocalDateTime serverNow = utcNow();

        CookingSession.TimerEvent logEvent = CookingSession.TimerEvent.builder()
                .stepNumber(request.getStepNumber())
                .event(eventType)
                .clientTimestamp(request.getClientTimestamp())
                .serverTimestamp(serverNow)
                .build();

        if (session.getTimerEvents() == null) session.setTimerEvents(new ArrayList<>());
        session.getTimerEvents().add(logEvent);

        switch (eventType) {
            case START -> helper.handleTimerStart(session, recipe, request.getStepNumber(), serverNow);
            case COMPLETE, SKIP -> helper.handleTimerStop(session, request.getStepNumber());
        }

        sessionRepository.save(session);
    }

    @Transactional
    public SessionCompletionResponse completeSession(String userId, String sessionId, CompleteSessionRequest request) {
        CookingSession session = sessionRepository.findById(sessionId)
                .orElseThrow(() -> new AppException(ErrorCode.SESSION_NOT_FOUND));

        if (!session.getUserId().equals(userId)) throw new AppException(ErrorCode.UNAUTHORIZED);
        if (session.getStatus() != null && session.getStatus().countsAsCompletedCook()) return replayCompletion(userId, session);
        boolean expiredClaim = session.getStatus() == SessionStatus.COMPLETING
                && session.getCompletionClaimedAt() != null
                && session.getCompletionClaimedAt().plusMinutes(COMPLETION_CLAIM_MINUTES).isBefore(utcNow());
        if (session.getStatus() != SessionStatus.IN_PROGRESS && !expiredClaim) {
            throw new AppException(ErrorCode.INVALID_ACTION);
        }

        Recipe recipe = recipeRepository.findById(session.getRecipeId())
                .orElseThrow(() -> new AppException(ErrorCode.RECIPE_NOT_FOUND));

        helper.validateAntiCheat(session, recipe);

        if (session.getCompletedSteps() == null || session.getCompletedSteps().isEmpty()) {
            throw new AppException(ErrorCode.INVALID_ACTION);
        }

        // Claim the versioned document before challenge or reward side effects.
        session.setStatus(SessionStatus.COMPLETING);
        session.setCompletionClaimedAt(utcNow());
        session.setRating(request.getRating());
        session.setNotes(request.getNotes());
        try {
            sessionRepository.save(session);
        } catch (OptimisticLockingFailureException e) {
            throw new AppException(ErrorCode.INVALID_ACTION);
        }

        double masteryMult = helper.calculateMasteryMultiplier(userId, session.getRecipeId());
        double totalEffectiveXp = recipe.getXpReward() * masteryMult;
        double recipeImmediateXp = Math.round(totalEffectiveXp * 0.30);
        double pendingXp = Math.round(totalEffectiveXp * 0.70);

        Optional<ChallengeRewardResult> challengeResult = challengeService.checkAndCompleteChallenge(userId, recipe);
        Optional<ChallengeRewardResult> weeklyResult = challengeService.checkAndCompleteWeeklyChallenge(userId, recipe);

        try {
            challengeService.checkAndAdvanceCommunityChallenge(userId, recipe);
        } catch (Exception e) {
            log.warn("Community challenge check failed for user {} ({})",
                    userId, e.getClass().getSimpleName());
        }

        Optional<ChallengeRewardResult> seasonalResult = challengeService.checkAndAdvanceSeasonalChallenge(userId, recipe);
        List<ChallengeRewardResult> completedChallengeRewards = java.util.stream.Stream.of(
                        challengeResult, weeklyResult, seasonalResult)
                .flatMap(Optional::stream)
                .toList();
        int challengeBonusXp = completedChallengeRewards.stream()
                .mapToInt(ChallengeRewardResult::getBonusXp)
                .sum();
        double immediateXpBeforeCoOp = recipeImmediateXp + challengeBonusXp;
        double baseXp = immediateXpBeforeCoOp;
        boolean challengeCompleted =
                !completedChallengeRewards.isEmpty();

        double coOpMultiplier = 1.0;
        String coOpReason = null;
        if (session.getRoomCode() != null) {
            var roomOpt = roomRepository.findByRoomCode(session.getRoomCode());
            if (roomOpt.isPresent()) {
                CookingRoom room = roomOpt.get();
                long cookCount = room.getParticipants().stream()
                        .filter(p -> !"SPECTATOR".equals(p.getRole()))
                        .count();
                if (cookCount == 2) { coOpMultiplier = 1.2; coOpReason = "CO_OP_DUO"; }
                else if (cookCount >= 3) { coOpMultiplier = 1.1; coOpReason = "CO_OP_GROUP"; }
            }
        }
        if (coOpMultiplier > 1.0) {
            baseXp = Math.round(baseXp * coOpMultiplier);
            pendingXp = Math.round(pendingXp * coOpMultiplier);
            log.info("Co-op multiplier applied: {}× ({}) for session {}", coOpMultiplier, coOpReason, sessionId);
        }
        int coOpBonusXp = (int) Math.round(baseXp - immediateXpBeforeCoOp);

        LocalDateTime now = utcNow();
        session.setStatus(SessionStatus.COMPLETED);
        session.setRecoveryDecision(null);
        session.setCompletionClaimedAt(null);
        session.setCompletionChallengeCompleted(challengeCompleted);
        session.setCompletionRewardV2(true);
        session.setCompletionDeliveryPending(true);
        session.setCompletedAt(now);
        session.setPostDeadline(now.plusDays(14));
        session.setBaseXpAwarded(baseXp);
        session.setPendingXp(pendingXp);
        session.setXpMultiplier(coOpMultiplier > 1.0 ? coOpMultiplier : null);
        session.setXpMultiplierReason(coOpReason);
        session.setRating(request.getRating());
        session.setNotes(request.getNotes());
        sessionRepository.save(session);
        removeActiveCookingPresence(userId);

        helper.updateSessionRecipeStatsOnce(recipe.getId(), sessionId, false, 0);

        try {
            if (isPublicCookingRecipe(recipe) && profileProvider.isShowCookingActivity(userId)) {
                BasicProfileInfo profile = profileProvider.getBasicProfile(userId);
                if (profile != null) {
                    int durationMinutes = (int) java.time.Duration.between(session.getStartedAt(), now).toMinutes();
                    postProvider.createRecentCookPost(
                            RecentCookRequest.builder()
                                    .userId(userId)
                                    .sessionId(sessionId)
                                    .recipeId(recipe.getId())
                                    .recipeTitle(recipe.getTitle())
                                    .coverImageUrl(recipe.getCoverImageUrl() != null && !recipe.getCoverImageUrl().isEmpty()
                                            ? recipe.getCoverImageUrl().get(0) : null)
                                    .durationMinutes(durationMinutes)
                                    .displayName(profile.getDisplayName())
                                    .avatarUrl(profile.getAvatarUrl())
                                    .build());
                }
            }
        } catch (Exception e) {
            log.warn("Failed to auto-create RECENT_COOK post for session {} ({})",
                    sessionId, e.getClass().getSimpleName());
        }

        String challengeTitles = String.join(" & ", completedChallengeRewards.stream()
                .map(ChallengeRewardResult::getChallengeTitle)
                .toList());
        String description = "Completed cooking: " + recipe.getTitle()
                + (!challengeTitles.isBlank() ? " & Challenge: " + challengeTitles : "");
        String idempotencyKey = com.chefkix.shared.event.CookingXpKey.of("COOKING_SESSION", userId, sessionId);
        CompletionRequest completionRequest = CompletionRequest.builder()
                .userId(userId)
                .xpAmount((int) baseXp)
                .sessionId(sessionId)
            .recipeId(recipe.getId())
            .challengeCompleted(challengeCompleted)
.newBadges(null)
                .idempotencyKey(idempotencyKey)
                .build();

        CompletionResult profileResult = null;
        String xpDeliveryStatus = "QUEUED";
        try {
            profileResult = profileProvider.updateAfterCompletion(completionRequest);
            if (profileResult != null) {
                xpDeliveryStatus = "APPLIED";
                log.info("Completion XP applied for user {}: +{} XP, leveledUp={}, level {}->{}",
                        userId, baseXp, profileResult.isLeveledUp(), profileResult.getOldLevel(), profileResult.getNewLevel());
            } else {
                throw new IllegalStateException("Identity completion returned no result");
            }
        } catch (Exception e) {
            log.error("Failed to sync XP with identity service for user {} ({})",
                    userId, e.getClass().getSimpleName());
            helper.sendXpEventWithChallenge(
                    userId,
                    baseXp,
                    "COOKING_SESSION",
                    sessionId,
                    description,
                    challengeCompleted,
                    recipe.getId());
        }

        session.setCompletionDeliveryPending(false);
        saveDeliveryProgress(session);

        List<String> newAchievements = List.of();
        try {
            newAchievements = achievementService.evaluateAfterCookingCompletion(userId, session, recipe);
        } catch (Exception e) {
            log.warn("Achievement evaluation failed for user {} ({})",
                    userId, e.getClass().getSimpleName());
        }

        try {
            duelService.onSessionCompleted(userId, session);
        } catch (Exception e) {
            log.warn("Duel linkage failed for user {} ({})",
                    userId, e.getClass().getSimpleName());
        }

        int baseXpInt = (int) Math.round(baseXp);
        int pendingXpInt = (int) Math.round(pendingXp);
        String completionMessage = "APPLIED".equals(xpDeliveryStatus)
                ? "Congrats! +" + baseXpInt + " XP earned. Post to unlock " + pendingXpInt + " more XP!"
                : "Cooking complete. +" + baseXpInt + " XP is processing. Post to unlock " + pendingXpInt + " more XP!";
        SessionCompletionResponse.SessionCompletionResponseBuilder responseBuilder = SessionCompletionResponse.builder()
                .sessionId(session.getId())
                .status("COMPLETED")
                .completedAt(session.getCompletedAt())
                .baseXpAwarded(baseXpInt)
                .recipeXpAwarded((int) Math.round(recipeImmediateXp))
                .coOpBonusXp(coOpBonusXp)
                .pendingXp(pendingXpInt)
                .xpBreakdown(recipe.getXpBreakdown())
                .completedChallengeRewards(completedChallengeRewards)
                .xpDeliveryStatus(xpDeliveryStatus)
                .postDeadline(session.getPostDeadline())
                .xpMultiplier(coOpMultiplier > 1.0 ? coOpMultiplier : null)
                .xpMultiplierReason(coOpReason)
                .newAchievements(newAchievements)
                .message(completionMessage);

        if (profileResult != null) {
            responseBuilder
                    .leveledUp(profileResult.isLeveledUp())
                    .oldLevel(profileResult.getOldLevel())
                    .newLevel(profileResult.getNewLevel())
                    .currentXp(profileResult.getCurrentXP())
                    .xpToNextLevel(profileResult.getXpToNextLevel());
        }

        return responseBuilder.build();
    }

    private SessionCompletionResponse replayCompletion(String userId, CookingSession session) {
        if (!session.isCompletionRewardV2() || !session.isCompletionDeliveryPending()) {
            return SessionCompletionResponse.builder().sessionId(session.getId()).status(session.getStatus().name())
                    .completedAt(session.getCompletedAt()).baseXpAwarded(0).recipeXpAwarded(0).coOpBonusXp(0)
                    .pendingXp(session.getPendingXp() == null ? 0 : (int) Math.round(session.getPendingXp()))
                    .postDeadline(session.getPostDeadline()).xpDeliveryStatus("UNKNOWN")
                    .completedChallengeRewards(List.of()).newAchievements(List.of())
                    .message("Cooking was already completed; no additional XP was requested.").build();
        }
        Recipe recipe = recipeRepository.findById(session.getRecipeId())
                .orElseThrow(() -> new AppException(ErrorCode.RECIPE_NOT_FOUND));
        int amount = session.getBaseXpAwarded() == null ? 0 : (int) Math.round(session.getBaseXpAwarded());
        String sessionId = session.getId();
        String delivery = "APPLIED";
        try {
            helper.updateSessionRecipeStatsOnce(recipe.getId(), sessionId, false, 0);
            CompletionResult result = profileProvider.updateAfterCompletion(CompletionRequest.builder()
                    .userId(userId).xpAmount(amount).sessionId(sessionId).recipeId(recipe.getId())
                    .challengeCompleted(session.isCompletionChallengeCompleted())
                    .idempotencyKey(com.chefkix.shared.event.CookingXpKey.of("COOKING_SESSION", userId, sessionId)).build());
            if (result == null) throw new IllegalStateException("Identity completion returned no result");
        } catch (Exception e) {
            delivery = "QUEUED";
            helper.sendXpEventWithChallenge(userId, amount, "COOKING_SESSION", sessionId,
                    "Completed cooking: " + recipe.getTitle(), session.isCompletionChallengeCompleted(), recipe.getId());
        }
        session.setCompletionDeliveryPending(false);
        saveDeliveryProgress(session);
        return SessionCompletionResponse.builder().sessionId(sessionId).status(session.getStatus().name())
                .completedAt(session.getCompletedAt()).baseXpAwarded(0).recipeXpAwarded(0).coOpBonusXp(0)
                .pendingXp(session.getPendingXp() == null ? 0 : (int) Math.round(session.getPendingXp()))
                .postDeadline(session.getPostDeadline()).xpDeliveryStatus(delivery)
                .completedChallengeRewards(List.of()).newAchievements(List.of())
                .message("Cooking was already completed; reward delivery was reconciled.").build();
    }

    private void saveDeliveryProgress(CookingSession session) {
        try {
            sessionRepository.save(session);
        } catch (OptimisticLockingFailureException e) {
            // Another delivery attempt owns the newer document; the durable pending flag remains retryable.
            log.info("Concurrent reward delivery progress for session {}", session.getId());
        }
    }

    @Transactional
    public SessionLinkingResponse linkSession(String userId, String sessionId, SessionLinkingRequest request) {
        CookingSession session = helper.validateSessionForLinking(sessionId, userId, request.getPostId());
        PostLinkInfo postData = validateLinkPost(userId, sessionId, request.getPostId());
        Recipe recipe = recipeRepository.findById(session.getRecipeId())
                .orElseThrow(() -> new AppException(ErrorCode.RECIPE_NOT_FOUND));

        boolean replay = session.getStatus() == SessionStatus.POSTED;
        int finalXpToAward = replay
                ? (session.getRemainingXpAwarded() == null ? 0 : (int) Math.round(session.getRemainingXpAwarded()))
                : helper.calculateFinalXpForLinking(session, postData);

        if (!replay) {
            session.setStatus(SessionStatus.POSTED);
            session.setLinkRewardV2(true);
            session.setLinkDeliveryPending(true);
            session.setPostId(request.getPostId());
            session.setPendingXp(0.0);
            session.setRemainingXpAwarded((double) finalXpToAward);
            session.setLinkedAt(utcNow());
            try {
                sessionRepository.save(session);
            } catch (OptimisticLockingFailureException e) {
                CookingSession latest = sessionRepository.findById(sessionId)
                        .orElseThrow(() -> new AppException(ErrorCode.SESSION_NOT_FOUND));
                if (!Objects.equals(latest.getUserId(), userId) || latest.getStatus() != SessionStatus.POSTED
                        || !Objects.equals(latest.getPostId(), request.getPostId())) {
                    throw new AppException(ErrorCode.SESSION_ALREADY_LINKED);
                }
                session = latest;
                finalXpToAward = latest.getRemainingXpAwarded() == null ? 0
                        : (int) Math.round(latest.getRemainingXpAwarded());
                replay = true;
            }
        }

        if (replay && (!session.isLinkRewardV2() || !session.isLinkDeliveryPending())) {
            return SessionLinkingResponse.builder().sessionId(sessionId).postId(request.getPostId())
                    .badgesEarned(List.of()).xpAwarded(0)
                    .totalXpForRecipe((int) Math.round((session.getBaseXpAwarded() == null ? 0 : session.getBaseXpAwarded())
                            + finalXpToAward)).creatorBonusAwarded(false).build();
        }

        List<String> badgesEarned = (recipe.getRewardBadges() != null) 
                ? new ArrayList<>(recipe.getRewardBadges()) 
                : new ArrayList<>();

        try {
            postProvider.updatePostXp(request.getPostId(), finalXpToAward);
            log.info("Updated post {} with xpEarned={}", request.getPostId(), finalXpToAward);
        } catch (AppException e) {
            throw e;
        } catch (Exception e) {
            log.error("Failed to persist post xpEarned for post {} ({})",
                    request.getPostId(), e.getClass().getSimpleName());
            throw new AppException(ErrorCode.POST_SERVICE_ERROR);
        }

        helper.updateSessionRecipeStatsOnce(recipe.getId(), sessionId, true, finalXpToAward);
        helper.sendXpEventWithBadges(
            userId,
            finalXpToAward,
            "LINKING_POST",
            sessionId,
            "Linking Post ID: " + request.getPostId(),
            badgesEarned,
            recipe.getId());

        boolean creatorBonusQueued = recipe.getUserId() != null
                && helper.processCreatorBonus(recipe, userId, sessionId);
        session.setLinkDeliveryPending(false);
        saveDeliveryProgress(session);

        return SessionLinkingResponse.builder()
                .sessionId(session.getId())
                .postId(request.getPostId())
                .badgesEarned(replay ? List.of() : badgesEarned)
                .xpAwarded(replay ? 0 : finalXpToAward)
                .totalXpForRecipe((int) Math.round((session.getBaseXpAwarded() != null ? session.getBaseXpAwarded() : 0) + finalXpToAward))
                .creatorBonusAwarded(!replay && creatorBonusQueued)
                .build();
    }

    private PostLinkInfo validateLinkPost(String userId, String sessionId, String postId) {
        PostLinkInfo postData = helper.validateAndGetPost(postId, userId);
        if (!Objects.equals(postData.getPostId(), postId)
                || !Objects.equals(postData.getUserId(), userId)
                || !Objects.equals(postData.getSessionId(), sessionId)
                || Boolean.FALSE.equals(postData.getManualCookingPost())
                || !("RECENT_COOK".equals(postData.getPostType()) || "RECIPE_REVIEW".equals(postData.getPostType()))
                || (postData.getManualCookingPost() == null && !"RECIPE_REVIEW".equals(postData.getPostType()))) {
            throw new AppException(ErrorCode.DO_NOT_HAVE_PERMISSION);
        }
        return postData;
    }

    public CookCreditResponse getCookCredit(String userId, String sessionId, String postId) {
        if (userId == null || userId.isBlank() || postId == null || postId.isBlank()) {
            throw new AppException(ErrorCode.DO_NOT_HAVE_PERMISSION);
        }
        CookingSession session = sessionRepository.findById(sessionId)
                .orElseThrow(() -> new AppException(ErrorCode.SESSION_NOT_FOUND));
        if (!Objects.equals(session.getUserId(), userId)) throw new AppException(ErrorCode.DO_NOT_HAVE_PERMISSION);
        if (session.getStatus() != SessionStatus.POSTED) throw new AppException(ErrorCode.INVALID_ACTION);
        if (!Objects.equals(session.getPostId(), postId)) throw new AppException(ErrorCode.SESSION_ALREADY_LINKED);
        validateLinkPost(userId, sessionId, postId);
        var credits = profileProvider.readCookingCredits(userId, sessionId);
        return new CookCreditResponse(sessionId, postId, new CookCreditResponse.Cook(
                creditState(credits.completion(), session.isCompletionRewardV2()),
                creditState(credits.link(), session.isLinkRewardV2())));
    }

    private CookCreditResponse.Credit creditState(
            com.chefkix.identity.api.dto.CookingCreditSnapshot.Credit credit, boolean tracked) {
        String state = credit.recorded() ? "RECORDED" : tracked ? "UNCONFIRMED" : "LEGACY_UNKNOWN";
        return new CookCreditResponse.Credit(state, credit.recorded() ? credit.creditedXp() : null);
    }

    public CurrentSessionResponse getCurrentSession() {
        String userId = SecurityContextHolder.getContext().getAuthentication().getName();
        Optional<CookingSession> sessionOpt = sessionRepository
                .findFirstByUserIdAndStatusIn(userId, List.of(SessionStatus.IN_PROGRESS, SessionStatus.PAUSED));

        if (sessionOpt.isEmpty()) return null;

        CookingSession session = sessionOpt.get();
        Recipe recipe = recipeRepository.findById(session.getRecipeId())
                .orElseThrow(() -> new AppException(ErrorCode.RECIPE_NOT_FOUND));

        helper.calculateRemainingTime(session);
        return helper.mapToCurrentSessionResponse(session, recipe);
    }

    public CurrentSessionResponse getBySessionId(String sessionId, String userId) {
        CookingSession session = sessionRepository.findById(sessionId)
                .orElseThrow(() -> new AppException(ErrorCode.SESSION_NOT_FOUND));

        if (!session.getUserId().equals(userId)) throw new AppException(ErrorCode.UNAUTHORIZED);

        Recipe recipe = recipeRepository.findById(session.getRecipeId())
                .orElseThrow(() -> new AppException(ErrorCode.RECIPE_NOT_FOUND));
        helper.calculateRemainingTime(session);
        return helper.mapToCurrentSessionResponse(session, recipe);
    }

    public Page<SessionHistoryResponse.SessionItemDto> getSessionHistory(String userId, SessionHistoryQuery dto, Pageable pageable) {
        return sessionRepository.findSessionHistory(userId, dto, pageable)
                .map(sessionMapper::toSessionItemDto);
    }

    public List<SessionHistoryResponse.SessionItemDto> getPendingSessions(String userId) {
        return sessionRepository
                .findTop20ByUserIdAndStatusAndPostIdIsNullOrderByCompletedAtDesc(userId, SessionStatus.COMPLETED)
                .stream()
                .map(sessionMapper::toSessionItemDto)
                .toList();
    }

    @Transactional
    public int markLinkedPostDeleted(String postId) {
        if (postId == null || postId.isBlank()) {
            return 0;
        }

        List<CookingSession> linkedSessions = sessionRepository.findAllByPostIdAndStatus(postId, SessionStatus.POSTED);
        if (linkedSessions.isEmpty()) {
            return 0;
        }

        LocalDateTime deletedAt = utcNow();
        linkedSessions.forEach(session -> {
            if (session.isLinkDeliveryPending()) {
                log.warn("Post deleted before link reward recovery for session {}", session.getId());
                session.setLinkDeliveryPending(false);
            }
            session.setStatus(SessionStatus.POST_DELETED);
            session.setPostDeletedAt(deletedAt);
            session.setPostId(null);
        });
        sessionRepository.saveAll(linkedSessions);
        log.info("Marked {} cooking sessions as POST_DELETED for removed post {}", linkedSessions.size(), postId);
        return linkedSessions.size();
    }

    public SessionNavigateResponse getSessionCurrentStep(String sessionId, SessionNavigateRequest request) {
        String userId = SecurityContextHolder.getContext().getAuthentication().getName();
        CookingSession session = sessionRepository.findById(sessionId)
                .orElseThrow(() -> new AppException(ErrorCode.SESSION_NOT_FOUND));

        if (!session.getUserId().equals(userId)) throw new AppException(ErrorCode.DO_NOT_HAVE_PERMISSION);

        Recipe recipe = recipeRepository.findById(session.getRecipeId())
                .orElseThrow(() -> new AppException(ErrorCode.RECIPE_NOT_FOUND));

        int totalSteps = recipe.getSteps().size();
        int currentDbStep = session.getCurrentStep();
        int newStep = currentDbStep;

        switch (request.getAction().toLowerCase()) {
            case "next" -> newStep = (currentDbStep < totalSteps) ? currentDbStep + 1 : currentDbStep;
            case "previous" -> newStep = (currentDbStep > 1) ? currentDbStep - 1 : currentDbStep;
            case "goto" -> {
                Integer target = request.getTargetStep();
                if (target == null || target < 1 || target > totalSteps) throw new AppException(ErrorCode.INVALID_TARGET_STEP);
                newStep = target;
            }
            default -> throw new AppException(ErrorCode.INVALID_NAVIGATION_ACTION);
        }

        if (newStep != currentDbStep) {
            session.setCurrentStep(newStep);
            sessionRepository.save(session);
        }

        helper.calculateRemainingTime(session);
        return SessionNavigateResponse.builder()
                .sessionId(session.getId())
                .currentStep(newStep)
                .previousStep((newStep == 1) ? 1 : newStep - 1)
                .activeTimers(session.getActiveTimers())
                .build();
    }

    @Transactional
    public SessionPauseResponse pauseSession(String sessionId) {
        String userId = SecurityContextHolder.getContext().getAuthentication().getName();
        CookingSession session = sessionRepository.findById(sessionId)
                .orElseThrow(() -> new AppException(ErrorCode.SESSION_NOT_FOUND));

        if (!session.getUserId().equals(userId)) throw new AppException(ErrorCode.DO_NOT_HAVE_PERMISSION);
        if (session.getActiveTimers() != null && !session.getActiveTimers().isEmpty()) {
            throw new AppException(ErrorCode.CANNOT_PAUSE_WITH_ACTIVE_TIMERS);
        }
        if (session.getStatus() != SessionStatus.IN_PROGRESS) throw new AppException(ErrorCode.INVALID_ACTION);

        LocalDateTime now = utcNow();
        LocalDateTime deadline = now.plusHours(3);

        session.setStatus(SessionStatus.PAUSED);
        session.setPausedAt(now);
        session.setResumeDeadline(deadline);
        sessionRepository.save(session);
        removeActiveCookingPresence(userId);

        return SessionPauseResponse.builder()
                .sessionId(session.getId())
                .status(SessionStatus.PAUSED)
                .pauseAt(session.getPausedAt())
                .resumeDeadline(deadline)
                .build();
    }

    @Transactional
    public SessionResumeResponse resumeSession(String sessionId) {
        String userId = SecurityContextHolder.getContext().getAuthentication().getName();
        CookingSession session = sessionRepository.findById(sessionId)
                .orElseThrow(() -> new AppException(ErrorCode.SESSION_NOT_FOUND));

        if (!session.getUserId().equals(userId)) throw new AppException(ErrorCode.DO_NOT_HAVE_PERMISSION);

        if (session.getStatus() != SessionStatus.PAUSED) {
            throw new AppException(ErrorCode.INVALID_ACTION);
        }

        if (session.getResumeDeadline() != null && utcNow().isAfter(session.getResumeDeadline())) {
            throw new AppException(ErrorCode.SESSION_EXPIRED);
        }

        session.setStatus(SessionStatus.IN_PROGRESS);
        session.setPausedAt(null);
        session.setResumeDeadline(null);
        sessionRepository.save(session);

        Recipe recipe = recipeRepository.findById(session.getRecipeId()).orElse(null);
        setActiveCookingPresence(userId, session, recipe);

        return SessionResumeResponse.builder()
                .sessionId(session.getId())
                .status(SessionStatus.IN_PROGRESS)
                .resumeAt(utcNow())
                .build();
    }

    /**
     */
    @Transactional
    public CompleteStepResponse completeStep(String sessionId, CompleteStepRequest request) {
        String userId = SecurityContextHolder.getContext().getAuthentication().getName();
        
        CookingSession session = sessionRepository.findById(sessionId)
                .orElseThrow(() -> new AppException(ErrorCode.SESSION_NOT_FOUND));

        if (!session.getUserId().equals(userId)) {
            throw new AppException(ErrorCode.DO_NOT_HAVE_PERMISSION);
        }

        if (session.getStatus() != SessionStatus.IN_PROGRESS) {
            throw new AppException(ErrorCode.INVALID_ACTION);
        }

        Recipe recipe = recipeRepository.findById(session.getRecipeId())
                .orElseThrow(() -> new AppException(ErrorCode.RECIPE_NOT_FOUND));

        int totalSteps = recipe.getSteps().size();
        int stepNumber = request.getStepNumber();

        if (stepNumber < 1 || stepNumber > totalSteps) {
            throw new AppException(ErrorCode.INVALID_TARGET_STEP);
        }

        if (session.getCompletedSteps() == null) {
            session.setCompletedSteps(new ArrayList<>());
        }

        boolean alreadyCompleted = session.getCompletedSteps().contains(stepNumber);
        boolean timerStopped = session.getActiveTimers() != null
                && session.getActiveTimers().removeIf(timer -> timer.getStepNumber() == stepNumber);
        
        if (!alreadyCompleted) {
            session.getCompletedSteps().add(stepNumber);
        }
        if (!alreadyCompleted || timerStopped) {
            sessionRepository.save(session);
        }
        if (!alreadyCompleted) {
            log.info("Step {} completed for session {} by user {}", stepNumber, sessionId, userId);
        }

        boolean allStepsComplete = session.getCompletedSteps().size() == totalSteps;

        return CompleteStepResponse.builder()
                .sessionId(sessionId)
                .completedStep(stepNumber)
                .completedSteps(session.getCompletedSteps())
                .totalSteps(totalSteps)
                .allStepsComplete(allStepsComplete)
                .alreadyCompleted(alreadyCompleted)
                .build();
    }

    /**
     */
    @Transactional
    public SessionAbandonResponse abandonActiveSession() {
        String userId = SecurityContextHolder.getContext().getAuthentication().getName();
        Optional<CookingSession> sessionOpt = sessionRepository
                .findFirstByUserIdAndStatusIn(userId, List.of(SessionStatus.IN_PROGRESS, SessionStatus.PAUSED));

        if (sessionOpt.isEmpty()) {
            return SessionAbandonResponse.builder()
                    .sessionId(null)
                    .status("none")
                    .abandonedAt(null)
                    .abandoned(false)
                    .build();
        }

        return abandonSession(sessionOpt.get().getId());
    }

    /**
     */
    @Transactional
    public SessionAbandonResponse abandonSession(String sessionId) {
        String userId = SecurityContextHolder.getContext().getAuthentication().getName();
        
        CookingSession session = sessionRepository.findById(sessionId)
                .orElseThrow(() -> new AppException(ErrorCode.SESSION_NOT_FOUND));

        if (!session.getUserId().equals(userId)) {
            throw new AppException(ErrorCode.DO_NOT_HAVE_PERMISSION);
        }

        if (session.getStatus() == SessionStatus.COMPLETING) throw new AppException(ErrorCode.INVALID_ACTION);
        if (session.getStatus() == SessionStatus.COMPLETED || session.getStatus().hasClaimedPostXp()) {
            throw new AppException(ErrorCode.SESSION_COMPLETED);
        }
        if (session.getStatus() == SessionStatus.ABANDONED) {
            return SessionAbandonResponse.builder()
                    .sessionId(sessionId)
                    .status(SessionStatus.ABANDONED.getValue())
                    .abandonedAt(utcNow())
                    .abandoned(true)
                    .build();
        }

        LocalDateTime now = utcNow();
        session.setStatus(SessionStatus.ABANDONED);
        session.setRecoveryDecision(null);
        session.setAbandonedAt(now);
        sessionRepository.save(session);
        removeActiveCookingPresence(userId);

        log.info("Session {} abandoned by user {}", sessionId, userId);

        return SessionAbandonResponse.builder()
                .sessionId(sessionId)
                .status(SessionStatus.ABANDONED.getValue())
                .abandonedAt(now)
                .abandoned(true)
                .build();
    }

    public CookingSession getSessionById(String sessionId) {
        return sessionRepository.findById(sessionId).orElse(null);
    }


    /**
     */
    public FriendCookingActivityResponse getFriendsActiveCooking() {
        String userId = SecurityContextHolder.getContext().getAuthentication().getName();

        List<String> followingIds = profileProvider.getFollowingIds(userId);
        if (followingIds == null || followingIds.isEmpty()) {
            return FriendCookingActivityResponse.builder()
                    .friends(List.of())
                    .totalActive(0)
                    .build();
        }

        List<ActiveCookingPresence> activePresences = activeCookingRepository.getActiveForUsers(followingIds);
        List<String> recipeIds = activePresences.stream()
                .map(ActiveCookingPresence::getRecipeId)
                .filter(Objects::nonNull)
                .distinct()
                .toList();
        var publicRecipeIds = new HashSet<String>();
        // Cached presence can outlive a visibility change or a previous release.
        if (!recipeIds.isEmpty()) {
            recipeRepository.findAllById(recipeIds).forEach(recipe -> {
                if (isPublicCookingRecipe(recipe)) publicRecipeIds.add(recipe.getId());
            });
        }

        List<FriendCookingActivityResponse.ActiveFriend> friends = activePresences.stream()
                .filter(p -> publicRecipeIds.contains(p.getRecipeId()))
                .map(p -> FriendCookingActivityResponse.ActiveFriend.builder()
                        .userId(p.getUserId())
                        .username(p.getUsername())
                        .displayName(p.getDisplayName())
                        .avatarUrl(p.getAvatarUrl())
                        .recipeId(p.getRecipeId())
                        .recipeTitle(p.getRecipeTitle())
                        .coverImageUrl(p.getCoverImageUrl())
                        .currentStep(p.getCurrentStep())
                        .totalSteps(p.getTotalSteps())
                        .startedAt(p.getStartedAt())
                        .roomCode(p.getRoomCode())
                        .build())
                .toList();

        return FriendCookingActivityResponse.builder()
                .friends(friends)
                .totalActive(friends.size())
                .build();
    }


    /**
     */
    private boolean isPublicCookingRecipe(Recipe recipe) {
        return recipe != null
                && recipe.getStatus() == RecipeStatus.PUBLISHED
                && recipe.getRecipeVisibility() == RecipeVisibility.PUBLIC;
    }

    private void setActiveCookingPresence(String userId, CookingSession session, Recipe recipe) {
        try {
            if (!isPublicCookingRecipe(recipe) || !profileProvider.isShowCookingActivity(userId)) {
                removeActiveCookingPresence(userId);
                return;
            }
            BasicProfileInfo profile = profileProvider.getBasicProfile(userId);
            ActiveCookingPresence presence = ActiveCookingPresence.builder()
                    .userId(userId)
                    .username(profile != null ? profile.getUsername() : null)
                    .displayName(profile != null ? profile.getDisplayName() : null)
                    .avatarUrl(profile != null ? profile.getAvatarUrl() : null)
                    .recipeId(session.getRecipeId())
                    .recipeTitle(session.getRecipeTitle())
                    .coverImageUrl(session.getCoverImageUrl())
                    .currentStep(session.getCurrentStep() != null ? session.getCurrentStep() : 1)
                    .totalSteps(recipe != null && recipe.getSteps() != null ? recipe.getSteps().size() : 0)
                    .startedAt(session.getStartedAt())
                    .roomCode(session.getRoomCode())
                    .build();
            activeCookingRepository.setActive(presence);
        } catch (Exception e) {
            log.warn("Failed to set cooking presence for user {} ({})",
                    userId, e.getClass().getSimpleName());
        }
    }

    /**
     */
    private void removeActiveCookingPresence(String userId) {
        try {
            activeCookingRepository.removeActive(userId);
        } catch (Exception e) {
            log.warn("Failed to remove cooking presence for user {} ({})",
                    userId, e.getClass().getSimpleName());
        }
    }


    /**
     */
    public CookCardDataResponse getCookCardData(String sessionId) {
        String userId = SecurityContextHolder.getContext().getAuthentication().getName();

        CookingSession session = sessionRepository.findById(sessionId)
                .orElseThrow(() -> new AppException(ErrorCode.SESSION_NOT_FOUND));

        if (!session.getUserId().equals(userId)) {
            throw new AppException(ErrorCode.DO_NOT_HAVE_PERMISSION);
        }

        if (session.getStatus() == null || !session.getStatus().countsAsCompletedCook()) {
            throw new AppException(ErrorCode.INVALID_ACTION);
        }

        String difficulty = null;
        Integer totalSteps = null;
        Recipe recipe = recipeRepository.findById(session.getRecipeId()).orElse(null);
        if (recipe != null) {
            difficulty = recipe.getDifficulty() != null ? recipe.getDifficulty().getValue() : null;
            totalSteps = recipe.getSteps() != null ? recipe.getSteps().size() : null;
        }

        String displayName = null;
        String avatarUrl = null;
        try {
            BasicProfileInfo profile = profileProvider.getBasicProfile(userId);
            if (profile != null) {
                displayName = profile.getDisplayName();
                avatarUrl = profile.getAvatarUrl();
            }
        } catch (Exception e) {
            log.warn("Could not fetch profile for cook card: userId={}", userId);
        }

        Long cookingTimeMinutes = null;
        if (session.getStartedAt() != null && session.getCompletedAt() != null) {
            cookingTimeMinutes = java.time.Duration.between(session.getStartedAt(), session.getCompletedAt()).toMinutes();
        }

        int xpEarned = 0;
        if (session.getBaseXpAwarded() != null) {
            xpEarned += session.getBaseXpAwarded().intValue();
        }
        if (session.getRemainingXpAwarded() != null) {
            xpEarned += session.getRemainingXpAwarded().intValue();
        }

        String shareUrl = SHARE_URL_BASE + session.getRecipeId();

        return CookCardDataResponse.builder()
                .sessionId(session.getId())
                .completedAt(session.getCompletedAt())
                .xpEarned(xpEarned)
                .stepsCompleted(session.getCompletedSteps() != null ? session.getCompletedSteps().size() : 0)
                .totalSteps(totalSteps)
                .cookingTimeMinutes(cookingTimeMinutes)
                .rating(session.getRating())
                .recipeId(session.getRecipeId())
                .recipeTitle(session.getRecipeTitle())
                .coverImageUrl(session.getCoverImageUrl())
                .difficulty(difficulty)
                .userId(userId)
                .displayName(displayName)
                .avatarUrl(avatarUrl)
                .shareUrl(shareUrl)
                .build();
    }

    private LocalDateTime utcNow() {
        return LocalDateTime.now(ZoneOffset.UTC);
    }
}
