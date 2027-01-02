package com.chefkix.culinary.features.knowledge.service;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.chefkix.culinary.features.knowledge.entity.KnowledgeIngredient;
import com.chefkix.culinary.features.knowledge.dto.PhotoSubstitutionRequest;
import com.chefkix.culinary.features.knowledge.repository.KnowledgeIngredientRepository;
import com.chefkix.culinary.features.knowledge.repository.KnowledgeTechniqueRepository;
import com.chefkix.shared.exception.AppException;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.data.domain.PageImpl;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Sort;

import java.util.List;
import java.util.Optional;
import java.util.regex.Pattern;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.anyCollection;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.times;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

@ExtendWith(MockitoExtension.class)
class KnowledgeGraphServiceTest {
    @Mock KnowledgeIngredientRepository ingredientRepo;
    @Mock KnowledgeTechniqueRepository techniqueRepo;
    @InjectMocks KnowledgeGraphService service;

    @Test
    void productComparisonUsesStoredGraphCkiAndRejectsAmbiguousNames() {
        var chicken = ingredient("chicken", null, null);
        chicken.setCkiId("CKI-0014");
        var rice = ingredient("rice", null, null);
        rice.setCkiId("CKI-0058");
        var other = ingredient("other rice", null, null);
        rice.setAliases(List.of("shared rice"));
        other.setAliases(List.of("shared rice"));
        when(ingredientRepo.findAll()).thenReturn(List.of(chicken, rice, other));
        var results = service.resolveProductGraphPairs("chicken", List.of("rice", "shared rice"));
        assertThat(results.get(0).originalChefKixIdentityId()).isEqualTo("CKI-0014");
        assertThat(results.get(0).candidateChefKixIdentityId()).isEqualTo("CKI-0058");
        assertThat(results.get(1).status()).isEqualTo("ambiguous");
        assertThat(results.get(1).candidateFoodId()).isNull();
    }

    @Test
    void authoredAliasLoopIsNotOfferedAsAReplacement() {
        var node = ingredient("fixture", "Alias  Name", 1.0);
        node.setAliases(List.of("alias name"));
        when(ingredientRepo.findAll()).thenReturn(List.of(node));
        when(ingredientRepo.findByCanonicalName("fixture")).thenReturn(Optional.of(node));
        assertThat(service.getSubstitutions("fixture")).isEmpty();
        var response = service.resolvePhotoSubstitutions(new PhotoSubstitutionRequest(
                "alias name", "", List.of("fixture"), List.of(), List.of()));
        assertThat(response.status()).isEqualTo("no_graph_edges");
        assertThat(response.candidates()).isEmpty();
        assertThat(node.getSubstitutions()).hasSize(1);
    }

    @Test
    void photoGraphCandidateCarriesExactFooDbCrosswalkForBothResolvedNodes() {
        var butter = ingredient("butter", "coconut oil", 1.0);
        var coconutOil = ingredient("coconut oil", null, null);
        when(ingredientRepo.findAll()).thenReturn(List.of(butter, coconutOil));


        var result = service.resolvePhotoSubstitutions(new PhotoSubstitutionRequest(
                "butter", "cake", List.of("butter"), List.of(), List.of()));

        assertThat(result.status()).isEqualTo("recommendations");
        assertThat(result.candidates()).singleElement().satisfies(candidate -> {
            assertThat(candidate.targetResolved()).isTrue();
            assertThat(candidate.productGraphIdentity().status()).isEqualTo("resolved");
            assertThat(candidate.productGraphIdentity().originalChefKixIdentityId()).isEqualTo("CKI-0008");
            assertThat(candidate.productGraphIdentity().originalFoodId()).isEqualTo("667");
            assertThat(candidate.productGraphIdentity().originalFoodName()).isEqualTo("Butter");
            assertThat(candidate.productGraphIdentity().originalFoodPublicId()).isEqualTo("FOOD00648");
            assertThat(candidate.productGraphIdentity().candidateChefKixIdentityId()).isEqualTo("CKI-0020");
            assertThat(candidate.productGraphIdentity().candidateFoodId()).isEqualTo("973");
            assertThat(candidate.productGraphIdentity().candidateFoodName()).isEqualTo("Coconut oil");
            assertThat(candidate.productGraphIdentity().candidateFoodPublicId()).isEqualTo("FOOD00941");
            assertThat(candidate.productGraphIdentity().sourceFoodJsonSha256())
                    .isEqualTo("c8a0bcd193ea37b11f7a2e5ade6306fe27309a4bda2e390924548483ec7c881e");
        });
    }

