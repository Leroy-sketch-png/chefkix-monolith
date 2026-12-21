package com.chefkix.identity.service;

import com.chefkix.identity.entity.UserProfile;
import org.junit.jupiter.api.Test;

import static org.assertj.core.api.Assertions.assertThat;

class CookingXpReceiptTest {
    @Test
    void recordsActualAmountOnceAndKeepsLegacyAmountsUnknown() {
        var profile = UserProfile.builder().userId("cook").build();
        assertThat(CookingXpReceipt.readCookCredit(profile, "LINKING_POST", "session").recorded()).isFalse();
        assertThat(CookingXpReceipt.markCookCredit(profile, "LINKING_POST", "session", 56)).isTrue();
        assertThat(CookingXpReceipt.markCookCredit(profile, "LINKING_POST", "session", 999)).isFalse();
        assertThat(CookingXpReceipt.readCookCredit(profile, "LINKING_POST", "session").creditedXp()).isEqualTo(56);
        assertThat(CookingXpReceipt.mark(profile, "COOKING_SESSION", "legacy")).isTrue();
        var legacy = CookingXpReceipt.readCookCredit(profile, "COOKING_SESSION", "legacy");
        assertThat(legacy.recorded()).isTrue();
        assertThat(legacy.creditedXp()).isNull();
        assertThat(CookingXpReceipt.readCookCredit(profile, "COOKING_SESSION", "session").recorded()).isFalse();
    }
}
