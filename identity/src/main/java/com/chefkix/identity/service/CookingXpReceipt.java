package com.chefkix.identity.service;

import com.chefkix.identity.entity.UserProfile;
import com.chefkix.identity.entity.CookingCreditAmount;
import com.chefkix.identity.api.dto.CookingCreditSnapshot;
import com.chefkix.shared.event.CookingXpKey;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.Set;

public final class CookingXpReceipt {
  private CookingXpReceipt() {}

  // The receipt and XP are persisted by the same optimistic profile save.
  public static boolean mark(UserProfile profile, String source, String sessionId) {
    Set<String> receipts = profile.getCookingXpReceipts();
    if (receipts == null) {
      receipts = new HashSet<>();
      profile.setCookingXpReceipts(receipts);
    }
    return receipts.add(CookingXpKey.of(source, profile.getUserId(), sessionId));
  }

  // Amount and receipt are saved with the XP in the same versioned profile document.
  public static boolean markCookCredit(UserProfile profile, String source, String sessionId, double amount) {
    if (!mark(profile, source, sessionId)) return false;
    if (Double.isFinite(amount) && amount >= 0) {
      if (profile.getCookingCreditAmounts() == null) profile.setCookingCreditAmounts(new ArrayList<>());
      profile.getCookingCreditAmounts().add(new CookingCreditAmount(source, sessionId, amount));
    }
    return true;
  }

  public static CookingCreditSnapshot.Credit readCookCredit(UserProfile profile, String source, String sessionId) {
    boolean recorded = profile.getCookingXpReceipts() != null
        && profile.getCookingXpReceipts().contains(CookingXpKey.of(source, profile.getUserId(), sessionId));
    Double amount = !recorded || profile.getCookingCreditAmounts() == null ? null
        : profile.getCookingCreditAmounts().stream()
            .filter(c -> source.equals(c.source()) && sessionId.equals(c.sessionId()))
            .map(CookingCreditAmount::amount).findFirst().orElse(null);
    return new CookingCreditSnapshot.Credit(recorded, amount);
  }
}
