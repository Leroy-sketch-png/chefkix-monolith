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
    void juiceAndZestRecipeDoesNotEstablishWholeLemonSubstitution() {
        var lemon = KnowledgeIngredient.builder().canonicalName("lemon").name("Lemon")
                .aliases(List.of()).category("produce").commonUnits(List.of("whole", "tbsp juice", "tsp zest"))
                .allergenFlags(List.of()).substitutions(List.of(KnowledgeIngredient.Substitution.builder()
                        .alternative("Lime").context("general").ratio(1.0).build())).build();
        var edge = lemon.getSubstitutions().getFirst();
        assertThat(PhotoSubstitutionContextSources.forRelation(lemon, edge)).isEmpty();
        edge.setRatio(0.5);
        assertThat(PhotoSubstitutionContextSources.forRelation(lemon, edge)).isEmpty();
    }

    @Test
    void lemonLimeGuideIsBoundToTheObservedProduceRelationAndDisclosesLimits() {
        var lemon = KnowledgeIngredient.builder().canonicalName("lemon").name("Lemon")
                .aliases(List.of("fresh lemon", "lemon juice", "lemon zest")).category("produce")
                .commonUnits(List.of("whole", "tbsp juice", "tsp zest")).allergenFlags(List.of()).isCommon(true)
                .substitutions(List.of(KnowledgeIngredient.Substitution.builder()
                        .alternative("Lime").context("general").ratio(1.0).build())).build();
        var edge = lemon.getSubstitutions().getFirst();
        var sources = PhotoSubstitutionContextSources.forRelation(lemon, edge);
        assertThat(sources).hasSize(1);
        assertThat(sources.getFirst().kind()).isEqualTo("SUBSTITUTION_GUIDE");
        assertThat(sources.getFirst().url()).isEqualTo(
                "https://manoa.hawaii.edu/ctahr/pacificfoodguide/index.php/grown-from-the-ground/citrus-fruits/");
        assertThat(sources.getFirst().description()).contains("fish", "unverified");
        edge.setContext("preserving");
        assertThat(PhotoSubstitutionContextSources.forRelation(lemon, edge)).isEmpty();
        edge.setContext("general");
        edge.setRatio(0.5);
        assertThat(PhotoSubstitutionContextSources.forRelation(lemon, edge)).isEmpty();
        edge.setRatio(1.0);
        edge.setAlternative("Rice vinegar");
        assertThat(PhotoSubstitutionContextSources.forRelation(lemon, edge)).isEmpty();
        edge.setAlternative("Lime");
        lemon.setAllergenFlags(List.of("citrus"));
        assertThat(PhotoSubstitutionContextSources.forRelation(lemon, edge)).isEmpty();
    }

    @Test
    void lemonSourcesDoNotResolveTargetsOrOverrideConstraints() {
        var lemon = KnowledgeIngredient.builder().canonicalName("lemon").name("Lemon")
                .aliases(List.of("fresh lemon", "lemon juice", "lemon zest")).category("produce")
                .commonUnits(List.of("whole", "tbsp juice", "tsp zest")).allergenFlags(List.of()).isCommon(true)
                .substitutions(List.of(KnowledgeIngredient.Substitution.builder()
                        .alternative("Lime").context("general").ratio(1.0).build(),
                        KnowledgeIngredient.Substitution.builder()
                                .alternative("Rice vinegar").context("for acidity").ratio(0.5).build())).build();
        var lime = KnowledgeIngredient.builder().canonicalName("lime").name("Lime")
                .category("produce").allergenFlags(List.of()).build();
        var repo = mock(KnowledgeIngredientRepository.class);
        when(repo.findAll()).thenReturn(List.of(lemon, lime));
        var service = new KnowledgeGraphService(repo, mock(KnowledgeTechniqueRepository.class));
        var response = service.resolvePhotoSubstitutions(new PhotoSubstitutionRequest(
                "Lemon", "", List.of("Lemon"), List.of(), List.of()));
        assertThat(response.candidates()).hasSize(2);
        var limeCandidate = response.candidates().getFirst();
        assertThat(limeCandidate.targetResolved()).isTrue();
        assertThat(limeCandidate.contextSources()).extracting(source -> source.kind())
                .containsExactly("SUBSTITUTION_GUIDE");
        var vinegarCandidate = response.candidates().get(1);
        assertThat(vinegarCandidate.targetResolved()).isFalse();
        assertThat(vinegarCandidate.contextSources()).extracting(source -> source.url())
                .containsExactly("https://www.wholeheartedeats.com/lemon-juice-substitutes/");
        var constrained = service.resolvePhotoSubstitutions(new PhotoSubstitutionRequest(
                "Lemon", "", List.of("Lemon"), List.of("peanuts"), List.of()));
        assertThat(constrained.status()).isEqualTo("constraint_evidence_incomplete");
        assertThat(constrained.candidates()).isEmpty();
    }

    @Test
    void riceExamplesRequireExactRelationsAndDiscloseTheirLimitedUse() {
        var rice = KnowledgeIngredient.builder().canonicalName("rice").name("Rice")
                .category("grain").commonUnits(List.of("cup", "g", "oz")).allergenFlags(List.of())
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
        cauliflower.setContext("raw grain");
        quinoa.setRatio(2.0);
        assertThat(PhotoSubstitutionContextSources.forRelation(rice, cauliflower)).isEmpty();
        assertThat(PhotoSubstitutionContextSources.forRelation(rice, quinoa)).isEmpty();
    }
}
