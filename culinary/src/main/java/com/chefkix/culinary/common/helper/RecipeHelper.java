package com.chefkix.culinary.common.helper;

import com.chefkix.shared.event.XpRewardEvent;
import com.chefkix.culinary.features.session.dto.request.TimerEventRequest;
import com.chefkix.social.api.dto.PostLinkInfo;
import com.chefkix.culinary.features.session.entity.CookingSession;
import com.chefkix.culinary.features.recipe.entity.Recipe;
import com.chefkix.culinary.features.recipe.entity.Step;
import com.chefkix.culinary.common.enums.SessionStatus;
import com.chefkix.culinary.common.enums.TimerEventType;
import com.chefkix.shared.exception.AppException;
import com.chefkix.shared.exception.ErrorCode;
import com.chefkix.culinary.features.session.dto.response.CurrentSessionResponse;
import com.chefkix.culinary.features.session.dto.response.StartSessionResponse;
import com.chefkix.culinary.features.session.repository.CookingSessionRepository;
import com.chefkix.culinary.features.recipe.repository.RecipeRepository;
import com.chefkix.social.api.PostProvider;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.context.annotation.Lazy;
import org.springframework.data.mongodb.core.MongoTemplate;
import org.springframework.data.mongodb.core.query.Criteria;
import org.springframework.data.mongodb.core.query.Query;
import org.springframework.data.mongodb.core.query.Update;
import org.springframework.kafka.core.KafkaTemplate;
import org.springframework.stereotype.Component;

import java.time.LocalDateTime;
import java.time.ZoneOffset;
import java.time.temporal.ChronoUnit;
import java.util.ArrayList;
import java.util.List;
import java.util.Objects;
import java.util.Map;

@Component
@Slf4j
public class RecipeHelper {

    private final RecipeRepository recipeRepository;
    private final CookingSessionRepository sessionRepository;
    private final PostProvider postProvider;
    private final KafkaTemplate<String, Object> kafkaTemplate;
    private final MongoTemplate mongoTemplate;

    public RecipeHelper(
            RecipeRepository recipeRepository,
            CookingSessionRepository sessionRepository,
            @Lazy PostProvider postProvider,
            KafkaTemplate<String, Object> kafkaTemplate,
            MongoTemplate mongoTemplate) {
        this.recipeRepository = recipeRepository;
        this.sessionRepository = sessionRepository;
        this.postProvider = postProvider;
        this.kafkaTemplate = kafkaTemplate;
        this.mongoTemplate = mongoTemplate;
    }


    public void calculateRemainingTime(CookingSession session) {
        if (session.getActiveTimers() == null || session.getActiveTimers().isEmpty()) return;
        LocalDateTime now = utcNow();

        for (CookingSession.ActiveTimer timer : session.getActiveTimers()) {
            long elapsedSeconds = ChronoUnit.SECONDS.between(timer.getStartedAt(), now);
            int remaining = (int) (timer.getTotalSeconds() - elapsedSeconds);
            timer.setRemainingSeconds(Math.max(0, remaining));
        }
    }

    public void validateAntiCheat(CookingSession session, Recipe recipe) {
        long actualSeconds = ChronoUnit.SECONDS.between(session.getStartedAt(), utcNow());
        long minSeconds = (long) (recipe.getCookTimeMinutes() * 60 * 0.5);

        if (actualSeconds < minSeconds) {
            session.setFlagged(true);
            session.setFlagReason("Cooked too fast: " + actualSeconds + "s (min: " + minSeconds + "s)");
            log.warn("Anti-cheat: User {} flagged for fast cooking session {}", session.getUserId(), session.getId());
        }
    }

    public double calculateMasteryMultiplier(String userId, String recipeId) {
        long completedCount = sessionRepository.countByUserIdAndRecipeIdAndStatus(userId, recipeId, SessionStatus.COMPLETED);
        long postedCount = sessionRepository.countByUserIdAndRecipeIdAndStatus(userId, recipeId, SessionStatus.POSTED);
        long deletedPostedCount = sessionRepository.countByUserIdAndRecipeIdAndStatus(userId, recipeId, SessionStatus.POST_DELETED);
        long cookCount = completedCount + postedCount + deletedPostedCount;
        double mult;
        if (cookCount == 0) mult = 1.0;
        else if (cookCount == 1) mult = 0.5;
        else if (cookCount == 2) mult = 0.25;
        else mult = 0.0;
        
        return mult;
    }

