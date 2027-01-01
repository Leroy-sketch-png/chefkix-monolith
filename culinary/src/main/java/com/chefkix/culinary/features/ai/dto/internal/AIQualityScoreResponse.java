package com.chefkix.culinary.features.ai.dto.internal;

import com.fasterxml.jackson.annotation.JsonIgnoreProperties;
import com.fasterxml.jackson.annotation.JsonAlias;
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
public class AIQualityScoreResponse {
    @JsonAlias("overallScore")
    private Integer overallScore;
    private String tier;
    private List<DimensionScore> dimensions;
    @JsonAlias("stepScores")
    private List<StepScore> stepScores;
    @JsonAlias("topSuggestions")
    private List<String> topSuggestions;
    @JsonAlias("publishReady")
    private boolean publishReady;

    @Data
    @NoArgsConstructor
    @AllArgsConstructor
    @JsonIgnoreProperties(ignoreUnknown = true)
    @JsonNaming(PropertyNamingStrategies.SnakeCaseStrategy.class)
    public static class DimensionScore {
        private String name;
        private int score;
        private String reason;
        private List<String> suggestions;
    }

    @Data
    @NoArgsConstructor
    @AllArgsConstructor
    @JsonIgnoreProperties(ignoreUnknown = true)
    @JsonNaming(PropertyNamingStrategies.SnakeCaseStrategy.class)
    public static class StepScore {
        @JsonAlias("stepNumber")
        private int stepNumber;
        private int score;
        private List<String> issues;
        private String suggestion;
    }
}
