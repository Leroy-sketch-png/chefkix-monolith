package com.chefkix.culinary.features.ai.dto.internal;

import com.fasterxml.jackson.annotation.JsonIgnoreProperties;
import com.fasterxml.jackson.databind.PropertyNamingStrategies;
import com.fasterxml.jackson.databind.annotation.JsonNaming;
import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

import java.util.List;
import java.util.Map;

/**
 */
@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
@JsonIgnoreProperties(ignoreUnknown = true)
@JsonNaming(PropertyNamingStrategies.SnakeCaseStrategy.class)
public class AIQualityScoreRequest {
    private String title;
    private String description;
    private String difficulty;
    private List<Map<String, Object>> steps;
    private List<Map<String, Object>> ingredients;
    private int prepTimeMinutes;
    private int cookTimeMinutes;
    private boolean hasCoverImage;
    private int hasStepImages;
    private boolean hasVideo;
}
