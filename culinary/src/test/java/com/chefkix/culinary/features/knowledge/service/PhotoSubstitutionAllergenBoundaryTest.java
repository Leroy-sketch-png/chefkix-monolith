package com.chefkix.culinary.features.knowledge.service;

import com.chefkix.culinary.features.knowledge.dto.PhotoSubstitutionRequest;
import com.chefkix.culinary.features.knowledge.entity.KnowledgeIngredient;
import com.chefkix.culinary.features.knowledge.repository.KnowledgeIngredientRepository;
import com.chefkix.culinary.features.knowledge.repository.KnowledgeTechniqueRepository;
import org.junit.jupiter.api.Test;

import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;

/** Synthetic flags verify control flow only. They make no real food safety claim. */
class PhotoSubstitutionAllergenBoundaryTest {
    private KnowledgeGraphService service(boolean includeUnknown) {
        var repo = mock(KnowledgeIngredientRepository.class);
        var known = KnowledgeIngredient.builder().canonicalName("fixture a").name("Fixture A")
                .allergenFlags(List.of("groundnuts")).build();
        var unknown = KnowledgeIngredient.builder().canonicalName("fixture b").name("Fixture B")
                .allergenFlags(List.of()).build();
        var first = KnowledgeIngredient.Substitution.builder().alternative("Fixture A").build();
        var second = KnowledgeIngredient.Substitution.builder().alternative("Fixture B").build();
        var source = KnowledgeIngredient.builder().canonicalName("fixture source").name("Fixture Source")
                .substitutions(includeUnknown ? List.of(first, second) : List.of(first)).build();
        when(repo.findAll()).thenReturn(List.of(source, known, unknown));


        return new KnowledgeGraphService(repo, mock(KnowledgeTechniqueRepository.class));
    }

    private PhotoSubstitutionRequest request() {
        return new PhotoSubstitutionRequest("Fixture Source", "", List.of("Fixture Source"),
                List.of(), List.of());
    }

    @Test
    void savedAliasBlocksKnownMatchAndWithholdsUnknownEvidence() {
        var response = service(true).resolvePhotoSubstitutions(request(), List.of("Peanuts"));
        assertThat(response.status()).isEqualTo("constraint_evidence_incomplete");
        assertThat(response.blockedCount()).isEqualTo(1);
        assertThat(response.withheldCount()).isEqualTo(1);
        assertThat(response.candidates()).isEmpty();
    }

    @Test
    void allKnownMatchesAreBlocked() {
        var response = service(false).resolvePhotoSubstitutions(request(), List.of("peanut"));
        assertThat(response.status()).isEqualTo("no_candidates_after_filter");
        assertThat(response.blockedCount()).isEqualTo(1);
        assertThat(response.withheldCount()).isZero();
        assertThat(response.candidates()).isEmpty();
    }

    @Test
    void blockedAlternativesAreReturnedOnlyForExplanation() {
        var repo = mock(KnowledgeIngredientRepository.class);
        var edge = KnowledgeIngredient.Substitution.builder().alternative("Ghee").build();
        var source = KnowledgeIngredient.builder().canonicalName("fixture source").name("Fixture Source")
                .substitutions(List.of(edge)).build();
        when(repo.findAll()).thenReturn(List.of(source));
        var gateway = mock(IngredientPolicyGateway.class);
        var assessment = java.util.Map.of("decision","blocked","matchedAllergens",List.of("milk"));
        when(gateway.evaluate(org.mockito.ArgumentMatchers.anyString(),org.mockito.ArgumentMatchers.anyList(),
                org.mockito.ArgumentMatchers.anyList(),org.mockito.ArgumentMatchers.anyList(),
                org.mockito.ArgumentMatchers.anyString(),org.mockito.ArgumentMatchers.anyString(),
                org.mockito.ArgumentMatchers.isNull(),org.mockito.ArgumentMatchers.anyString(),
                org.mockito.ArgumentMatchers.anyString(),org.mockito.ArgumentMatchers.anyBoolean()))
            .thenReturn(java.util.Map.of("results",List.of(java.util.Map.of("candidate","Ghee","allergenAssessment",assessment))));
        var service = new KnowledgeGraphService(repo,mock(KnowledgeTechniqueRepository.class),gateway);
        var result = service.resolvePhotoSubstitutions(request(),List.of("milk"));
        assertThat(result.candidates()).isEmpty();
        assertThat(result.blockedCount()).isEqualTo(1);
        assertThat(result.excludedCandidates()).hasSize(1);
        assertThat(result.excludedCandidates().getFirst().alternative()).isEqualTo("Ghee");
        assertThat(result.excludedCandidates().getFirst().allergenAssessment()).isEqualTo(assessment);
    }

    @Test
    void noDeclaredConstraintsPreservesGraphCandidates() {
        var response = service(true).resolvePhotoSubstitutions(request(), List.of());
        assertThat(response.status()).isEqualTo("recommendations");
        assertThat(response.candidates()).extracting(candidate -> candidate.alternative())
                .containsExactly("Fixture A", "Fixture B");
    }
}
