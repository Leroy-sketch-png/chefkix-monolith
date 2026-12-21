package com.chefkix.identity.service;

import com.chefkix.identity.entity.UserProfile;
import com.chefkix.shared.event.CookingXpKey;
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
}
