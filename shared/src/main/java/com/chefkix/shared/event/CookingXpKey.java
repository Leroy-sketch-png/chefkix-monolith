package com.chefkix.shared.event;

public final class CookingXpKey {
    private CookingXpKey() {}

    public static boolean supports(String source, String sessionId) {
        return sessionId != null && !sessionId.isBlank()
                && ("COOKING_SESSION".equals(source) || "LINKING_POST".equals(source)
                    || "CREATOR_BONUS".equals(source));
    }

    public static String of(String source, String userId, String sessionId) {
        return "xp:v2:" + source + ":" + userId + ":" + sessionId;
    }
}