    public int calculateFinalXpForLinking(CookingSession session, PostLinkInfo postData) {
        int photoCount = postData.getPhotoCount();
        double photoMult = (photoCount >= 2) ? 1.0 : 0.5;

        long daysSinceCompletion = ChronoUnit.DAYS.between(session.getCompletedAt(), utcNow());
        double decayMult;
        if (daysSinceCompletion <= 7) decayMult = 1.0;
        else if (daysSinceCompletion <= 14) decayMult = 0.5;
        else decayMult = 0.0;

        double pendingXpBase = (session.getPendingXp() != null) ? session.getPendingXp() : 0;
        int finalXp = (int) Math.round(pendingXpBase * photoMult * decayMult);
        
        return finalXp;
    }


    public void handleTimerStart(CookingSession session, Recipe recipe, int stepNumber, LocalDateTime now) {
        if (session.getActiveTimers() == null) {
            session.setActiveTimers(new ArrayList<>());
        }

        int duration = recipe.getSteps().stream()
                .filter(s -> s.getStepNumber() == stepNumber)
                .findFirst()
                .map(Step::getTimerSeconds)
                .orElse(0);

        if (duration > 0) {
            boolean alreadyRunning = session.getActiveTimers().stream()
                    .anyMatch(t -> t.getStepNumber() == stepNumber);

            if (!alreadyRunning) {
                CookingSession.ActiveTimer newTimer = CookingSession.ActiveTimer.builder()
                        .stepNumber(stepNumber)
                        .totalSeconds(duration)
                        .startedAt(now)
                        .remainingSeconds(duration)
                        .build();
                session.getActiveTimers().add(newTimer);
            }
        }
    }

    public void handleTimerStop(CookingSession session, int stepNumber) {
        if (session.getActiveTimers() == null) {
            session.setActiveTimers(new ArrayList<>());
        }
        if (session.getCompletedSteps() == null) {
            session.setCompletedSteps(new ArrayList<>());
        }

        session.getActiveTimers().removeIf(t -> t.getStepNumber() == stepNumber);
        if (!session.getCompletedSteps().contains(stepNumber)) {
            session.getCompletedSteps().add(stepNumber);
        }

        Recipe recipe = recipeRepository.findById(session.getRecipeId())
                .orElseThrow(() -> new AppException(ErrorCode.RECIPE_NOT_FOUND));

        if (stepNumber < 1 || stepNumber > recipe.getSteps().size()) {
            throw new AppException(ErrorCode.INVALID_ACTION, "Invalid step number");
        }

        // Timer completion is an observation, not navigation. The cook may be
        // reviewing a substitution or another step when the timer expires;
        // only the explicit step-navigation command may change currentStep.
    }

    public TimerEventType validateAndParseTimerEvent(String userId, CookingSession session, TimerEventRequest request) {
        if (!session.getUserId().equals(userId)) {
            throw new AppException(ErrorCode.UNAUTHORIZED);
        }
        try {
            return TimerEventType.valueOf(request.getEvent().toString());
        } catch (IllegalArgumentException e) {
            throw new AppException(ErrorCode.INVALID_ACTION, "Event must be: start, complete, or skip");
        }
    }


    public CookingSession validateSessionForLinking(String sessionId, String userId, String postId) {
        CookingSession session = sessionRepository.findById(sessionId)
                .orElseThrow(() -> new AppException(ErrorCode.SESSION_NOT_FOUND));

        if (!session.getUserId().equals(userId)) throw new AppException(ErrorCode.DO_NOT_HAVE_PERMISSION);
        if (session.getStatus() == SessionStatus.POSTED && Objects.equals(session.getPostId(), postId)) return session;
        if (session.getStatus().hasClaimedPostXp()) throw new AppException(ErrorCode.SESSION_ALREADY_LINKED);
        if (session.getStatus() != SessionStatus.COMPLETED) throw new AppException(ErrorCode.INVALID_ACTION, "Session must be COMPLETED");

        return session;
    }

    public PostLinkInfo validateAndGetPost(String postId, String userId) {
        try {
            PostLinkInfo postData = postProvider.getPostLinking(postId);
            if (postData == null) throw new AppException(ErrorCode.POST_NOT_FOUND);

            if (!postData.getUserId().equals(userId)) {
                throw new AppException(ErrorCode.DO_NOT_HAVE_PERMISSION, "You can only link your own posts.");
            }
            return postData;
        } catch (AppException e) {
throw e;
        } catch (Exception e) {
            log.error("Post Service Error ({})", e.getClass().getSimpleName());
            throw new AppException(ErrorCode.POST_SERVICE_ERROR);
        }
    }