    @Test
    void photoGraphResolvesReviewedVietnameseAliasWithoutInventingFooDbIdentity() {
        var chicken = KnowledgeIngredient.builder()
                .canonicalName("chicken")
                .name("Chicken")
                .aliases(List.of("thịt gà"))
                .category("ingredient")
                .allergenFlags(List.of())
                .substitutions(List.of(
                        KnowledgeIngredient.Substitution.builder()
                                .alternative("tofu").context("recorded context").ratio(1.0).build(),
                        KnowledgeIngredient.Substitution.builder()
                                .alternative("turkey").context("recorded context").ratio(1.0).build()))
                .build();
        var tofu = ingredient("tofu", null, null);
        var turkey = ingredient("turkey", null, null);
        when(ingredientRepo.findAll()).thenReturn(List.of(chicken, tofu, turkey));



        var result = service.resolvePhotoSubstitutions(new PhotoSubstitutionRequest(
                "thịt gà", "rice bowl", List.of("thịt gà"), List.of(), List.of()));

        assertThat(result.candidates()).hasSize(2);
        assertThat(result.candidates()).allSatisfy(candidate -> {
            assertThat(candidate.targetResolved()).isTrue();
            assertThat(candidate.productGraphIdentity().status()).isEqualTo("unresolved");
            assertThat(candidate.productGraphIdentity().originalChefKixIdentityId()).isEqualTo("CKI-0014");
            assertThat(candidate.productGraphIdentity().originalFoodId()).isNull();
        });
        assertThat(result.candidates()).extracting(candidate -> candidate.productGraphIdentity().candidateFoodId())
                .containsExactly("718", "505");
    }

    @Test
    void photoGraphCandidateKeepsExactFoodbIdentityWhenTargetNodeIsMissingFromKnowledgeGraph() {
        var butter = ingredient("butter", "coconut oil", 1.0);
        when(ingredientRepo.findAll()).thenReturn(List.of(butter));


        var result = service.resolvePhotoSubstitutions(new PhotoSubstitutionRequest(
                "butter", "cake", List.of("butter"), List.of(), List.of()));

        assertThat(result.candidates()).singleElement().satisfies(candidate -> {
            assertThat(candidate.targetResolved()).isFalse();
            assertThat(candidate.productGraphIdentity().status()).isEqualTo("resolved");
            assertThat(candidate.productGraphIdentity().originalChefKixIdentityId()).isEqualTo("CKI-0008");
            assertThat(candidate.productGraphIdentity().originalFoodId()).isEqualTo("667");
            assertThat(candidate.productGraphIdentity().candidateChefKixIdentityId()).isEqualTo("CKI-0020");
            assertThat(candidate.productGraphIdentity().candidateFoodId()).isEqualTo("973");
            assertThat(candidate.productGraphIdentity().candidateFoodName()).isEqualTo("Coconut oil");
            assertThat(candidate.productGraphIdentity().candidateFoodPublicId()).isEqualTo("FOOD00941");
        });
    }

    @Test
    void graphCandidateDoesNotReuseFooDbIdentityFromRelatedKgAlias() {
        var lemon = KnowledgeIngredient.builder()
                .canonicalName("lemon")
                .name("Lemon")
                .aliases(List.of("lemon juice"))
                .substitutions(List.of(KnowledgeIngredient.Substitution.builder()
                        .alternative("white vinegar").context("for acidity only").ratio(0.5).build()))
                .build();
        when(ingredientRepo.findAll()).thenReturn(List.of(lemon));

        var result = service.resolvePhotoSubstitutions(new PhotoSubstitutionRequest(
                "lemon juice", "dressing", List.of("lemon juice"), List.of(), List.of()));

        assertThat(result.status()).isEqualTo("recommendations");
        assertThat(result.candidates()).singleElement().satisfies(candidate -> {
            assertThat(candidate.alternative()).isEqualTo("white vinegar");
            assertThat(candidate.targetResolved()).isFalse();
            assertThat(candidate.productGraphIdentity().status()).isEqualTo("unresolved");
            assertThat(candidate.productGraphIdentity().originalChefKixIdentityId()).isNull();
            assertThat(candidate.productGraphIdentity().candidateChefKixIdentityId()).isEqualTo("CKI-0077");
            assertThat(candidate.productGraphIdentity().originalFoodId()).isNull();
            assertThat(candidate.productGraphIdentity().originalFoodName()).isNull();
            assertThat(candidate.productGraphIdentity().candidateFoodId()).isNull();
            assertThat(candidate.productGraphIdentity().candidateFoodName()).isNull();
        });
    }

