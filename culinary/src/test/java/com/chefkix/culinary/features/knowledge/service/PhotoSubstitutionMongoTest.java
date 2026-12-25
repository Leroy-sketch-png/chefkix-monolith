package com.chefkix.culinary.features.knowledge.service;

import com.chefkix.culinary.features.knowledge.controller.KnowledgeGraphController;
import com.chefkix.culinary.features.knowledge.dto.PhotoSubstitutionRequest;
import com.chefkix.culinary.features.knowledge.entity.KnowledgeIngredient;
import com.chefkix.culinary.features.knowledge.repository.KnowledgeIngredientRepository;
import com.chefkix.culinary.features.knowledge.repository.KnowledgeTechniqueRepository;
import com.chefkix.identity.api.ProfileProvider;
import com.mongodb.client.MongoClients;
import org.bson.Document;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfSystemProperty;
import org.springframework.data.mongodb.core.MongoTemplate;
import org.springframework.data.mongodb.repository.support.MongoRepositoryFactory;
import org.springframework.http.MediaType;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.security.oauth2.server.resource.authentication.JwtAuthenticationToken;
import org.springframework.security.web.method.annotation.AuthenticationPrincipalArgumentResolver;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;

import java.util.ArrayList;
import java.util.List;
import java.util.Optional;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

