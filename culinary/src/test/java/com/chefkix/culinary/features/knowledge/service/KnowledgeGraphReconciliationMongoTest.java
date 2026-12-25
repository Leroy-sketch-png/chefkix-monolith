package com.chefkix.culinary.features.knowledge.service;

import com.chefkix.culinary.features.knowledge.dto.PhotoSubstitutionRequest;
import com.chefkix.culinary.features.knowledge.repository.KnowledgeIngredientRepository;
import com.chefkix.culinary.features.knowledge.repository.KnowledgeTechniqueRepository;
import com.mongodb.client.MongoClients;
import org.bson.Document;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfSystemProperty;
import org.springframework.data.mongodb.core.MongoTemplate;
import org.springframework.data.mongodb.repository.support.MongoRepositoryFactory;
import java.nio.charset.StandardCharsets;
import java.text.Normalizer;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;
import java.util.LinkedHashMap;
import java.nio.file.Files;
import java.nio.file.Path;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.chefkix.culinary.features.knowledge.entity.KnowledgeIngredient;
import static org.assertj.core.api.Assertions.assertThat;

@EnabledIfSystemProperty(named="memberPhotoTestMongoPort", matches="[0-9]+")
class KnowledgeGraphReconciliationMongoTest {
    @Test
    void populatedLegacyStoreGetsMissingSourcesWithoutReplacingExistingRecords() throws Exception {
        int port=Integer.parseInt(System.getProperty("memberPhotoTestMongoPort"));
        if(port<=1024 || port==27017 || port>65535) throw new IllegalArgumentException("Disposable Mongo only");
        String database="ck_reconcile_"+UUID.randomUUID().toString().replace("-", "");
        try(var mongo=MongoClients.create("mongodb://127.0.0.1:"+port+"/?serverSelectionTimeoutMS=3000")) {
            try {
                var template=new MongoTemplate(mongo,database);
                var collection=template.getCollection("kg_ingredients");
                String fixture=new String(getClass().getResourceAsStream("/kg-legacy-92-20261225.json").readAllBytes(),StandardCharsets.UTF_8);
                var before=Document.parse("{\"nodes\":"+fixture+"}").getList("nodes",Document.class);
                collection.insertMany(before);
                var factory=new MongoRepositoryFactory(template);
                var ingredients=factory.getRepository(KnowledgeIngredientRepository.class);
                var techniques=factory.getRepository(KnowledgeTechniqueRepository.class);
                var seeder=new KnowledgeGraphSeeder(ingredients,techniques);
                var service=new KnowledgeGraphService(ingredients,techniques);
                assertThat(ingredients.findByCanonicalName("chicken")).isEmpty();
                assertThat(ingredients.findByCanonicalName("rice")).isEmpty();
                writeAudit("before",ingredients,service);
                seeder.seed();
                for(String name:List.of("chicken","thịt gà","rice","gạo","egg","mushroom")) {
                    var result=service.resolvePhotoSubstitutions(new PhotoSubstitutionRequest(name,"",List.of(name),List.of(),List.of()));
                    assertThat(result.status()).as(name).isEqualTo("recommendations");
                }
                for(var original:before) {
                    var after=collection.find(new Document("_id",original.get("_id"))).first();
                    assertThat(after).isNotNull();
                    var originalOther=new Document(original); originalOther.remove("aliases");
                    var afterOther=new Document(after); afterOther.remove("aliases");
                    assertThat(afterOther).as("preserve original metadata %s",original.get("canonicalName")).isEqualTo(originalOther);
                    var expectedAliases=new ArrayList<>(original.getList("aliases",String.class));
                    if ("goat meat".equals(original.getString("canonicalName"))) {
                        expectedAliases.removeIf(alias -> List.of("lamb","mutton").contains(KnowledgeIngredientIdentityIndex.normalize(alias)));
                    }
                    if ("lemon".equals(original.getString("canonicalName"))) {
                        expectedAliases.removeIf(alias -> List.of("lemon juice","lemon zest").contains(KnowledgeIngredientIdentityIndex.normalize(alias)));
                    }
                    assertThat(after.getList("aliases",String.class)).containsAll(expectedAliases);
                }
                assertThat(service.resolvePhotoSubstitutions(new PhotoSubstitutionRequest("chicken breast","",List.of("chicken breast"),List.of(),List.of())).sourceIngredient()).isEqualTo("chicken breast");
                String spaced=Normalizer.normalize("  THỊT\u00a0  GÀ  ",Normalizer.Form.NFD);
                assertThat(service.resolvePhotoSubstitutions(new PhotoSubstitutionRequest(spaced,"",List.of("chicken"),List.of(),List.of())).status()).isEqualTo("recommendations");
                assertThat(service.resolvePhotoSubstitutions(new PhotoSubstitutionRequest("cooked rice","",List.of("cooked rice"),List.of(),List.of())).status()).isEqualTo("source_not_in_graph");
                for(String form:List.of("lemon juice","lemon zest")) {
                    var result=service.resolvePhotoSubstitutions(new PhotoSubstitutionRequest(form,"",List.of(form),List.of(),List.of()));
                    assertThat(result.status()).as(form).isEqualTo("source_not_in_graph");
                    assertThat(result.candidates()).isEmpty();
                }
                assertThat(ingredients.findByCanonicalName("lemon").orElseThrow().getAliases())
                        .contains("fresh lemon").doesNotContain("lemon juice","lemon zest");
                assertThat(service.resolvePhotoSubstitutions(new PhotoSubstitutionRequest("chicken","",List.of("chicken"),List.of("soy"),List.of())).candidates()).isEmpty();
                for(String name:List.of("chicken","rice")) {
                    var result=service.resolvePhotoSubstitutions(new PhotoSubstitutionRequest(name,"",List.of(name),List.of(),List.of()));
                    assertThat(result.candidates()).allSatisfy(candidate->assertThat(candidate.targetResolved()).isTrue());
                    assertThat(result.candidates()).allSatisfy(candidate->assertThat(candidate.contextSources()).isNotEmpty());
                }
                var reference=ingredients.findByCanonicalName("cauliflower rice").orElseThrow();
                assertThat(reference.getCategory()).isEqualTo("reference");
                assertThat(reference.getAllergenFlags()).isNull();
                writeAudit("after",ingredients,service);
                var tomato=ingredients.findByCanonicalName("tomato").orElseThrow();
                var canned=ingredients.findByCanonicalName("canned tomatoes").orElseThrow();
                assertThat(canned.getId()).isNotEqualTo(tomato.getId());
                assertThat(canned.getAliases()).contains("canned tomato");
                // Simulate an older startup that attached processed names to the fresh node.
                ingredients.addReviewedAliasesById(tomato.getId(),List.of("Canned  Tomato","canned tomatoes","custom fresh alias"));
                seeder.seed();
                var repaired=ingredients.findById(tomato.getId()).orElseThrow();
                assertThat(repaired.getAliases()).contains("custom fresh alias").doesNotContain("Canned  Tomato","canned tomatoes","canned tomato");
                assertThat(repaired.getSubstitutions()).isEqualTo(tomato.getSubstitutions());
                for(String form:List.of("canned tomato","CANNED  TOMATOES")){
                    var result=service.resolvePhotoSubstitutions(new PhotoSubstitutionRequest(form,"",List.of(form),List.of(),List.of()));
                    assertThat(result.sourceIngredient()).isEqualTo("canned tomatoes");
                    assertThat(result.status()).isEqualTo("no_graph_edges");
                    assertThat(result.candidates()).isEmpty();
                }
                assertThat(reference.getSubstitutions()).isEmpty();
                var once=collection.find().sort(new Document("_id",1)).into(new ArrayList<>());
                seeder.seed();
                assertThat(collection.find().sort(new Document("_id",1)).into(new ArrayList<>())).isEqualTo(once);
            } finally {mongo.getDatabase(database).drop();}
        }
    }