    @Test
    void tagsOnlyAnExactUnchangedLegacyButterSeedOnRead() {
        var legacyButter = legacyButterWithoutUseTags();
        when(ingredientRepo.findByCanonicalName("butter")).thenReturn(Optional.of(legacyButter));

        var substitutions = service.getSubstitutions(" Butter ");

        assertThat(substitutions).extracting(KnowledgeIngredient.Substitution::getAlternative)
                .containsExactly("olive oil", "coconut oil", "ghee");
        assertThat(substitutions.get(0).getCulinaryUses()).containsExactly(
                KnowledgeIngredient.CulinaryUse.SAUTEING,
                KnowledgeIngredient.CulinaryUse.ROASTING);
        assertThat(substitutions.get(1).getCulinaryUses())
                .containsExactly(KnowledgeIngredient.CulinaryUse.BAKING);
        assertThat(substitutions.get(2).getCulinaryUses()).isNull();
        assertThat(substitutions.get(2).getTechniqueEvidence())
                .satisfies(evidence -> {
                    assertThat(evidence.getSourceIngredientCanonicalName()).isEqualTo("butter");
                    assertThat(evidence.getAlternativeCanonicalName()).isEqualTo("ghee");
                    assertThat(evidence.getJob())
                            .isEqualTo(KnowledgeIngredient.TechniqueJob.AROMATICS_BEFORE_TOMATO);
                    assertThat(evidence.getKind())
                            .isEqualTo(KnowledgeIngredient.EvidenceKind.SOURCE_EXAMPLE);
                    assertThat(evidence.getSourceLocation())
                            .isEqualTo("Classic Butter Chicken, PDF page 6, step 2");
                    assertThat(evidence.getLimitations()).contains("not a direct butter-to-ghee test");
                });
        assertThat(legacyButter.getSubstitutions().get(0).getCulinaryUses()).isNull();
        assertThat(legacyButter.getSubstitutions().get(2).getTechniqueEvidence()).isNull();

        var freshSeed = KnowledgeIngredientSeedCatalog.butter();
        assertThat(freshSeed.getSubstitutions().get(0).getCulinaryUses())
                .containsExactly(KnowledgeIngredient.CulinaryUse.SAUTEING,
                        KnowledgeIngredient.CulinaryUse.ROASTING);
    }

    @Test
    void photoCandidatesExposeOnlyAuthoredUseTagsWithoutChangingStoredRows() {
        var butter = legacyButterWithoutUseTags();
        when(ingredientRepo.findAll()).thenReturn(List.of(butter));

        var result = service.resolvePhotoSubstitutions(new PhotoSubstitutionRequest(
                "butter", "", List.of("butter"), List.of(), List.of()));

        assertThat(result.candidates()).extracting(candidate -> candidate.alternative())
                .containsExactly("olive oil", "coconut oil", "ghee");
        assertThat(result.candidates().get(0).culinaryUses()).containsExactly(
                KnowledgeIngredient.CulinaryUse.SAUTEING, KnowledgeIngredient.CulinaryUse.ROASTING);
        assertThat(result.candidates().get(1).culinaryUses())
                .containsExactly(KnowledgeIngredient.CulinaryUse.BAKING);
        assertThat(result.candidates().get(2).culinaryUses()).isNull();
        assertThat(butter.getSubstitutions()).allSatisfy(edge -> assertThat(edge.getCulinaryUses()).isNull());
        JsonNode json = new ObjectMapper().valueToTree(result);
        assertThat(json.at("/candidates/0/culinaryUses/0").asText()).isEqualTo("SAUTEING");
        assertThat(json.at("/candidates/1/culinaryUses/0").asText()).isEqualTo("BAKING");
    }

