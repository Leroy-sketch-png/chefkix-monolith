package com.chefkix.culinary.features.knowledge.dto;

import com.chefkix.culinary.features.knowledge.entity.KnowledgeIngredient.CulinaryUse;
import java.util.List;

public record PhotoSubstitutionResponse(
        String status,
        String dishName,
        String sourceIngredient,
        List<String> allergenConstraints,
        List<Candidate> candidates,
        int withheldCount,
        int blockedCount,
        String graphScope,
        List<ExcludedCandidate> excludedCandidates) {

    public PhotoSubstitutionResponse(String status, String dishName, String sourceIngredient,
            List<String> allergenConstraints, List<Candidate> candidates, int withheldCount,
            int blockedCount, String graphScope) {
        this(status, dishName, sourceIngredient, allergenConstraints, candidates, withheldCount,
                blockedCount, graphScope, List.of());
    }

    public record ExcludedCandidate(String alternative, java.util.Map<?, ?> allergenAssessment) {}

    public record Candidate(String alternative, String context, Double ratio, boolean targetResolved,
                            ProductGraphPairIdentity productGraphIdentity, List<CulinaryUse> culinaryUses,
                            List<ContextSource> contextSources, java.util.Map<String, Object> ingredientPolicy) {
        public Candidate(String alternative, String context, Double ratio, boolean targetResolved,
                         ProductGraphPairIdentity productGraphIdentity, List<CulinaryUse> culinaryUses,
                         List<ContextSource> contextSources) {
            this(alternative, context, ratio, targetResolved, productGraphIdentity, culinaryUses, contextSources, null);
        }
    }

    /** A separately attributed guide or example. Neither establishes recipe fit or safety. */
    public record ContextSource(String kind, String title, String url, String description,
                                String descriptionVi) {
    }

    /** Exact crosswalk result. Partial IDs remain visible when only one endpoint is mapped. */
    public record ProductGraphPairIdentity(
            String status,
            String originalChefKixIdentityId,
            String originalFoodId,
            String originalFoodName,
            String originalFoodPublicId,
            String candidateChefKixIdentityId,
            String candidateFoodId,
            String candidateFoodName,
            String candidateFoodPublicId,
            String sourceRelease,
            String sourceFoodJsonSha256) {
    }
}