    @Test void incorrectAnimalAliasesAreRetiredWithoutChangingAuthoredEdges() {
        int port=Integer.parseInt(System.getProperty("memberPhotoTestMongoPort"));
        if(port<=1024 || port==27017 || port>65535) throw new IllegalArgumentException("Disposable Mongo only");
        String database="ck_animal_alias_"+UUID.randomUUID().toString().replace("-", "");
        try(var mongo=MongoClients.create("mongodb://127.0.0.1:"+port+"/?serverSelectionTimeoutMS=3000")) {
            try {
                var template=new MongoTemplate(mongo,database);
                var factory=new MongoRepositoryFactory(template);
                var repo=factory.getRepository(KnowledgeIngredientRepository.class);
                var goat=repo.insert(KnowledgeIngredient.builder().canonicalName("goat meat").name("Goat Meat")
                        .aliases(List.of("lamb"," MUTTON ","goat"))
                        .substitutions(List.of(KnowledgeIngredient.Substitution.builder().alternative("Lamb").context("authored").ratio(1.0).build())).build());
                var lamb=repo.insert(KnowledgeIngredient.builder().canonicalName("lamb").name("Lamb")
                        .aliases(List.of("young sheep")).build());
                var reconciler=new KnowledgeIngredientSeedReconciler(repo);
                assertThat(new KnowledgeIngredientIdentityIndex(repo.findAll()).resolve("lamb").ambiguous()).isTrue();
                reconciler.retireMisplacedGoatAliases();
                var repaired=repo.findById(goat.getId()).orElseThrow();
                assertThat(repaired.getAliases()).containsExactly("goat");
                assertThat(repaired.getSubstitutions()).isEqualTo(goat.getSubstitutions());
                assertThat(repo.findById(lamb.getId()).orElseThrow()).isEqualTo(lamb);
                var index=new KnowledgeIngredientIdentityIndex(repo.findAll());
                assertThat(index.resolve("lamb").ingredient().getCanonicalName()).isEqualTo("lamb");
                assertThat(index.resolve("mutton").ingredient()).isNull();
                var once=repo.findAll();
                reconciler.retireMisplacedGoatAliases();
                assertThat(repo.findAll()).containsExactlyInAnyOrderElementsOf(once);
            } finally {mongo.getDatabase(database).drop();}
        }
    }

