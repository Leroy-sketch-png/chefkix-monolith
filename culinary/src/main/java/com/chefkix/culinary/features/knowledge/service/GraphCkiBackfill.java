package com.chefkix.culinary.features.knowledge.service;

import com.chefkix.culinary.features.knowledge.entity.KnowledgeIngredient;
import com.chefkix.culinary.features.knowledge.identity.IngredientIdentityKey;
import com.chefkix.culinary.features.knowledge.product.GraphCkiCatalog;
import com.chefkix.culinary.features.knowledge.repository.KnowledgeIngredientRepository;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.boot.context.event.ApplicationReadyEvent;
import org.springframework.context.event.EventListener;
import org.springframework.core.annotation.Order;
import org.springframework.data.mongodb.core.MongoTemplate;
import org.springframework.data.mongodb.core.query.Criteria;
import org.springframework.data.mongodb.core.query.Query;
import org.springframework.data.mongodb.core.query.Update;
import org.springframework.stereotype.Component;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;

import java.util.HashMap;
import java.util.HashSet;
import java.util.Map;
import java.util.Set;

/**
 * Additive, repeatable migration after seed reconciliation. Existing names,
 * substitutions and source mappings are never rewritten. Ambiguous targets
 * and conflicting existing IDs are left for review.
 */
@Slf4j
@Component
@ConditionalOnProperty(name = "chefkix.graph.cki-backfill.enabled", havingValue = "true")
@RequiredArgsConstructor
public class GraphCkiBackfill {
    private final KnowledgeIngredientRepository repository;
    private final MongoTemplate mongo;

    @Order(6)
    @EventListener(ApplicationReadyEvent.class)
    public void backfill() {
        // Published graph fields are covered by the release hash. A
        // startup listener cannot change them without publishing a release.
        if (mongo.getCollection("kg_graph_release").find(
                new org.bson.Document("_id", "active")).first() != null) {
            log.warn("[KG] CKI backfill skipped because a graph release is active");
            return;
        }
        var nodes = repository.findAll();
        Map<String, KnowledgeIngredient> names = new HashMap<>();
        Set<String> ambiguous = new HashSet<>();
        // Canonical names take precedence over aliases.
        for (var node : nodes) register(names, ambiguous, node.getCanonicalName(), node);
        Set<String> canonical = new HashSet<>(names.keySet());
        for (var node : nodes) {
            if (node.getAliases() == null) continue;
            for (String alias : node.getAliases()) {
                String key = IngredientIdentityKey.normalize(alias);
                if (!canonical.contains(key)) register(names, ambiguous, alias, node);
            }
        }
        int changed = 0;
        int skipped = 0;
        for (var node : nodes) {
            var binding = GraphCkiCatalog.find(node.getCanonicalName()).orElse(null);
            if (binding == null) { skipped++; continue; }
            if (node.getCkiId() != null && !node.getCkiId().equals(binding.ckiId())) {
                skipped++;
                continue;
            }
            var update = new Update();
            boolean dirty = false;
            if (!binding.ckiId().equals(node.getCkiId()) || !binding.status().equals(node.getCkiStatus())) {
                update.set("ckiId", binding.ckiId()).set("ckiStatus", binding.status());
                dirty = true;
            }
            if (node.getSubstitutions() != null) {
                for (int i = 0; i < node.getSubstitutions().size(); i++) {
                    var edge = node.getSubstitutions().get(i);
                    if (edge == null || edge.getAlternative() == null) continue;
                    String key = IngredientIdentityKey.normalize(edge.getAlternative());
                    // Only canonical labels establish a new edge binding.
                    // Aliases can describe another species or a prepared form.
                    var target = ambiguous.contains(key) || !canonical.contains(key) ? null : names.get(key);
                    var targetBinding = target == null ? null
                            : GraphCkiCatalog.find(target.getCanonicalName()).orElse(null);
                    if (targetBinding == null || (target.getCkiId() != null
                            && !target.getCkiId().equals(targetBinding.ckiId()))
                            || (edge.getAlternativeCkiId() != null
                            && !edge.getAlternativeCkiId().equals(targetBinding.ckiId()))) {
                        skipped++;
                        continue;
                    }
                    if (!targetBinding.ckiId().equals(edge.getAlternativeCkiId())
                            || !targetBinding.status().equals(edge.getAlternativeCkiStatus())) {
                        update.set("substitutions." + i + ".alternativeCkiId", targetBinding.ckiId());
                        update.set("substitutions." + i + ".alternativeCkiStatus", targetBinding.status());
                        dirty = true;
                    }
                }
            }
            if (dirty) {
                // Avoid writing array positions if the document changed since it was read.
                var criteria = Criteria.where("_id").is(node.getId())
                        .and("canonicalName").is(node.getCanonicalName());
                if (node.getSubstitutions() != null) {
                    for (int i = 0; i < node.getSubstitutions().size(); i++) {
                        var edge = node.getSubstitutions().get(i);
                        if (edge != null && edge.getAlternative() != null)
                            criteria.and("substitutions." + i + ".alternative").is(edge.getAlternative());
                    }
                }
                changed += (int) mongo.updateFirst(Query.query(criteria), update, KnowledgeIngredient.class)
                        .getModifiedCount();
            }
        }
        log.info("[KG] CKI additive backfill updated {} documents; {} unresolved/conflicting entries", changed, skipped);
    }

    private static void register(Map<String, KnowledgeIngredient> names, Set<String> ambiguous,
                                 String name, KnowledgeIngredient node) {
        if (name == null || name.isBlank()) return;
        String key = IngredientIdentityKey.normalize(name);
        var previous = names.putIfAbsent(key, node);
        if (previous != null && !previous.getId().equals(node.getId())) ambiguous.add(key);
    }
}
