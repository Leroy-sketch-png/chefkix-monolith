package com.chefkix.culinary.common.enums;

import com.fasterxml.jackson.annotation.JsonCreator;
import com.fasterxml.jackson.annotation.JsonValue;

/**
 *
 */
public enum QualityTier {
    FOOLPROOF("Foolproof"),
    GOOD("Good"),
    NEEDS_WORK("Needs Work"),
    DRAFT_QUALITY("Draft Quality");

    private final String value;

    QualityTier(String value) {
        this.value = value;
    }

    @JsonValue
    public String getValue() {
        return value;
    }

    @JsonCreator
    public static QualityTier fromValue(String value) {
        if (value == null) return null;
        for (QualityTier tier : QualityTier.values()) {
            if (tier.value.equalsIgnoreCase(value) || tier.name().equalsIgnoreCase(value)) {
                return tier;
            }
        }
        return null;
    }

    // Mirrors the scoring service's _compute_tier; legacy missing scores could deserialize as zero.
    public boolean matchesScore(Integer score) {
        if (score == null || score < 0 || score > 100) return false;
        return this == (score >= 85 ? FOOLPROOF : score >= 65 ? GOOD : score >= 40 ? NEEDS_WORK : DRAFT_QUALITY);
    }
}