    @Test void lemonFormsDoNotResolveToWholeFruitAfterMigration() {
        int port=Integer.parseInt(System.getProperty("memberPhotoTestMongoPort"));
        if(port<=1024 || port==27017 || port>65535) throw new IllegalArgumentException("Disposable Mongo only");
        String database="ck_lemon_forms_"+UUID.randomUUID().toString().replace("-", "");
        try(var mongo=MongoClients.create("mongodb://127.0.0.1:"+port+"/?serverSelectionTimeoutMS=3000")) {
            try {
                var template=new MongoTemplate(mongo,database);
                var factory=new MongoRepositoryFactory(template);
                var repo=factory.getRepository(KnowledgeIngredientRepository.class);
                var lemon=repo.insert(KnowledgeIngredient.builder().canonicalName("lemon").name("Lemon")
                        .aliases(List.of("Lemon  Juice","lemon zest","fresh lemon"))
                        .substitutions(List.of(KnowledgeIngredient.Substitution.builder().alternative("Lime").build())).build());
                var reconciler=new KnowledgeIngredientSeedReconciler(repo);
                reconciler.retireMisplacedLemonAliases();
                var repaired=repo.findById(lemon.getId()).orElseThrow();
                assertThat(repaired.getAliases()).containsExactly("fresh lemon");
                assertThat(repaired.getSubstitutions()).isEqualTo(lemon.getSubstitutions());
                var once=repo.findAll();
                reconciler.retireMisplacedLemonAliases();
                assertThat(repo.findAll()).containsExactlyInAnyOrderElementsOf(once);
                var index=new KnowledgeIngredientIdentityIndex(repo.findAll());
                assertThat(index.resolve("lemon juice").ingredient()).isNull();
                assertThat(index.resolve("lemon zest").ingredient()).isNull();
            } finally {mongo.getDatabase(database).drop();}
        }
    }

