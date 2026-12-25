package com.chefkix.culinary.features.knowledge.service;

import com.chefkix.culinary.features.knowledge.dto.PhotoSubstitutionRequest;
import com.chefkix.culinary.features.knowledge.entity.KnowledgeIngredient;
import com.chefkix.culinary.features.knowledge.repository.KnowledgeIngredientRepository;
import com.chefkix.culinary.features.knowledge.repository.KnowledgeTechniqueRepository;
import com.mongodb.client.MongoClients;
import org.bson.Document;
import org.junit.jupiter.api.condition.EnabledIfSystemProperty;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;
import org.springframework.data.mongodb.core.MongoTemplate;
import org.springframework.data.mongodb.repository.support.MongoRepositoryFactory;

import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;

@EnabledIfSystemProperty(named = "memberPhotoTestMongoPort", matches = "[0-9]+")
class DetectorGraphProvisionerMongoTest {
    private static final List<String> LABELS = List.of(
            "apple", "banana", "beef", "bell pepper", "cabbage", "carrot",
            "chicken", "chili", "crab", "egg", "eggplant", "garlic",
            "ginger", "jalapeno", "kiwi", "lemon", "lettuce", "mango",
            "mushroom", "onion", "oyster", "pea", "pork", "potato",
            "rice", "salmon", "shrimp", "spinach", "tofu", "tomato");

    @ParameterizedTest
    @ValueSource(strings = {"empty", "legacy", "collision"})
    void verify(String scenario) throws Exception {
        int port = Integer.parseInt(System.getProperty("memberPhotoTestMongoPort"));
        if (port <= 1024 || port == 27017 || port > 65535) throw new IllegalArgumentException("Disposable Mongo only");
        String database = "detector_" + UUID.randomUUID().toString().replace("-", "");
        try (var mongo = MongoClients.create("mongodb://127.0.0.1:" + port + "/?serverSelectionTimeoutMS=3000")) {
            try {
                var template = new MongoTemplate(mongo, database);
                var factory = new MongoRepositoryFactory(template);
                var repo = factory.getRepository(KnowledgeIngredientRepository.class);
                var techniques = factory.getRepository(KnowledgeTechniqueRepository.class);
                if ("legacy".equals(scenario)) {
                    try (var input = getClass().getResourceAsStream("/kg-legacy-92-20261225.json")) {
                        String fixture = new String(input.readAllBytes(), StandardCharsets.UTF_8);
                        template.getCollection("kg_ingredients").insertMany(Document.parse("{nodes:" + fixture + "}")
                                .getList("nodes", Document.class));
                    }
                }
                var base = new KnowledgeGraphSeeder(repo, techniques);
                base.seed();
                var repair = new DetectorGraphProvisioner(repo);
                if ("collision".equals(scenario)) {
                    repo.insert(KnowledgeIngredient.builder().canonicalName("other").name("Other")
                            .aliases(List.of("granny smith apple", "pea")).substitutions(List.of(
                                    KnowledgeIngredient.Substitution.builder().alternative("not food").build())).build());
                    repair.provision();
                    assertThat(repo.findByCanonicalName("kiwi")).isEmpty();
                    assertThat(repo.findByCanonicalName("pea")).isEmpty();
                    assertThat(repo.findByCanonicalName("not food")).isEmpty();
                    assertThat(repo.findByCanonicalName("galangal")).isEmpty();
                    return;
                }
                repair.provision();
                var first = repo.findAll();
                base.seed();
                repair.provision();
                assertThat(repo.findAll()).containsExactlyInAnyOrderElementsOf(first);
                var index = new KnowledgeIngredientIdentityIndex(first);
                assertThat(index.ambiguousKeys()).isEmpty();
                if ("legacy".equals(scenario)) {
                    assertThat(DetectorGraphCatalog.REFERENCES).hasSize(65).allSatisfy(ref ->
                            assertThat(index.resolve(ref.label()).ingredient()).as(ref.label()).isNotNull());
                    assertThat(index.resolve("lamb").ingredient().getCanonicalName()).isEqualTo("lamb");
                    assertThat(index.resolve("lamb").ingredient().getAllergenFlags()).isNull();
                    assertThat(index.resolve("mutton").ingredient()).isNull();
                    var goat = new PhotoSubstitutionRequest("goat meat", "", List.of("goat meat"), List.of(), List.of());
                    assertThat(new KnowledgeGraphService(repo, techniques).resolvePhotoSubstitutions(goat).candidates())
                            .singleElement().satisfies(candidate -> {
                                assertThat(candidate.alternative()).isEqualTo("Lamb");
                                assertThat(candidate.targetResolved()).isTrue();
                                assertThat(candidate.contextSources()).isEmpty();
                            });
                }
                var service = new KnowledgeGraphService(repo, techniques);
                for (String label : LABELS) {
                    var request = new PhotoSubstitutionRequest(label, "", List.of(label), List.of(), List.of());
                    var result = service.resolvePhotoSubstitutions(request);
                    assertThat(result.candidates()).as(label).isNotEmpty().allSatisfy(candidate -> {
                        assertThat(candidate.targetResolved()).isTrue();
                        var target = index.resolve(candidate.alternative()).ingredient();
                        assertThat(target.getId()).isNotBlank().isNotEqualTo(index.resolve(label).ingredient().getId());
                    });
                    assertThat(service.resolvePhotoSubstitutions(request, List.of("milk")).candidates()).isEmpty();
                    assertThat(service.photoSubstitutionsWithoutProfile(request).candidates()).isEmpty();
                    assertThat(service.resolvePhotoSubstitutions(new PhotoSubstitutionRequest(
                            label, "", List.of(label), List.of(), List.of("vegan"))).candidates()).isEmpty();
                }
                for (var node : first) {
                    for (var edge : node.getSubstitutions()) {
                        if (DetectorGraphCatalog.VERSION.equals(edge.getMemberCatalogVersion())) {
                            assertThat(edge.getRatio()).isNull();
                            assertThat(PhotoSubstitutionContextSources.forRelation(node, edge)).hasSize(1);
                            assertThat(MemberPhotoGraphCatalog.references(node,
                                    edge.toBuilder().context("changed").build())).isEmpty();
                        }
                    }
                }
            } finally {
                mongo.getDatabase(database).drop();
            }
        }
    }
}
