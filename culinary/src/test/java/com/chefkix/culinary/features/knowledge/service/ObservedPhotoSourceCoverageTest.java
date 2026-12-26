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
import java.util.Set;
import java.util.stream.Collectors;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;

class ObservedPhotoSourceCoverageTest {
    private static KnowledgeIngredient.Substitution edge(String alternative, String context, double ratio) {
        return KnowledgeIngredient.Substitution.builder().alternative(alternative).context(context).ratio(ratio).build();
    }

    private static KnowledgeIngredient eggs() {
        return KnowledgeIngredient.builder().canonicalName("eggs").name("Eggs").category("protein")
                .aliases(List.of("chicken egg", "egg", "free-range egg", "large egg"))
                .commonUnits(List.of("whole", "large")).allergenFlags(List.of("eggs")).isCommon(true)
                .substitutions(List.of(edge("Flax egg (1 tbsp ground flax + 3 tbsp water)", "in baking", 1.0),
                        edge("Aquafaba (3 tbsp)", "for whipping", 1.0))).build();
    }

    private static KnowledgeIngredient spinach() {
        return KnowledgeIngredient.builder().canonicalName("spinach").name("Spinach").category("produce")
                .aliases(List.of()).commonUnits(List.of("g", "cups", "bunches")).allergenFlags(List.of()).isCommon(true)
                .substitutions(List.of(edge("Kale", "general", 1.0))).build();
    }

    private static KnowledgeIngredient tofu() {
        return KnowledgeIngredient.builder().canonicalName("tofu").name("Tofu").category("protein")
                .aliases(List.of("bean curd", "dau hu")).commonUnits(List.of("blocks", "g"))
                .allergenFlags(List.of("soy")).isCommon(true)
                .substitutions(List.of(edge("Tempeh", "for firmer texture", 1.0))).build();
    }

    @Test
    void exactObservedRelationsHaveScopedSources() {
        var eggs = eggs();
        for (var edge : eggs.getSubstitutions()) {
            var sources = PhotoSubstitutionContextSources.forRelation(eggs, edge);
            assertThat(sources).hasSize(1);
            assertThat(sources.getFirst().url()).contains("wisc.edu");
            assertThat(sources.getFirst().description()).contains("unverified");
        }
        var spinach = spinach();
        var tofu = tofu();
        assertThat(PhotoSubstitutionContextSources.forRelation(spinach, spinach.getSubstitutions().getFirst()))
                .extracting(source -> source.url()).containsExactly("https://reallifegoodfood.umn.edu/vegetables/kale");
        assertThat(PhotoSubstitutionContextSources.forRelation(tofu, tofu.getSubstitutions().getFirst()))
                .extracting(source -> source.url()).containsExactly(
                        "https://www.escoffier.edu/blog/recipes/how-to-adapt-recipes-for-dietary-restrictions/");
    }

    @Test
    void changesToIdentityContextOrEvidenceDoNotInheritTheSource() {
        var changed = tofu();
        var edge = changed.getSubstitutions().getFirst();
        changed.setAllergenFlags(List.of());
        assertThat(PhotoSubstitutionContextSources.forRelation(changed, edge)).isEmpty();
        changed.setAllergenFlags(List.of("soy"));
        edge.setContext("raw salad");
        assertThat(PhotoSubstitutionContextSources.forRelation(changed, edge)).isEmpty();
        edge.setContext("for firmer texture");
        edge.setRatio(2.0);
        assertThat(PhotoSubstitutionContextSources.forRelation(changed, edge)).isEmpty();
        edge.setRatio(1.0);
        edge.setMemberCatalogVersion("another-source");
        assertThat(PhotoSubstitutionContextSources.forRelation(changed, edge)).isEmpty();
        edge.setMemberCatalogVersion(null);
        changed.setSubstitutions(List.of(edge, edge.toBuilder().build()));
        assertThat(PhotoSubstitutionContextSources.forRelation(changed, edge)).isEmpty();
        assertThat(PhotoSubstitutionContextSources.forRelation(tofu(), edge)).isEmpty();
    }

    @Test
    void doesNotAssignSourcesToOtherAlternativesOrDirections() {
        var spinach = spinach();
        var edge = spinach.getSubstitutions().getFirst();
        edge.setAlternative("Swiss chard");
        assertThat(PhotoSubstitutionContextSources.forRelation(spinach, edge)).isEmpty();
        var eggs = eggs();
        eggs.setCanonicalName("flax");
        assertThat(PhotoSubstitutionContextSources.forRelation(eggs, eggs.getSubstitutions().getFirst())).isEmpty();
    }

