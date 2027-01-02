package com.chefkix.culinary.features.knowledge.service;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.chefkix.culinary.features.knowledge.entity.KnowledgeIngredient;
import com.chefkix.culinary.features.knowledge.product.GraphCkiCatalog;
import com.chefkix.culinary.features.knowledge.product.FoodbIngredientIdentityCatalog;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfEnvironmentVariable;

import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;

import static org.junit.jupiter.api.Assertions.*;

/** Optional read-only replay of a local Mongo export. No database writes. */
@EnabledIfEnvironmentVariable(named = "CKI_GRAPH_SNAPSHOT", matches = ".+")
class GraphCkiSnapshotTest {
    @Test void everyStoredEdgeResolvesToItsOriginalNamedNode() throws Exception {
        var json = new ObjectMapper();
        var rows = json.readTree(Path.of(System.getenv("CKI_GRAPH_SNAPSHOT")).toFile());
        List<KnowledgeIngredient> nodes = new ArrayList<>();
        for (var row : rows) {
            List<String> aliases = new ArrayList<>();
            row.path("aliases").forEach(a -> aliases.add(a.asText()));
            List<KnowledgeIngredient.Substitution> edges = new ArrayList<>();
            for (var edge : row.path("substitutions")) edges.add(KnowledgeIngredient.Substitution.builder()
                    .alternative(edge.path("alternative").asText())
                    .alternativeCkiId(edge.path("alternativeCkiId").asText(null))
                    .alternativeCkiStatus(edge.path("alternativeCkiStatus").asText(null)).build());
            nodes.add(KnowledgeIngredient.builder().id(row.path("canonicalName").asText())
                    .canonicalName(row.path("canonicalName").asText()).name(row.path("name").asText())
                    .ckiId(row.path("ckiId").asText()).aliases(aliases).substitutions(edges).build());
        }
        var index = new GraphCkiEdgeIndex(nodes);
        var legacy = new KnowledgeIngredientIdentityIndex(nodes);
        int edges = 0;
        List<String> foodChanges = new ArrayList<>();
        for (var node : nodes) {
            assertEquals(GraphCkiCatalog.find(node.getCanonicalName()).orElseThrow().ckiId(), node.getCkiId());
            var legacyFood = FoodbIngredientIdentityCatalog.resolve(node.getCanonicalName());
            var ckiFood = FoodbIngredientIdentityCatalog.resolveGraphNode(node.getCkiId(), node.getCanonicalName());
            if (!java.util.Set.of("lamb", "lemon juice", "lemon zest", "red onion",
                    "all-purpose flour", "white sugar", "red miso").contains(node.getCanonicalName())
                    && !legacyFood.map(FoodbIngredientIdentityCatalog.Identity::foodId)
                    .equals(ckiFood.map(FoodbIngredientIdentityCatalog.Identity::foodId)))
                foodChanges.add(node.getCanonicalName() + ": " + legacyFood.map(FoodbIngredientIdentityCatalog.Identity::foodId)
                        + " -> " + ckiFood.map(FoodbIngredientIdentityCatalog.Identity::foodId));
            for (var edge : node.getSubstitutions()) {
                edges++;
                var target = index.resolve(edge).target();
                if ("needs_review".equals(edge.getAlternativeCkiStatus())) {
                    assertNull(edge.getAlternativeCkiId());
                    assertNull(target, node.getCanonicalName() + " -> " + edge.getAlternative());
                    continue;
                }
                assertNotNull(target, node.getCanonicalName() + " -> " + edge.getAlternative());
                assertEquals(edge.getAlternativeCkiId(), target.getCkiId());
                var old = legacy.resolve(edge.getAlternative()).ingredient();
                if (old != null) assertEquals(old.getCanonicalName(), target.getCanonicalName());
            }
        }
        assertEquals(236, nodes.size());
        assertEquals(284, edges);
        assertTrue(foodChanges.isEmpty(), "FooDB mapping changed: " + foodChanges);
    }
}