    @Test
    void photoCandidatesDoNotInferTagsFromEditedLegacyContext() {
        var butter = legacyButterWithoutUseTags();
        butter.getSubstitutions().get(0).setContext("in baking");
        when(ingredientRepo.findAll()).thenReturn(List.of(butter));

        var result = service.resolvePhotoSubstitutions(new PhotoSubstitutionRequest(
                "butter", "", List.of("butter"), List.of(), List.of()));

        assertThat(result.candidates()).allSatisfy(candidate -> assertThat(candidate.culinaryUses()).isNull());
    }

    @Test
    void editedButterSeedRemainsUnclassifiedRatherThanReceivingSeedTags() {
        var editedButter = legacyButterWithoutUseTags();
        editedButter.getSubstitutions().get(2).setContext("edited note");
        when(ingredientRepo.findByCanonicalName("butter")).thenReturn(Optional.of(editedButter));

        var substitutions = service.getSubstitutions("butter");

        assertThat(substitutions).allSatisfy(substitution ->
                assertThat(substitution.getCulinaryUses()).isNull());
        assertThat(substitutions.get(2).getContext()).isEqualTo("edited note");
        assertThat(substitutions.get(2).getTechniqueEvidence()).isNull();
    }

    @Test
    void projectsReviewedSourceForExactPublicGheeRelationWithoutChangingStoredRows() {
        var publicButter = publicButterWithGheeRelation();
        when(ingredientRepo.findByCanonicalName("butter")).thenReturn(Optional.of(publicButter));

        var projected = service.getSubstitutions("butter");

        assertThat(projected).extracting(KnowledgeIngredient.Substitution::getAlternative)
                .containsExactly("Ghee", "Coconut oil");
        assertThat(projected.get(0).getContext()).isEqualTo("for higher heat");
        assertThat(projected.get(0).getRatio()).isEqualTo(1.0);
        assertThat(projected.get(0).getCulinaryUses()).isNull();
        assertThat(projected.get(0).getTechniqueEvidence().getJob())
                .isEqualTo(KnowledgeIngredient.TechniqueJob.AROMATICS_BEFORE_TOMATO);
        assertThat(projected.get(1).getTechniqueEvidence()).isNull();
        assertThat(publicButter.getSubstitutions().get(0).getTechniqueEvidence()).isNull();
        assertThat(publicButter.getSubstitutions().get(0).getContext()).isEqualTo("for higher heat");
        assertThat(projected.get(1)).isSameAs(publicButter.getSubstitutions().get(1));
    }

    @Test
    void evidenceOverlayFailsClosedForChangedDuplicateAliasedOrMissingRelations() {
        var exact = publicButterWithGheeRelation();
        var changedContext = publicButterWithGheeRelation();
        changedContext.getSubstitutions().get(0).setContext("general alternative");
        var changedRatio = publicButterWithGheeRelation();
        changedRatio.getSubstitutions().get(0).setRatio(0.9);
        var changedTags = publicButterWithGheeRelation();
        changedTags.getSubstitutions().get(0).setCulinaryUses(List.of(KnowledgeIngredient.CulinaryUse.SAUTEING));
        var changedAlternative = publicButterWithGheeRelation();
        changedAlternative.getSubstitutions().get(0).setAlternative("clarified butter");
        var duplicate = publicButterWithGheeRelation();
        duplicate.getSubstitutions().add(KnowledgeIngredient.Substitution.builder()
                .alternative("ghee").context("for higher heat").ratio(1.0).build());
        var alias = publicButterWithGheeRelation();
        alias.setCanonicalName("unsalted butter");
        var missingIdentity = publicButterWithGheeRelation();
        missingIdentity.setCanonicalName(null);

        for (KnowledgeIngredient candidate : List.of(
                changedContext, changedRatio, changedTags, changedAlternative,
                duplicate, alias, missingIdentity)) {
            var result = KnowledgeIngredientTechniqueEvidenceOverlay.projectReviewedButterGheeExample(
                    candidate, candidate.getSubstitutions());
            assertThat(result).allSatisfy(relation ->
                    assertThat(relation.getTechniqueEvidence()).isNull());
        }

        var exactRelations = KnowledgeIngredientTechniqueEvidenceOverlay.projectReviewedButterGheeExample(
                exact, exact.getSubstitutions());
        assertThat(exactRelations.get(0).getTechniqueEvidence()).isNotNull();
    }