    public void updateRecipeStats(String recipeId, int cookCountInc, int xpEarnedInc) {
        Query query = Query.query(Criteria.where("_id").is(recipeId));
        Update update = new Update()
                .inc("cookCount", cookCountInc)
                .inc("creatorXpEarned", xpEarnedInc)
            .set("lastCookedAt", utcNow());
        mongoTemplate.updateFirst(query, update, Recipe.class);
    }

    public void updateSessionRecipeStatsOnce(String recipeId, String sessionId, boolean link, int xp) {
        String receiptField = link ? "linkRewardSessionIds" : "completedCookSessionIds";
        Query query = Query.query(Criteria.where("_id").is(recipeId).and(receiptField).ne(sessionId));
        Update update = new Update().addToSet(receiptField, sessionId)
                .inc("cookCount", link ? 0 : 1).inc("creatorXpEarned", link ? xp : 0)
                .set("lastCookedAt", utcNow());
        mongoTemplate.updateFirst(query, update, Recipe.class);
    }

    public void sendXpEvent(String userId, double amount, String source, String sessionId, String desc) {
        sendXpEventFull(userId, amount, source, sessionId, desc, null, false);
    }

    public void sendXpEventWithBadges(String userId, double amount, String source, String sessionId, String desc, List<String> badges) {
        sendXpEventFull(userId, amount, source, sessionId, desc, badges, false);
    }

    public void sendXpEventWithBadges(
            String userId,
            double amount,
            String source,
            String sessionId,
            String desc,
            List<String> badges,
            String recipeId) {
        sendXpEventFull(userId, amount, source, sessionId, desc, badges, false, recipeId);
    }
    
    public void sendXpEventWithChallenge(String userId, double amount, String source, String sessionId, String desc, boolean challengeCompleted) {
        sendXpEventWithChallenge(userId, amount, source, sessionId, desc, challengeCompleted, null);
    }

    public void sendXpEventWithChallenge(String userId, double amount, String source, String sessionId, String desc, boolean challengeCompleted, String recipeId) {
        sendXpEventFull(userId, amount, source, sessionId, desc, null, challengeCompleted, recipeId);
    }

    public void sendXpEventFull(String userId, double amount, String source, String sessionId, String desc, 
                                List<String> badges, boolean challengeCompleted) {
        sendXpEventFull(userId, amount, source, sessionId, desc, badges, challengeCompleted, null);
    }

    public void sendXpEventFull(String userId, double amount, String source, String sessionId, String desc, 
                                List<String> badges, boolean challengeCompleted, String recipeId) {
        if (amount <= 0 && (badges == null || badges.isEmpty()) && !challengeCompleted) return;
        XpRewardEvent xpEvent = XpRewardEvent.builder()
                .userId(userId)
                .amount(amount)
                .source(source)
                .sessionId(sessionId)
                .description(desc)
                .recipeId(recipeId)
                .badges(badges)
                .challengeCompleted(challengeCompleted)
                .build();
        if ("COOKING_SESSION".equals(source) || "LINKING_POST".equals(source)) {
            xpEvent.setEventId(com.chefkix.shared.event.CookingXpKey.of(source, userId, sessionId));
        }
        if ("COOKING_SESSION".equals(source) || "LINKING_POST".equals(source)) {
            kafkaTemplate.send("xp-delivery", xpEvent).join();
        } else {
            kafkaTemplate.send("xp-delivery", xpEvent);
        }
        log.info("Sent XP event: userId={}, amount={}, source={}, badges={}, challengeCompleted={}", 
                userId, amount, source, badges, challengeCompleted);
    }

    public void sendBadgeEvent(String userId, List<String> badges, String sessionId, String recipeId) {
        log.warn("sendBadgeEvent called but badges should be sent with XP event. userId={}, badges={}", userId, badges);
    }