    private void writeAudit(String phase,KnowledgeIngredientRepository repo,KnowledgeGraphService service) throws Exception {
        String destination=System.getProperty("memberGraphAuditOutput","");
        if(destination.isBlank()) return;
        var nodes=repo.findAll(); var index=new KnowledgeIngredientIdentityIndex(nodes);
        var rows=new ArrayList<Object>();
        for(String name:List.of("apple","banana","beef","bell pepper","cabbage","carrot","chicken","chili","crab","egg","eggplant","garlic","ginger","jalapeno","kiwi","lemon","lettuce","mango","mushroom","onion","oyster","pea","pork","potato","rice","salmon","shrimp","spinach","tofu","tomato","thịt gà","gạo","chicken breast","jasmine rice")) {
            var match=index.resolve(name);
            var result=service.resolvePhotoSubstitutions(new PhotoSubstitutionRequest(name,"",List.of(name),List.of(),List.of()));
            var row=new LinkedHashMap<String,Object>();row.put("query",name);row.put("canonical",match.ingredient()==null?null:match.ingredient().getCanonicalName());
            row.put("ambiguous",match.ambiguous());row.put("status",result.status());row.put("candidates",result.candidates());rows.add(row);
        }
        var missing=new ArrayList<Object>();
        for(var node:nodes) if(node.getSubstitutions()!=null) for(var edge:node.getSubstitutions()) {
            if(index.resolve(edge.getAlternative()).ingredient()==null) missing.add(java.util.Map.of("source",node.getCanonicalName(),"target",edge.getAlternative(),"ambiguous",index.resolve(edge.getAlternative()).ambiguous()));
        }
        var report=new LinkedHashMap<String,Object>();report.put("scope","Disposable Mongo replay of 92-node local graph; not deployed database");report.put("node_count",nodes.size());report.put("ambiguous_keys",index.ambiguousKeys());report.put("class_and_alias_queries",rows);report.put("unresolved_relations",missing);
        Files.writeString(Path.of(destination,phase+"-mapping-audit.json"),new ObjectMapper().writerWithDefaultPrettyPrinter().writeValueAsString(report),StandardCharsets.UTF_8);
    }

    @Test void aliasMigrationHandlesNullAndConflictsWithoutOverwritingAuthoredEdges() {
        int port=Integer.parseInt(System.getProperty("memberPhotoTestMongoPort"));
        if(port<=1024 || port==27017 || port>65535) throw new IllegalArgumentException("Disposable Mongo only");
        String database="ck_reconcile_boundary_"+UUID.randomUUID().toString().replace("-", "");
        try(var mongo=MongoClients.create("mongodb://127.0.0.1:"+port+"/?serverSelectionTimeoutMS=3000")) {
            try {
                var template=new MongoTemplate(mongo,database);
                var repo=new MongoRepositoryFactory(template).getRepository(KnowledgeIngredientRepository.class);
                var authored=repo.insert(KnowledgeIngredient.builder().canonicalName("rice").name("Rice").aliases(null)
                        .category("authored").substitutions(List.of(KnowledgeIngredient.Substitution.builder().alternative("oats").context("authored only").ratio(7.0).build())).build());
                repo.insert(KnowledgeIngredient.builder().canonicalName("special rice").name("Special rice").aliases(List.of("gạo")).build());
                var seed=KnowledgeIngredient.builder().canonicalName("rice").name("Rice").aliases(List.of("gạo","$literal","white rice")).substitutions(List.of()).build();
                new KnowledgeIngredientSeedReconciler(repo).reconcile(List.of(seed));
                var after=repo.findById(authored.getId()).orElseThrow();
                assertThat(after.getAliases()).containsExactlyInAnyOrder("$literal","white rice");
                assertThat(after.getCategory()).isEqualTo("authored");
                assertThat(after.getSubstitutions()).isEqualTo(authored.getSubstitutions());
                assertThat(new KnowledgeIngredientIdentityIndex(repo.findAll()).resolve("gạo").ingredient().getCanonicalName()).isEqualTo("special rice");
                var conflict=KnowledgeIngredient.builder().canonicalName("gạo").name("gạo").build();
                new KnowledgeIngredientSeedReconciler(repo).reconcile(List.of(conflict));
                assertThat(repo.findByCanonicalName("gạo")).isEmpty();
            } finally {mongo.getDatabase(database).drop();}
        }
    }
}
