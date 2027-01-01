package com.chefkix.culinary.features.knowledge.service;

import com.chefkix.culinary.features.knowledge.dto.PhotoSubstitutionRequest;
import com.chefkix.culinary.features.knowledge.entity.KnowledgeIngredient;
import com.chefkix.culinary.features.knowledge.repository.KnowledgeIngredientRepository;
import com.chefkix.culinary.features.knowledge.repository.KnowledgeTechniqueRepository;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.Test;

import java.util.List;
import java.util.Map;
import java.util.Objects;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;

class AdditionalPhotoSourceCoverageTest {
    private static List<KnowledgeIngredient> captured() throws Exception {
        var mapper = new ObjectMapper();
        try (var stream = Objects.requireNonNull(AdditionalPhotoSourceCoverageTest.class
                .getResourceAsStream("/m02/observed-ingredients-extended-20261226.json"))) {
            var result = new java.util.ArrayList<KnowledgeIngredient>();
            for (var node : mapper.readTree(stream).path("ingredients")) {
                result.add(mapper.treeToValue(node, KnowledgeIngredient.class));
            }
            return result;
        }
    }

    @Test
    void additionalSourcesBindOnlyToExactObservedRelations() throws Exception {
        record Key(String source, String target) {}
        var expected = Map.of(
                new Key("garlic", "Shallot"), "sshomestead.org",
                new Key("ginger", "Galangal"), "rainbowplantlife.com",
                new Key("lemon", "Rice vinegar"), "wholeheartedeats.com",
                new Key("mushrooms", "Eggplant"), "theguardian.com",
                new Key("onion", "Leek"), "bbcgoodfood.com",
                new Key("salmon", "Arctic char"), "tamu.edu",
                new Key("spinach", "Swiss chard"), "thekitchn.com",
                new Key("tofu", "Paneer"), "theflexitarian.co.uk");
        int checked = 0;
        for (var ingredient : captured()) {
            for (var edge : ingredient.getSubstitutions()) {
                var host = expected.get(new Key(ingredient.getCanonicalName(), edge.getAlternative()));
                if (host == null) continue;
                checked++;
                var sources = PhotoSubstitutionContextSources.forRelation(ingredient, edge);
                assertThat(sources).singleElement().satisfies(source -> {
                    assertThat(source.url()).contains(host);
                    assertThat(source.description()).contains("unverified");
                });
                var original = edge.getContext();
                edge.setContext("unverified new context");
                assertThat(PhotoSubstitutionContextSources.forRelation(ingredient, edge)).isEmpty();
                edge.setContext(original);
                var ratio = edge.getRatio();
                edge.setRatio(9.0);
                assertThat(PhotoSubstitutionContextSources.forRelation(ingredient, edge)).isEmpty();
                edge.setRatio(ratio);
            }
        }
        assertThat(checked).isEqualTo(expected.size());
    }

    @Test
    void aPaneerSourceDoesNotOverrideDietOrAllergenConstraints() throws Exception {
        var tofu = captured().stream().filter(i -> "tofu".equals(i.getCanonicalName())).findFirst().orElseThrow();
        var paneer = KnowledgeIngredient.builder().canonicalName("paneer").name("Paneer")
                .aliases(List.of()).allergenFlags(List.of("dairy"))
                .substitutions(List.of()).build();
        var repo = mock(KnowledgeIngredientRepository.class);
        when(repo.findAll()).thenReturn(List.of(tofu, paneer));
        var service = new KnowledgeGraphService(repo, mock(KnowledgeTechniqueRepository.class));
        var request = new PhotoSubstitutionRequest("Tofu", "", List.of("Tofu"), List.of(), List.of("vegan"));
        assertThat(service.resolvePhotoSubstitutions(request, List.of("milk")).candidates()).isEmpty();
    }

    @Test
    void lemonJuiceEvidenceDoesNotCertifyWholeLemonOrZest() throws Exception {
        var lemon = captured().stream().filter(i -> "lemon".equals(i.getCanonicalName())).findFirst().orElseThrow();
        var repo = mock(KnowledgeIngredientRepository.class);
        when(repo.findAll()).thenReturn(List.of(lemon));
        var service = new KnowledgeGraphService(repo, mock(KnowledgeTechniqueRepository.class));
        for (String requested : List.of("lemon", "lemon zest", " Lemon  Juice ")) {
            var request = new PhotoSubstitutionRequest(requested, "", List.of(requested), List.of(), List.of());
            var candidate = service.resolvePhotoSubstitutions(request, List.of()).candidates().stream()
                    .filter(c -> "Rice vinegar".equals(c.alternative())).findFirst().orElseThrow();
            if (requested.trim().equalsIgnoreCase("Lemon  Juice")) {
                assertThat(candidate.contextSources()).singleElement().satisfies(source ->
                        assertThat(source.url()).contains("wholeheartedeats.com"));
            } else {
                assertThat(candidate.contextSources()).isEmpty();
            }
        }
    }
}