    @Test
    void additionalObservedRelationsRequireTheirExactMetadata() {
        record Example(String canonical, String name, String category, List<String> aliases, List<String> units,
                       List<String> allergens, String alternative, String context, double ratio, String host) {}
        var examples = List.of(
                new Example("bell pepper", "Bell Pepper", "produce", List.of("capsicum", "sweet pepper"),
                        List.of("whole", "cups sliced"), List.of(), "Poblano pepper", "for mild heat", 1.0, "cookingclassy.com"),
                new Example("ginger", "Ginger", "produce", List.of("fresh ginger", "ginger root", "gung", "jengibre", "minced ginger"),
                        List.of("piece", "tbsp grated", "tsp ground"), List.of(), "Ground ginger", "in baking", 0.25, "thespicehouse.com"),
                new Example("onion", "Onion", "produce", List.of("brown onion", "red onion", "sweet onion", "white onion", "yellow onion"),
                        List.of("whole", "cups diced"), List.of(), "Shallot", "general", 1.5, "blog.suvie.com"),
                new Example("salmon", "Salmon", "protein", List.of("salmon fillet"), List.of("g", "fillets"),
                        List.of("fish"), "Trout", "similar flavor", 1.0, "bbcgoodfood.com"),
                new Example("shrimp", "Shrimp", "protein", List.of("prawns", "tom"), List.of("g", "pieces"),
                        List.of("shellfish"), "Scallops", "for similar texture", 0.75, "static.pcrichard.com"),
                new Example("mushrooms", "Mushrooms", "produce", List.of("button mushrooms", "champignon", "mushroom"),
                        List.of("g", "cups sliced"), List.of(), "Shiitake mushrooms", "for umami", 1.0, "veteranshealthlibrary.va.gov"));
        for (var e : examples) {
            var edge = edge(e.alternative(), e.context(), e.ratio());
            var ingredient = KnowledgeIngredient.builder().canonicalName(e.canonical()).name(e.name())
                    .category(e.category()).aliases(e.aliases()).commonUnits(e.units()).allergenFlags(e.allergens())
                    .isCommon(true).substitutions(List.of(edge)).build();
            assertThat(PhotoSubstitutionContextSources.forRelation(ingredient, edge))
                    .extracting(source -> source.url()).singleElement().asString().contains(e.host());
            ingredient.setAliases(List.of("changed identity"));
            assertThat(PhotoSubstitutionContextSources.forRelation(ingredient, edge)).isEmpty();
        }
    }

    @Test
    void sourceBindingsMatchTheCapturedPublicGraphMetadata() throws Exception {
        var expected = Map.ofEntries(
                Map.entry("bell pepper", Set.of("Poblano pepper")),
                Map.entry("eggs", Set.of("Flax egg (1 tbsp ground flax + 3 tbsp water)", "Aquafaba (3 tbsp)")),
                Map.entry("ginger", Set.of("Ground ginger", "Galangal")), Map.entry("lemon", Set.of("Lime", "Rice vinegar")),
                Map.entry("mushrooms", Set.of("Shiitake mushrooms", "Eggplant")), Map.entry("onion", Set.of("Shallot", "Leek")),
                Map.entry("salmon", Set.of("Trout", "Arctic char")), Map.entry("shrimp", Set.of("Scallops")),
                Map.entry("spinach", Set.of("Kale", "Swiss chard")), Map.entry("tofu", Set.of("Tempeh", "Paneer")));
        var mapper = new ObjectMapper();
        try (var stream = Objects.requireNonNull(getClass().getResourceAsStream("/m02/observed-ingredients-20261226.json"))) {
            var ingredients = mapper.readTree(stream).path("ingredients");
            assertThat(ingredients.size()).isEqualTo(expected.size());
            for (var node : ingredients) {
                var ingredient = mapper.treeToValue(node, KnowledgeIngredient.class);
                var sourced = ingredient.getSubstitutions().stream()
                        .filter(edge -> !PhotoSubstitutionContextSources.forRelation(ingredient, edge).isEmpty())
                        .map(KnowledgeIngredient.Substitution::getAlternative).collect(Collectors.toSet());
                assertThat(sourced).as(ingredient.getCanonicalName())
                        .isEqualTo(expected.get(ingredient.getCanonicalName()));
            }
        }
    }

    @Test
    void aSourceNoteCannotOverrideSavedAllergenConstraints() {
        var tofu = tofu();
        var tempeh = KnowledgeIngredient.builder().canonicalName("tempeh").name("Tempeh")
                .aliases(List.of()).allergenFlags(List.of("soy")).substitutions(List.of()).build();
        var repo = mock(KnowledgeIngredientRepository.class);
        when(repo.findAll()).thenReturn(List.of(tofu, tempeh));
        var service = new KnowledgeGraphService(repo, mock(KnowledgeTechniqueRepository.class));
        var request = new PhotoSubstitutionRequest("Tofu", "", List.of("Tofu"), List.of(), List.of());
        var ordinary = service.resolvePhotoSubstitutions(request);
        assertThat(ordinary.candidates()).hasSize(1);
        assertThat(ordinary.candidates().getFirst().contextSources()).hasSize(1);
        var restricted = service.resolvePhotoSubstitutions(request, List.of("soy"));
        assertThat(restricted.status()).isEqualTo("no_candidates_after_filter");
        assertThat(restricted.blockedCount()).isEqualTo(1);
        assertThat(restricted.candidates()).isEmpty();
    }
}
