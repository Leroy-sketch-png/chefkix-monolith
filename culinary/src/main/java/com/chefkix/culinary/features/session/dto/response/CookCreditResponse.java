package com.chefkix.culinary.features.session.dto.response;

public record CookCreditResponse(String sessionId, String postId, Cook cook) {
    public record Cook(Credit completion, Credit link) {}
    public record Credit(String state, Double creditedXp) {}
}
