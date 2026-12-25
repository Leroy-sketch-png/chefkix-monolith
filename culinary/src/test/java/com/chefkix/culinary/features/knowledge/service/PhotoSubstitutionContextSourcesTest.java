package com.chefkix.culinary.features.knowledge.service;

import com.chefkix.culinary.features.knowledge.dto.PhotoSubstitutionRequest;
import com.chefkix.culinary.features.knowledge.entity.KnowledgeIngredient;
import com.chefkix.culinary.features.knowledge.repository.KnowledgeIngredientRepository;
import com.chefkix.culinary.features.knowledge.repository.KnowledgeTechniqueRepository;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.Test;

import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;

class PhotoSubstitutionContextSourcesTest {
    @Test
    void detectorExamplesKeepTheirSourceScopeExplicit() {
        var chili = DetectorGraphCatalog.EXAMPLES.stream()
                .filter(entry -> entry.source().equals("chili") && entry.target().equals("dried bird eye chillies"))
                .findFirst().orElseThrow().reference();
        assertThat(chili.url()).isEqualTo("https://foodwishes.blogspot.com/2016/06/thai-style-sweet-chili-sauce-nam-jim.html");
        assertThat(chili.description()).contains("specific variety, heat and quantity remain unverified");
        var oyster = DetectorGraphCatalog.EXAMPLES.stream()
                .filter(entry -> entry.source().equals("oyster") && entry.target().equals("mushrooms"))
                .findFirst().orElseThrow().reference();
        assertThat(oyster.description()).contains("steamed soufflé", "Baking and the sauce are not verified");
    }

    @Test
    void additionalLegacySourcesAreBoundToTheirExactPairs() {
        record Pair(String name, String display, String category, List<String> units, List<String> allergens,
                    String alternative, String context, double ratio, String urlPart) {}
        var pairs = List.of(
                new Pair("garlic", "Garlic", "produce", List.of("cloves", "heads", "tsp minced"), List.of(),
                        "Shallot", "in sauteing", 1.5, "tilda.com"),
                new Pair("ginger", "Ginger", "produce", List.of("piece", "tbsp grated", "tsp ground"), List.of(),
                        "Galangal", "in thai cooking", 1, "fullofplants.com"),
                new Pair("mushrooms", "Mushrooms", "produce", List.of("g", "cups sliced"), List.of(),
                        "Shiitake mushrooms", "for umami", 1, "jackslobodian.com"),
                new Pair("mushrooms", "Mushrooms", "produce", List.of("g", "cups sliced"), List.of(),
                        "Eggplant", "for texture", 1, "nofusskitchen.com"),
                new Pair("tofu", "Tofu", "protein", List.of("blocks", "g"), List.of("soy"),
                        "Paneer", "non-vegan", 1, "delscookingtwist.com"),
                new Pair("bell pepper", "Bell Pepper", "produce", List.of("whole", "cups sliced"), List.of(),
                        "Poblano pepper", "for mild heat", 1, "baileyfarmsinc.com"),
                new Pair("onion", "Onion", "produce", List.of("whole", "cups diced"), List.of(),
                        "Shallot", "general", 1.5, "k-state.edu"),
                new Pair("onion", "Onion", "produce", List.of("whole", "cups diced"), List.of(),
                        "Leek", "in soups", 1, "ndsu.edu"),
                new Pair("salmon", "Salmon", "protein", List.of("g", "fillets"), List.of("fish"),
                        "Trout", "similar flavor", 1, "wcrf-uk.org"),
                new Pair("eggs", "Eggs", "protein", List.of("whole", "large"), List.of("eggs"),
                        "Flax egg (1 tbsp ground flax + 3 tbsp water)", "in baking", 1, "tufts.edu"),
                new Pair("eggs", "Eggs", "protein", List.of("whole", "large"), List.of("eggs"),
                        "Aquafaba (3 tbsp)", "for whipping", 1, "tufts.edu"),
                new Pair("spinach", "Spinach", "produce", List.of("g", "cups", "bunches"), List.of(),
                        "Swiss chard", "in cooking", 1, "extension.wisc.edu"),
                new Pair("spinach", "Spinach", "produce", List.of("g", "cups", "bunches"), List.of(),
                        "Kale", "general", 1, "americastestkitchen.com"),
                new Pair("tofu", "Tofu", "protein", List.of("blocks", "g"), List.of("soy"),
                        "Tempeh", "for firmer texture", 1, "escoffier.edu"),
                new Pair("ginger", "Ginger", "produce", List.of("piece", "tbsp grated", "tsp ground"), List.of(),
                        "Ground ginger", "in baking", 0.25, "exploratorium.edu"),
                new Pair("salmon", "Salmon", "protein", List.of("g", "fillets"), List.of("fish"),
                        "Arctic char", "premium swap", 1, "extension.rwfm.tamu.edu"),
                new Pair("shrimp", "Shrimp", "protein", List.of("g", "pieces"), List.of("shellfish"),
                        "Scallops", "for similar texture", 0.75, "static.pcrichard.com"));
        for (var pair : pairs) {
            var edge = KnowledgeIngredient.Substitution.builder().alternative(pair.alternative())
                    .context(pair.context()).ratio(pair.ratio()).build();
            var ingredient = KnowledgeIngredient.builder().canonicalName(pair.name()).name(pair.display())
                    .category(pair.category()).commonUnits(pair.units()).allergenFlags(pair.allergens())
                    .isCommon(true).substitutions(List.of(edge)).build();
            assertThat(PhotoSubstitutionContextSources.forRelation(ingredient, edge))
                    .singleElement().satisfies(source -> assertThat(source.url()).contains(pair.urlPart()));
            edge.setContext("unreviewed context");
            assertThat(PhotoSubstitutionContextSources.forRelation(ingredient, edge)).isEmpty();
            edge.setContext(pair.context());
            edge.setRatio(9.0);
            assertThat(PhotoSubstitutionContextSources.forRelation(ingredient, edge)).isEmpty();
        }
    }

