package com.chefkix.culinary.features.ai.dto.internal;

import com.fasterxml.jackson.annotation.JsonIgnoreProperties;
import com.fasterxml.jackson.annotation.JsonAlias;
import com.fasterxml.jackson.annotation.JsonSetter;
import com.fasterxml.jackson.databind.PropertyNamingStrategies;
import com.fasterxml.jackson.databind.annotation.JsonNaming;
import lombok.AllArgsConstructor;
import lombok.Data;
import lombok.NoArgsConstructor;

import java.util.List;

/**
 */
@Data
@NoArgsConstructor
@AllArgsConstructor
@JsonIgnoreProperties(ignoreUnknown = true)
@JsonNaming(PropertyNamingStrategies.SnakeCaseStrategy.class)
public class AIValidationResponse {
    @JsonAlias("schemaValid")
    private boolean schemaValid;
    @lombok.Getter(lombok.AccessLevel.NONE)
    private Boolean contentSafe;

    public boolean isContentSafe() {
        return Boolean.TRUE.equals(contentSafe);
    }

    // Reject coercion and duplicate verdicts rather than letting the last alias win.
    @JsonSetter("content_safe")
    @JsonAlias("contentSafe")
    public void setContentSafe(Object verdict) {
        if (contentSafe != null || !(verdict instanceof Boolean approved)) {
            throw new IllegalArgumentException("Expected one boolean content safety verdict");
        }
        contentSafe = approved;
    }
    private List<String> issues;
    @JsonAlias({"isRealFood", "is_real_food"})
    private boolean isRealFood;
    @JsonAlias({"isSafeToConsume", "is_safe_to_consume"})
    private boolean isSafeToConsume;
    @JsonAlias("legitimacyScore")
    private double legitimacyScore;
    @JsonAlias("aiAnalysis")
    private String aiAnalysis;
    @JsonAlias("aiUsed")
    private boolean aiUsed;
    @JsonAlias("safetyIssues")
    private List<String> safetyIssues;
    @JsonAlias("coherenceIssues")
    private List<String> coherenceIssues;
    @JsonAlias("dietaryConflicts")
    private List<String> dietaryConflicts;
    private List<String> suggestions;
}
