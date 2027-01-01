package com.chefkix.culinary.features.ai;

import com.chefkix.culinary.common.enums.QualityTier;
import com.chefkix.culinary.features.ai.dto.internal.AIQualityScoreRequest;
import com.chefkix.culinary.features.ai.dto.internal.AIQualityScoreResponse;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

class QualityWireTest {
    private final ObjectMapper json = new ObjectMapper();

    @Test
    void sendsScoringInputsAndReadsAliasedResponse() throws Exception {
        var request = AIQualityScoreRequest.builder().cookTimeMinutes(8).hasCoverImage(true).build();
        var body = json.readTree(json.writeValueAsBytes(request));
        assertEquals(8, body.path("cook_time_minutes").asInt());
        assertTrue(body.path("has_cover_image").asBoolean());
        var score = json.readValue("""
            {"overallScore":63,"tier":"Needs Work","stepScores":[{"stepNumber":2}],"publishReady":true}
            """, AIQualityScoreResponse.class);
        assertEquals(63, score.getOverallScore());
        assertEquals(2, score.getStepScores().get(0).getStepNumber());
        assertTrue(score.isPublishReady());
        assertEquals(65, json.readValue("{\"overall_score\":65}", AIQualityScoreResponse.class).getOverallScore());
        assertNull(json.readValue("{}", AIQualityScoreResponse.class).getOverallScore());
    }

    @Test
    void rejectsContradictionsWithoutDiscardingValidZero() {
        assertFalse(QualityTier.NEEDS_WORK.matchesScore(0));
        assertTrue(QualityTier.DRAFT_QUALITY.matchesScore(0));
        assertTrue(QualityTier.NEEDS_WORK.matchesScore(40));
        assertFalse(QualityTier.NEEDS_WORK.matchesScore(65));
        assertTrue(QualityTier.GOOD.matchesScore(65));
        assertTrue(QualityTier.FOOLPROOF.matchesScore(85));
        assertFalse(QualityTier.FOOLPROOF.matchesScore(101));
    }
}