    @Test
    void riceExamplesAreBoundToTheExactSeededPairs() {
        var rice = KnowledgeIngredient.builder().canonicalName("rice").name("Rice").category("grain")
                .commonUnits(List.of("cup", "g", "oz")).allergenFlags(List.of())
                .substitutions(List.of(
                        KnowledgeIngredient.Substitution.builder().alternative("cauliflower rice")
                                .context("low-carb alternative").ratio(1.0).build(),
                        KnowledgeIngredient.Substitution.builder().alternative("quinoa")
                                .context("higher protein, similar cooking method").ratio(1.0).build())).build();
        var cauliflower = rice.getSubstitutions().get(0);
        var quinoa = rice.getSubstitutions().get(1);
        assertThat(PhotoSubstitutionContextSources.forRelation(rice, cauliflower)).extracting(source -> source.url())
                .containsExactly("https://extension.oregonstate.edu/imported-publication/sauteed-cauliflower-rice");
        assertThat(PhotoSubstitutionContextSources.forRelation(rice, quinoa)).extracting(source -> source.url())
                .containsExactly("https://nutritionsource.hsph.harvard.edu/food-features/quinoa/");
        cauliflower.setContext("raw salad");
        quinoa.setRatio(2.0);
        assertThat(PhotoSubstitutionContextSources.forRelation(rice, cauliflower)).isEmpty();
        assertThat(PhotoSubstitutionContextSources.forRelation(rice, quinoa)).isEmpty();
    }

    @Test
    void chickenExamplesRequireTheExactSeededRelationAndDiscloseTheirScope() {
        var chicken = KnowledgeIngredient.builder().canonicalName("chicken").name("Chicken")
                .aliases(List.of("chicken breast", "chicken thigh", "chicken drumstick", "whole chicken", "chicken leg"))
                .category("protein").commonUnits(List.of("piece", "lb", "g", "kg", "oz"))
                .allergenFlags(List.of()).substitutions(List.of(
                        KnowledgeIngredient.Substitution.builder().alternative("tofu")
                                .context("vegetarian alternative, press well").ratio(1.0).build(),
                        KnowledgeIngredient.Substitution.builder().alternative("turkey")
                                .context("leaner, similar cooking times").ratio(1.0).build())).build();
        var tofu = chicken.getSubstitutions().get(0);
        var turkey = chicken.getSubstitutions().get(1);
        assertThat(PhotoSubstitutionContextSources.forRelation(chicken, tofu))
                .extracting(source -> source.url()).containsExactly("https://dh.mit.edu/recipes/868/");
        assertThat(PhotoSubstitutionContextSources.forRelation(chicken, turkey))
                .extracting(source -> source.url()).containsExactly(
                        "https://www.nutrition.va.gov/NUTRITION/docs/Recipes/MainDishes/Rosemary-Chicken-Salad-Sandwiches2020.pdf");
        tofu.setContext("raw salad");
        turkey.setRatio(2.0);
        assertThat(PhotoSubstitutionContextSources.forRelation(chicken, tofu)).isEmpty();
        assertThat(PhotoSubstitutionContextSources.forRelation(chicken, turkey)).isEmpty();
    }

    private KnowledgeIngredient garlic() {
        return KnowledgeIngredient.builder().canonicalName("garlic").name("Garlic")
                .aliases(List.of("ail", "ajo", "toi")).category("produce")
                .commonUnits(List.of("cloves", "heads", "tsp minced")).allergenFlags(List.of())
                .substitutions(List.of(KnowledgeIngredient.Substitution.builder()
                        .alternative("Garlic powder").context("general")
                        .ratio(0.25).build())).build();
    }