/** Opt-in test. Run only against a disposable loopback Mongo instance. */
@EnabledIfSystemProperty(named = "memberPhotoTestMongoPort", matches = "[0-9]{4,5}")
class PhotoSubstitutionMongoTest {
    @Test
    void seededGraphReturnsSourcesWithoutChangingStoredDocuments() throws Exception {
        int port = Integer.parseInt(System.getProperty("memberPhotoTestMongoPort"));
        if (port <= 1024 || port == 27017 || port > 65535) {
            throw new IllegalArgumentException("Use a nondefault disposable loopback Mongo port");
        }
        String database = "ck_member_photo_" + UUID.randomUUID().toString().replace("-", "");
        try (var mongo = MongoClients.create("mongodb://127.0.0.1:" + port + "/?serverSelectionTimeoutMS=3000")) {
            try {
                var template = new MongoTemplate(mongo, database);
                var factory = new MongoRepositoryFactory(template);
                var ingredients = factory.getRepository(KnowledgeIngredientRepository.class);
                var techniques = factory.getRepository(KnowledgeTechniqueRepository.class);
                new KnowledgeGraphSeeder(ingredients, techniques).seed();
                // Reproduce the observed local legacy record, which differs from the current seed.
                var garlic = ingredients.findByCanonicalName("garlic").orElseThrow();
                garlic.setAliases(List.of("ail", "ajo", "toi"));
                garlic.setCommonUnits(List.of("cloves", "heads", "tsp minced"));
                garlic.setSubstitutions(List.of(
                        KnowledgeIngredient.Substitution.builder().alternative("Garlic powder").context("general").ratio(0.25).build(),
                        KnowledgeIngredient.Substitution.builder().alternative("Shallot").context("in sauteing").ratio(1.5).build()));
                ingredients.save(garlic);
                var tomato = ingredients.findByCanonicalName("tomato").orElseThrow();
                tomato.setAliases(List.of("tomate"));
                tomato.setCommonUnits(List.of("whole", "cups diced", "can (400g)"));
                tomato.setSubstitutions(List.of(KnowledgeIngredient.Substitution.builder()
                        .alternative("Canned tomatoes").context("in cooking").ratio(1.0).build()));
                ingredients.save(tomato);
                var lemon = ingredients.findByCanonicalName("lemon").orElseThrow();
                lemon.setAliases(List.of());
                lemon.setCommonUnits(List.of("whole", "tbsp juice", "tsp zest"));
                lemon.setSubstitutions(List.of(
                        KnowledgeIngredient.Substitution.builder().alternative("Lime").context("general").ratio(1.0).build(),
                        KnowledgeIngredient.Substitution.builder().alternative("Rice vinegar").context("for acidity").ratio(0.5).build()));
                ingredients.save(lemon);
                var collection = mongo.getDatabase(database).getCollection("kg_ingredients");
                List<Document> before = collection.find().sort(new Document("_id", 1)).into(new ArrayList<>());
                assertThat(before).isNotEmpty();

                var service = new KnowledgeGraphService(ingredients, techniques);
                var result = service.resolvePhotoSubstitutions(new PhotoSubstitutionRequest(
                        "Garlic", "", List.of("Garlic"), List.of(), List.of()));
                assertThat(result.status()).isEqualTo("recommendations");
                assertThat(result.candidates()).extracting(candidate -> candidate.alternative())
                        .containsExactly("Garlic powder", "Shallot");
                assertThat(result.candidates().getFirst().contextSources()).hasSize(2);
                assertThat(result.candidates().get(1).contextSources()).extracting(source -> source.url())
                        .containsExactly("https://www.tilda.com/en-ie/blog/ingredient-guide/a-guide-to-garlic/");
                var tomatoResult = service.resolvePhotoSubstitutions(new PhotoSubstitutionRequest(
                        "Tomato", "", List.of("Tomato"), List.of(), List.of()));
                assertThat(tomatoResult.candidates()).hasSize(1);
                assertThat(tomatoResult.candidates().getFirst().contextSources()).hasSize(1);
                var lemonResult = service.resolvePhotoSubstitutions(new PhotoSubstitutionRequest(
                        "Lemon", "", List.of("Lemon"), List.of(), List.of()));
                assertThat(lemonResult.candidates()).hasSize(2).allSatisfy(candidate ->
                        assertThat(candidate.contextSources()).isEmpty());
                var chickenResult = service.resolvePhotoSubstitutions(new PhotoSubstitutionRequest(
                        "Chicken", "", List.of("Chicken"), List.of(), List.of()));
                assertThat(chickenResult.candidates()).extracting(candidate -> candidate.alternative())
                        .containsExactly("tofu", "turkey");
                assertThat(chickenResult.candidates()).allSatisfy(candidate ->
                        assertThat(candidate.contextSources()).hasSize(1));

                var constrained = service.resolvePhotoSubstitutions(new PhotoSubstitutionRequest(
                        "Garlic", "", List.of("Garlic"), List.of("peanuts"), List.of()));
                assertThat(constrained.candidates()).isEmpty();

                // Exercise the actual controller, JSON serialization and Mongo-backed service.
                // The identity provider is a test double with an explicitly empty saved profile.
                var profiles = mock(ProfileProvider.class);
                when(profiles.findAllergenFlags("member-test")).thenReturn(Optional.of(List.of()));
                var mvc = MockMvcBuilders.standaloneSetup(new KnowledgeGraphController(service, profiles))
                        .setCustomArgumentResolvers(new AuthenticationPrincipalArgumentResolver()).build();
                var jwt = Jwt.withTokenValue("test-token").header("alg", "none").subject("member-test").build();
                SecurityContextHolder.getContext().setAuthentication(new JwtAuthenticationToken(jwt));
                try {
                    for (var example : List.of(
                            List.of("Garlic", "Garlic powder", "https://www.ndsu.edu/agriculture/extension/publications/ingredient-substitutions"),
                            List.of("Tomato", "Canned tomatoes", "https://extension.colostate.edu/resource/how-to-use-tomatoes/"))) {
                        String body = """
                                {"ingredientToReplace":"%s","dishName":"","dishIngredients":["%s"],
                                 "allergenConstraints":[],"dietaryConstraints":[]}
                                """.formatted(example.get(0), example.get(0));
                        mvc.perform(post("/knowledge/substitutions/from-photo")
                                        .contentType(MediaType.APPLICATION_JSON).content(body))
                                .andExpect(status().isOk())
                                .andExpect(jsonPath("$.data.status").value("recommendations"))
                                .andExpect(jsonPath("$.data.candidates[0].alternative").value(example.get(1)))
                                .andExpect(jsonPath("$.data.candidates[0].contextSources[0].url").value(example.get(2)));
                    }
                    mvc.perform(post("/knowledge/substitutions/from-photo")
                                    .contentType(MediaType.APPLICATION_JSON)
                                    .content("""
                                            {"ingredientToReplace":"Lemon","dishName":"","dishIngredients":["Lemon"],
                                             "allergenConstraints":[],"dietaryConstraints":[]}
                                            """))
                            .andExpect(status().isOk())
                            .andExpect(jsonPath("$.data.candidates[0].contextSources").isEmpty())
                            .andExpect(jsonPath("$.data.candidates[1].contextSources").isEmpty());
                    when(profiles.findAllergenFlags("member-test")).thenReturn(Optional.empty());
                    mvc.perform(post("/knowledge/substitutions/from-photo")
                                    .contentType(MediaType.APPLICATION_JSON)
                                    .content("""
                                            {"ingredientToReplace":"Garlic","dishName":"","dishIngredients":["Garlic"],
                                             "allergenConstraints":[],"dietaryConstraints":[]}
                                            """))
                            .andExpect(status().isOk())
                            .andExpect(jsonPath("$.data.status").value("allergen_profile_unavailable"))
                            .andExpect(jsonPath("$.data.candidates").isEmpty());
                } finally {
                    SecurityContextHolder.clearContext();
                }
                List<Document> after = collection.find().sort(new Document("_id", 1)).into(new ArrayList<>());
                assertThat(after).isEqualTo(before);
            } finally {
                mongo.getDatabase(database).drop();
            }
        }
    }
}