    public boolean processCreatorBonus(Recipe recipe, String cookerId, String sessionId) {
        if (recipe.getUserId().equals(cookerId)) return false;

        int bonusAmount = (int) (recipe.getXpReward() * 0.04);
        if (bonusAmount > 0) {
            XpRewardEvent xpEvent = XpRewardEvent.builder()
                    .userId(recipe.getUserId())
                    .amount(bonusAmount)
                    .recipeId(recipe.getId())
                    .sessionId(sessionId)
                    .source("CREATOR_BONUS")
                    .description("Bonus from others cooking: " + recipe.getTitle())
                    .build();
            xpEvent.setEventId(com.chefkix.shared.event.CookingXpKey.of("CREATOR_BONUS", recipe.getUserId(), sessionId));
            kafkaTemplate.send("xp-delivery", xpEvent).join();
            return true;
        }
        return false;
    }

    /**
     */
    public void incrementRecipeStats(String recipeId, Map<String, Number> statsIncrements) {
        if (statsIncrements == null || statsIncrements.isEmpty()) {
            return;
        }

        Query query = Query.query(Criteria.where("_id").is(recipeId));
        Update update = new Update();

        statsIncrements.forEach(update::inc);

        mongoTemplate.updateFirst(query, update, "recipes");
    }


    public StartSessionResponse mapToStartResponse(CookingSession session, Recipe recipe) {
        return StartSessionResponse.builder()
                .sessionId(session.getId())
                .recipeId(session.getRecipeId())
                .startedAt(session.getStartedAt())
                .status(session.getStatus().name().toLowerCase())
                .currentStep(session.getCurrentStep())
                .totalSteps(recipe != null && recipe.getSteps() != null ? recipe.getSteps().size() : 0)
                .activeTimers(session.getActiveTimers() != null ? new ArrayList<>(session.getActiveTimers()) : new ArrayList<>())
                .recipe(recipe != null ? StartSessionResponse.RecipeInfo.builder()
                        .id(recipe.getId())
                        .title(recipe.getTitle())
                        .xpReward(recipe.getXpReward())
                        .cookTimeMinutes(recipe.getCookTimeMinutes())
                        .build() : null)
                .build();
    }

    public CurrentSessionResponse mapToCurrentSessionResponse(CookingSession session, Recipe recipe) {
        if (recipe == null) return null;
        
        CurrentSessionResponse.SessionRecipeInfo recipeDto = CurrentSessionResponse.SessionRecipeInfo.builder()
                .id(recipe.getId())
                .title(recipe.getTitle())
                .totalSteps(recipe.getSteps() != null ? recipe.getSteps().size() : 0)
                .xpReward(recipe.getXpReward())
                .coverImageUrl(recipe.getCoverImageUrl())
                .build();

        Integer daysRemaining = null;
        if (session.getPostDeadline() != null) {
            long days = java.time.temporal.ChronoUnit.DAYS.between(
                utcNow(), 
                session.getPostDeadline()
            );
            daysRemaining = (int) Math.max(0, days);
        }

        return CurrentSessionResponse.builder()
                .sessionId(session.getId())
                .recipeId(session.getRecipeId())
                .startedAt(session.getStartedAt())
                .completedAt(session.getCompletedAt())
                .status(session.getStatus())
                .currentStep(session.getCurrentStep())
                .completedSteps(session.getCompletedSteps())
                .activeTimers(session.getActiveTimers())
                .recipe(recipeDto)
                .baseXpAwarded(session.getBaseXpAwarded() != null ? session.getBaseXpAwarded().intValue() : null)
                .pendingXp(session.getPendingXp() != null ? session.getPendingXp().intValue() : null)
                .remainingXpAwarded(session.getRemainingXpAwarded() != null ? session.getRemainingXpAwarded().intValue() : null)
                .recoveryRevision(session.getRecoveryRevision())
                .recoveryDecision(session.getRecoveryDecision() != null
                        && (session.getStatus() == com.chefkix.culinary.common.enums.SessionStatus.IN_PROGRESS
                            || session.getStatus() == com.chefkix.culinary.common.enums.SessionStatus.PAUSED)
                        && com.chefkix.culinary.features.session.entity.RecoveryRecipe.from(recipe).revision()
                            .equals(session.getRecoveryDecision().getRecipeRevision()) ? session.getRecoveryDecision() : null)
                .postId(session.getPostId())
                .postDeadline(session.getPostDeadline())
                .daysRemaining(daysRemaining)
                .build();
    }

    private LocalDateTime utcNow() {
        return LocalDateTime.now(ZoneOffset.UTC);
    }
}
