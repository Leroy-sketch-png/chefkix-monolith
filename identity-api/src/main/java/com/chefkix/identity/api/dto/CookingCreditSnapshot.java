package com.chefkix.identity.api.dto;

public record CookingCreditSnapshot(Credit completion, Credit link) {
    public record Credit(boolean recorded, Double creditedXp) {}
}