    @Test
    void exposesSeparatelyAttributedSourcesOnTheExactGraphCandidate() throws Exception {
        var repo = mock(KnowledgeIngredientRepository.class);
        var garlic = garlic();
        when(repo.findAll()).thenReturn(List.of(garlic));
        var service = new KnowledgeGraphService(repo, mock(KnowledgeTechniqueRepository.class));
        var response = service.resolvePhotoSubstitutions(new PhotoSubstitutionRequest(
                "Garlic", "", List.of("Garlic"), List.of(), List.of()));
        var sources = response.candidates().getFirst().contextSources();
        assertThat(sources).extracting(source -> source.kind())
                .containsExactly("SUBSTITUTION_GUIDE", "RECIPE_EXAMPLE");
        var json = new ObjectMapper().valueToTree(response);
        assertThat(json.at("/candidates/0/contextSources/0/url").asText())
                .startsWith("https://www.ndsu.edu/");
        assertThat(json.at("/candidates/0/contextSources/1/url").asText())
                .startsWith("https://brunswick.ces.ncsu.edu/");
        assertThat(garlic.getSubstitutions().getFirst().getCulinaryUses()).isNull();
    }

    @Test
    void refusesEditedDuplicateOrUnrelatedRelations() {
        var edited = garlic();
        edited.getSubstitutions().getFirst().setContext("for soup");
        assertThat(PhotoSubstitutionContextSources.forRelation(edited, edited.getSubstitutions().getFirst())).isEmpty();
        var duplicate = garlic();
        var edge = duplicate.getSubstitutions().getFirst();
        duplicate.setSubstitutions(List.of(edge, edge.toBuilder().build()));
        assertThat(PhotoSubstitutionContextSources.forRelation(duplicate, edge)).isEmpty();
        var unrelated = garlic();
        unrelated.setCanonicalName("onion");
        assertThat(PhotoSubstitutionContextSources.forRelation(unrelated, unrelated.getSubstitutions().getFirst())).isEmpty();
        assertThat(PhotoSubstitutionContextSources.forRelation(garlic(), edge)).isEmpty();
    }

    @Test
    void constraintsStillWithholdCandidatesAndTheirSources() {
        var repo = mock(KnowledgeIngredientRepository.class);
        when(repo.findAll()).thenReturn(List.of(garlic()));
        var service = new KnowledgeGraphService(repo, mock(KnowledgeTechniqueRepository.class));
        var response = service.resolvePhotoSubstitutions(new PhotoSubstitutionRequest(
                "Garlic", "", List.of("Garlic"), List.of("peanuts"), List.of()));
        assertThat(response.status()).isEqualTo("constraint_evidence_incomplete");
        assertThat(response.candidates()).isEmpty();
    }

    @Test
    void tomatoExampleIsBoundToTheObservedCookingRelation() {
        var tomato = KnowledgeIngredient.builder().canonicalName("tomato").name("Tomato")
                .aliases(List.of("tomate")).category("produce")
                .commonUnits(List.of("whole", "cups diced", "can (400g)")).allergenFlags(List.of())
                .substitutions(List.of(KnowledgeIngredient.Substitution.builder()
                        .alternative("Canned tomatoes").context("in cooking").ratio(1.0).build())).build();
        var edge = tomato.getSubstitutions().getFirst();
        assertThat(PhotoSubstitutionContextSources.forRelation(tomato, edge))
                .extracting(source -> source.url())
                .containsExactly("https://extension.colostate.edu/resource/how-to-use-tomatoes/");
        edge.setContext("raw salad");
        assertThat(PhotoSubstitutionContextSources.forRelation(tomato, edge)).isEmpty();
    }

    @Test
    void genericLemonRelationsCannotUseJuiceOrCurdExamplesAsPairEvidence() {
        var lemon = KnowledgeIngredient.builder().canonicalName("lemon").name("Lemon")
                .aliases(List.of()).category("produce").commonUnits(List.of("whole", "tbsp juice", "tsp zest"))
                .allergenFlags(List.of()).isCommon(true).substitutions(List.of(
                        KnowledgeIngredient.Substitution.builder().alternative("Lime").context("general").ratio(1.0).build(),
                        KnowledgeIngredient.Substitution.builder().alternative("Rice vinegar").context("for acidity").ratio(0.5).build())).build();
        for (var edge : lemon.getSubstitutions()) {
            assertThat(PhotoSubstitutionContextSources.forRelation(lemon, edge)).isEmpty();
        }
    }
}
