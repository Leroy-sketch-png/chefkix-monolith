package com.chefkix.culinary.features.knowledge.service;

import com.chefkix.culinary.features.knowledge.dto.PhotoSubstitutionRequest;
import com.chefkix.culinary.features.knowledge.entity.KnowledgeIngredient;
import com.chefkix.culinary.features.knowledge.repository.KnowledgeIngredientRepository;
import com.chefkix.culinary.features.knowledge.repository.KnowledgeTechniqueRepository;
import com.mongodb.client.MongoClients;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfSystemProperty;
import org.springframework.data.mongodb.core.MongoTemplate;
import org.springframework.data.mongodb.repository.support.MongoRepositoryFactory;

import java.util.List;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;

/** Uses a newly named database on an explicitly provided disposable loopback Mongo. */
@EnabledIfSystemProperty(named = "memberPhotoTestMongoPort", matches = "[0-9]{4,5}")
class MemberPhotoGraphProvisionerMongoTest {
    @Test
    void previewInsertRepeatAndReadWithoutOverwriting() {
        int port = Integer.parseInt(System.getProperty("memberPhotoTestMongoPort"));
        if (port <= 1024 || port == 27017 || port > 65535) {
            throw new IllegalArgumentException("Use a nondefault disposable loopback Mongo port");
        }
        String database = "ck_member_catalog_" + UUID.randomUUID().toString().replace("-", "");
        try (var mongo = MongoClients.create("mongodb://127.0.0.1:" + port + "/?serverSelectionTimeoutMS=3000")) {
            try {
                var factory = new MongoRepositoryFactory(new MongoTemplate(mongo, database));
                var ingredients = factory.getRepository(KnowledgeIngredientRepository.class);
                var techniques = factory.getRepository(KnowledgeTechniqueRepository.class);
                new KnowledgeGraphSeeder(ingredients, techniques).seed();
                long initial = ingredients.count();
                new MemberPhotoGraphProvisioner(ingredients, false).provision();
                assertThat(ingredients.count()).isEqualTo(initial);
                new MemberPhotoGraphProvisioner(ingredients, true).provision();
                assertThat(ingredients.count()).isEqualTo(initial + 7);
                new MemberPhotoGraphProvisioner(ingredients, true).provision();
                assertThat(ingredients.count()).isEqualTo(initial + 7);
                var service = new KnowledgeGraphService(ingredients, techniques);
                for (var entry : MemberPhotoGraphCatalog.ENTRIES) {
                    var result = service.resolvePhotoSubstitutions(new PhotoSubstitutionRequest(
                            entry.source(), "", List.of(entry.source()), List.of(), List.of()));
                    assertThat(result.status()).isEqualTo("recommendations");
                    assertThat(result.candidates()).singleElement().satisfies(candidate -> {
                        assertThat(candidate.alternative()).isEqualTo(entry.target());
                        assertThat(candidate.targetResolved()).isTrue();
                        assertThat(candidate.ratio()).isNull();
                        assertThat(candidate.contextSources()).singleElement()
                                .satisfies(reference -> assertThat(reference.url()).isEqualTo(entry.url()));
                    });
                    var withheld = service.resolvePhotoSubstitutions(new PhotoSubstitutionRequest(
                            entry.source(), "", List.of(entry.source()), List.of("peanuts"), List.of()));
                    assertThat(withheld.status()).isEqualTo("constraint_evidence_incomplete");
                    assertThat(withheld.candidates()).isEmpty();
                }
            } finally {
                mongo.getDatabase(database).drop();
            }
        }
    }

    @Test
    void existingAndAmbiguousIdentitiesAreNeverRewritten() {
        int port = Integer.parseInt(System.getProperty("memberPhotoTestMongoPort"));
        if (port <= 1024 || port == 27017 || port > 65535) {
            throw new IllegalArgumentException("Use a nondefault disposable loopback Mongo port");
        }
        String database = "ck_member_catalog_" + UUID.randomUUID().toString().replace("-", "");
        try (var mongo = MongoClients.create("mongodb://127.0.0.1:" + port + "/?serverSelectionTimeoutMS=3000")) {
            try {
                var ingredients = new MongoRepositoryFactory(new MongoTemplate(mongo, database))
                        .getRepository(KnowledgeIngredientRepository.class);
                var existing = ingredients.insert(KnowledgeIngredient.builder().canonicalName("carrot")
                        .name("Carrot").aliases(List.of()).substitutions(List.of()).build());
                ingredients.insert(KnowledgeIngredient.builder().canonicalName("yam")
                        .name("Yam").aliases(List.of("potato")).build());
                new MemberPhotoGraphProvisioner(ingredients, true).provision();
                assertThat(ingredients.findById(existing.getId()).orElseThrow()).isEqualTo(existing);
                assertThat(ingredients.findByCanonicalName("potato")).isEmpty();
            } finally {
                mongo.getDatabase(database).drop();
            }
        }
    }
}
