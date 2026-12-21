package com.chefkix.culinary.features.session.service;

import com.chefkix.culinary.common.enums.SessionStatus;
import com.chefkix.culinary.common.helper.RecipeHelper;
import com.chefkix.culinary.features.session.entity.CookingSession;
import com.chefkix.culinary.features.session.repository.CookingSessionRepository;
import com.chefkix.identity.api.ProfileProvider;
import com.chefkix.identity.api.dto.CookingCreditSnapshot;
import com.chefkix.shared.exception.AppException;
import com.chefkix.shared.exception.ErrorCode;
import com.chefkix.social.api.dto.PostLinkInfo;
import java.util.Optional;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.Mockito.*;

@ExtendWith(MockitoExtension.class)
class CookCreditReadbackTest {
    @Mock CookingSessionRepository sessions;
    @Mock RecipeHelper helper;
    @Mock ProfileProvider profiles;
    @InjectMocks CookingSessionService service;

    private static final String SESSION = "012345678901234567890123";
    private static final String POST = "123456789012345678901234";

    private void session(boolean completionTracked, boolean linkTracked) {
        when(sessions.findById(SESSION)).thenReturn(Optional.of(CookingSession.builder()
                .id(SESSION).userId("cook").postId(POST).status(SessionStatus.POSTED)
                .completionRewardV2(completionTracked).linkRewardV2(linkTracked).build()));
    }

    private PostLinkInfo post(boolean manual) {
        return PostLinkInfo.builder().postId(POST).sessionId(SESSION).userId("cook")
                .postType("RECENT_COOK").manualCookingPost(manual).build();
    }

    @Test
    void returnsOnlyPersistedCookCreditsAndSeparatesUnconfirmedFromLegacy() {
        session(false, true);
        when(helper.validateAndGetPost(POST, "cook")).thenReturn(post(true));
        when(profiles.readCookingCredits("cook", SESSION)).thenReturn(new CookingCreditSnapshot(
                new CookingCreditSnapshot.Credit(true, null), new CookingCreditSnapshot.Credit(false, null)));
        var result = service.getCookCredit("cook", SESSION, POST);
        assertThat(result.sessionId()).isEqualTo(SESSION);
        assertThat(result.postId()).isEqualTo(POST);
        assertThat(result.cook().completion().state()).isEqualTo("RECORDED");
        assertThat(result.cook().completion().creditedXp()).isNull();
        assertThat(result.cook().link().state()).isEqualTo("UNCONFIRMED");
        verifyNoMoreInteractions(profiles);
    }

    @Test
    void rejectsOtherOwnerWrongPostAndAutomaticPostBeforeReadingProfile() {
        session(true, true);
        assertError(ErrorCode.DO_NOT_HAVE_PERMISSION, () -> service.getCookCredit("other", SESSION, POST));
        assertError(ErrorCode.SESSION_ALREADY_LINKED, () -> service.getCookCredit("cook", SESSION, "different"));
        when(helper.validateAndGetPost(POST, "cook")).thenReturn(post(false));
        assertError(ErrorCode.DO_NOT_HAVE_PERMISSION, () -> service.getCookCredit("cook", SESSION, POST));
        verifyNoInteractions(profiles);
    }

    private void assertError(ErrorCode code, Runnable action) {
        assertThatThrownBy(action::run).isInstanceOfSatisfying(AppException.class,
                e -> assertThat(e.getErrorCode()).isEqualTo(code));
    }
}