    @Test
    void overlayPreservesAnyExistingEvidenceInsteadOfReplacingIt() {
        var source = publicButterWithGheeRelation();
        var existing = KnowledgeIngredient.TechniqueEvidence.builder()
                .sourceTitle("Existing provenance")
                .build();
        source.getSubstitutions().get(0).setTechniqueEvidence(existing);

        var projected = KnowledgeIngredientTechniqueEvidenceOverlay.projectReviewedButterGheeExample(
                source, source.getSubstitutions());

        assertThat(projected).isSameAs(source.getSubstitutions());
        assertThat(projected.get(0).getTechniqueEvidence()).isSameAs(existing);
    }

    @Test
    void sourceExampleDoesNotProjectAcrossAChangedAlternativeOrDifferentSourceIngredient() {
        var changedButter = legacyButterWithoutUseTags();
        changedButter.getSubstitutions().get(2).setAlternative("clarified butter");
        when(ingredientRepo.findByCanonicalName("butter")).thenReturn(Optional.of(changedButter));

        var changedPair = service.getSubstitutions("butter");

        assertThat(changedPair.get(2).getTechniqueEvidence()).isNull();

        var unrelatedSource = KnowledgeIngredient.builder()
                .canonicalName("margarine")
                .name("Margarine")
                .substitutions(List.of(KnowledgeIngredient.Substitution.builder()
                        .alternative("ghee").context("recorded context").ratio(1.0).build()))
                .build();
        when(ingredientRepo.findByCanonicalName("margarine")).thenReturn(Optional.of(unrelatedSource));

        var unrelatedPair = service.getSubstitutions("margarine");

        assertThat(unrelatedPair).hasSize(1);
        assertThat(unrelatedPair.getFirst().getTechniqueEvidence()).isNull();
    }

    @Test
    void techniqueEvidenceRoundTripsAsAnOptionalSavedRelationField() throws Exception {
        var ghee = KnowledgeIngredientSeedCatalog.butter().getSubstitutions().get(2);
        var mapper = new ObjectMapper();

        JsonNode payload = mapper.readTree(mapper.writeValueAsBytes(ghee));
        var decoded = mapper.treeToValue(payload, KnowledgeIngredient.Substitution.class);

        assertThat(payload.path("alternative").asText()).isEqualTo("ghee");
        assertThat(payload.path("techniqueEvidence").path("sourceIngredientCanonicalName").asText())
                .isEqualTo("butter");
        assertThat(payload.path("techniqueEvidence").path("alternativeCanonicalName").asText())
                .isEqualTo("ghee");
        assertThat(decoded.getTechniqueEvidence().getJob())
                .isEqualTo(KnowledgeIngredient.TechniqueJob.AROMATICS_BEFORE_TOMATO);
        assertThat(decoded.getTechniqueEvidence().getSourceUrl()).contains("surlatable.com");
    }

    @Test
    void initialPageIsBoundedAndRatioIsNotConfidence() {
        var butter = ingredient("butter", "coconut oil", 0.75);
        var coconut = ingredient("coconut oil", null, null);
        var request = PageRequest.of(0, 2, Sort.by("canonicalName"));
        when(ingredientRepo.count()).thenReturn(3L);
        when(ingredientRepo.findAll(request)).thenReturn(new PageImpl<>(List.of(butter, coconut), request, 3));

        var graph = service.getGraph(null, null, 1, 2);

        assertThat(graph.nodes()).hasSize(2);
        assertThat(graph.totalNodeCount()).isEqualTo(3);
        assertThat(graph.hasMore()).isTrue();
        assertThat(graph.edges()).hasSize(1);
        assertThat(graph.edges().getFirst().confidence()).isNull();
        assertThat(graph.edges().getFirst().substitutionRatio()).isEqualTo(0.75);
        verify(ingredientRepo, never()).findAll();
        verify(ingredientRepo, never()).findByCanonicalName("coconut oil");
    }

    @Test
    void substitutionTargetResolvesOnlyThroughAnExplicitIngredientAlias() {
        var salt = ingredient("salt", "lemon juice", 1.0);
        var lemon = KnowledgeIngredient.builder()
                .canonicalName("lemon")
                .name("Lemon")
                .aliases(List.of("lemon juice"))
                .category("fruit")
                .allergenFlags(List.of())
                .substitutions(List.of())
                .build();
        var request = PageRequest.of(0, 2, Sort.by("canonicalName"));
        when(ingredientRepo.count()).thenReturn(2L);
        when(ingredientRepo.findAll(request)).thenReturn(new PageImpl<>(List.of(salt, lemon), request, 2));

        var graph = service.getGraph(null, null, 1, 2);

        assertThat(graph.edges()).singleElement().satisfies(edge -> {
            assertThat(edge.source()).isEqualTo("salt");
            assertThat(edge.target()).isEqualTo("lemon");
        });
    }

