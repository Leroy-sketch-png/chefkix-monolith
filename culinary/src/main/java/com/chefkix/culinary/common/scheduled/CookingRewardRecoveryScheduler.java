package com.chefkix.culinary.common.scheduled;

import com.chefkix.culinary.features.session.dto.request.SessionLinkingRequest;
import com.chefkix.culinary.features.session.dto.request.CompleteSessionRequest;
import com.chefkix.culinary.common.enums.SessionStatus;
import com.chefkix.culinary.features.session.entity.CookingSession;
import com.chefkix.culinary.features.session.repository.CookingSessionRepository;
import com.chefkix.culinary.features.session.service.CookingSessionService;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;
import java.time.LocalDateTime;
import java.time.ZoneOffset;

@Component
@Slf4j
@RequiredArgsConstructor
public class CookingRewardRecoveryScheduler {
    private final CookingSessionRepository sessions;
    private final CookingSessionService cooking;

    @Scheduled(fixedDelay = 60000)
    public void recover() {
        for (CookingSession session : sessions.findTop100ByStatusAndCompletionClaimedAtBeforeOrderByCompletionClaimedAtAsc(
                SessionStatus.COMPLETING, LocalDateTime.now(ZoneOffset.UTC).minusMinutes(2))) {
            try {
                CompleteSessionRequest request = new CompleteSessionRequest();
                request.setRating(session.getRating());
                request.setNotes(session.getNotes());
                cooking.completeSession(session.getUserId(), session.getId(), request);
            } catch (RuntimeException e) {
                log.warn("Completion claim recovery failed for session {} ({})", session.getId(), e.getClass().getSimpleName());
            }
        }
        for (CookingSession session : sessions.findTop100ByCompletionDeliveryPendingTrueOrderByCompletedAtAsc()) {
            try {
                cooking.completeSession(session.getUserId(), session.getId(), null);
            } catch (RuntimeException e) {
                log.warn("Completion reward recovery failed for session {} ({})", session.getId(), e.getClass().getSimpleName());
            }
        }
        for (CookingSession session : sessions.findTop100ByLinkDeliveryPendingTrueOrderByLinkedAtAsc()) {
            try {
                SessionLinkingRequest request = new SessionLinkingRequest();
                request.setPostId(session.getPostId());
                cooking.linkSession(session.getUserId(), session.getId(), request);
            } catch (RuntimeException e) {
                log.warn("Link reward recovery failed for session {} ({})", session.getId(), e.getClass().getSimpleName());
            }
        }
    }
}