    @Test
    void ambiguousSubstitutionAliasDoesNotGuessATarget() {
        var salt = ingredient("salt", "lemon juice", 1.0);
        var lemon = ingredientWithAlias("lemon", "lemon juice");
        var lime = ingredientWithAlias("lime", "lemon juice");
        var request = PageRequest.of(0, 3, Sort.by("canonicalName"));
        when(ingredientRepo.count()).thenReturn(3L);
        when(ingredientRepo.findAll(request)).thenReturn(new PageImpl<>(List.of(salt, lemon, lime), request, 3));

        var graph = service.getGraph(null, null, 1, 3);

        assertThat(graph.edges()).isEmpty();
    }

    @Test
    void canonicalIdentityTakesPrecedenceOverAnotherIngredientsAlias() {
        var salt = ingredient("salt", "lemon juice", 1.0);
        var lemon = ingredientWithAlias("lemon", "lemon juice");
        var lemonJuice = ingredient("lemon juice", null, null);
        var request = PageRequest.of(0, 3, Sort.by("canonicalName"));
        when(ingredientRepo.count()).thenReturn(3L);
        when(ingredientRepo.findAll(request)).thenReturn(
                new PageImpl<>(List.of(salt, lemon, lemonJuice), request, 3));

        var graph = service.getGraph(null, null, 1, 3);

        assertThat(graph.edges()).singleElement().satisfies(edge -> {
            assertThat(edge.source()).isEqualTo("salt");
            assertThat(edge.target()).isEqualTo("lemon juice");
        });
    }

    @Test
    void rootNeighborhoodResolvesAnExplicitAliasToItsCanonicalIngredient() {
        var salt = ingredient("salt", "lemon juice", 1.0);
        var lemon = ingredientWithAlias("lemon", "lemon juice");
        when(ingredientRepo.count()).thenReturn(2L);
        when(ingredientRepo.findByCanonicalName("salt")).thenReturn(Optional.of(salt));
        when(ingredientRepo.findByCanonicalNameIn(List.of("lemon juice"))).thenReturn(List.of());
        when(ingredientRepo.findByAliasesIn(List.of("lemon juice"))).thenReturn(List.of(lemon));

        var graph = service.getGraph("salt", null, 1, 2);

        assertThat(graph.nodes()).extracting(node -> node.id()).containsExactly("salt", "lemon");
        assertThat(graph.edges()).singleElement().satisfies(edge -> {
            assertThat(edge.source()).isEqualTo("salt");
            assertThat(edge.target()).isEqualTo("lemon");
        });
    }

    @Test
    void rootNeighborhoodExpandsInBatchesToRequestedDepth() {
        var butter = ingredient("butter", "coconut oil", 0.75);
        var coconut = ingredient("coconut oil", "olive oil", 1.0);
        var olive = ingredient("olive oil", null, null);
        when(ingredientRepo.count()).thenReturn(3L);
        when(ingredientRepo.findByCanonicalName("butter")).thenReturn(Optional.of(butter));
        when(ingredientRepo.findByCanonicalNameIn(List.of("coconut oil"))).thenReturn(List.of(coconut));
        when(ingredientRepo.findByCanonicalNameIn(List.of("olive oil"))).thenReturn(List.of(olive));

        var graph = service.getGraph(" BUTTER ", null, 2, 3);

        assertThat(graph.nodes()).extracting(node -> node.id())
                .containsExactly("butter", "coconut oil", "olive oil");
        assertThat(graph.edges()).hasSize(2);
        assertThat(graph.hasMore()).isFalse();
        verify(ingredientRepo, times(2)).findByCanonicalNameIn(anyCollection());
        verify(ingredientRepo, never()).findAll();
    }

    @Test
    void rootLimitReportsMoreOnlyWhenReachableNeighborsExist() {
        var butter = ingredient("butter", "coconut oil", 0.75);
        var coconut = ingredient("coconut oil", null, null);
        when(ingredientRepo.count()).thenReturn(3L);
        when(ingredientRepo.findByCanonicalName("butter")).thenReturn(Optional.of(butter));
        when(ingredientRepo.findByCanonicalNameIn(List.of("coconut oil"))).thenReturn(List.of(coconut));

        var graph = service.getGraph("butter", null, 2, 1);

        assertThat(graph.nodes()).hasSize(1);
        assertThat(graph.edges()).isEmpty();
        assertThat(graph.hasMore()).isTrue();
    }

    @Test
    void isolatedRootDoesNotReportUnrelatedIngredientsAsMore() {
        var butter = ingredient("butter", null, null);
        when(ingredientRepo.count()).thenReturn(3L);
        when(ingredientRepo.findByCanonicalName("butter")).thenReturn(Optional.of(butter));

        var graph = service.getGraph("butter", null, 2, 1);

        assertThat(graph.nodes()).hasSize(1);
        assertThat(graph.hasMore()).isFalse();
        verify(ingredientRepo, never()).findByCanonicalNameIn(anyCollection());
    }

    @Test
    void searchEscapesRegexAndReturnsOnlyPage() {
        var request = PageRequest.of(0, 20, Sort.by("canonicalName"));
        when(ingredientRepo.count()).thenReturn(30L);
        when(ingredientRepo.searchByNameOrAlias(Pattern.quote("pea.*"), request))
                .thenReturn(new PageImpl<>(List.of(ingredient("peanut", null, null)), request, 1));

        var graph = service.getGraph(null, "pea.*", 0, 20);

        assertThat(graph.nodes()).extracting(node -> node.id()).containsExactly("peanut");
        assertThat(graph.hasMore()).isFalse();
        verify(ingredientRepo, never()).findAll();
    }

    @Test
    void conflictingQueryAndMissingRootFailClearly() {
        assertThatThrownBy(() -> service.getGraph("butter", "pea", 1, 10))
                .isInstanceOf(AppException.class)
                .hasMessageContaining("Use either root or q");
        assertThatThrownBy(() -> service.getGraph("missing", null, 1, 10))
                .isInstanceOf(AppException.class)
                .hasMessageContaining("Knowledge ingredient not found");
    }

    private static KnowledgeIngredient ingredient(String name, String alternative, Double ratio) {
        return KnowledgeIngredient.builder()
                .canonicalName(name)
                .name(name)
                .category("ingredient")
                .allergenFlags(List.of())
                .substitutions(alternative == null ? List.of() : List.of(
                        KnowledgeIngredient.Substitution.builder()
                                .alternative(alternative).context("recorded context").ratio(ratio).build()))
                .build();
    }

    private static KnowledgeIngredient legacyButterWithoutUseTags() {
        var authored = KnowledgeIngredientSeedCatalog.butter();
        var substitutions = authored.getSubstitutions().stream()
                .map(entry -> KnowledgeIngredient.Substitution.builder()
                        .alternative(entry.getAlternative())
                        .context(entry.getContext())
                        .ratio(entry.getRatio())
                        .build())
                .toList();
        return KnowledgeIngredient.builder()
                .canonicalName(authored.getCanonicalName())
                .name(authored.getName())
                .aliases(authored.getAliases())
                .category(authored.getCategory())
                .commonUnits(authored.getCommonUnits())
                .allergenFlags(authored.getAllergenFlags())
                .substitutions(substitutions)
                .isCommon(authored.getIsCommon())
                .build();
    }

    /** Exact public GPD relation payload captured read-only; ID is public but not the cross-environment key. */
    private static KnowledgeIngredient publicButterWithGheeRelation() {
        return KnowledgeIngredient.builder()
                .id("6afd5f0b3c6d3b37d144e64d")
                .canonicalName("butter")
                .name("Butter")
                .substitutions(new java.util.ArrayList<>(List.of(
                        KnowledgeIngredient.Substitution.builder()
                                .alternative("Ghee")
                                .context("for higher heat")
                                .ratio(1.0)
                                .build(),
                        KnowledgeIngredient.Substitution.builder()
                                .alternative("Coconut oil")
                                .context("vegan baking")
                                .ratio(1.0)
                                .build())))
                .build();
    }

    private static KnowledgeIngredient ingredientWithAlias(String canonicalName, String alias) {
        return KnowledgeIngredient.builder()
                .canonicalName(canonicalName)
                .name(canonicalName)
                .aliases(List.of(alias))
                .category("ingredient")
                .allergenFlags(List.of())
                .substitutions(List.of())
                .build();
    }
}
