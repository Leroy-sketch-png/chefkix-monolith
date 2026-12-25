package com.chefkix.culinary.features.knowledge.service;

import com.chefkix.culinary.features.knowledge.entity.KnowledgeIngredient;
import com.chefkix.culinary.features.knowledge.repository.KnowledgeIngredientRepository;
import lombok.extern.slf4j.Slf4j;
import org.springframework.dao.DuplicateKeyException;
import java.util.ArrayList;
import java.util.List;

/** Additive reconciliation with narrowly scoped retirement of incorrect aliases. */
@Slf4j
final class KnowledgeIngredientSeedReconciler {
    private final KnowledgeIngredientRepository repository;
    KnowledgeIngredientSeedReconciler(KnowledgeIngredientRepository repository) { this.repository=repository; }

    // Earlier releases seeded the processed form on the fresh node. Match
    // only that owner and pull the exact stored spellings, never a whole array.
    void retireMisplacedTomatoAliases() {
        var owners = repository.findAll().stream()
                .filter(n -> "tomato".equals(KnowledgeIngredientIdentityIndex.normalize(n.getCanonicalName())))
                .toList();
        if (owners.size() != 1) return;
        var node = owners.getFirst();
        if (node.getAliases() == null) return;
        var retired = node.getAliases().stream()
                .filter(a -> List.of("canned tomato", "canned tomatoes")
                        .contains(KnowledgeIngredientIdentityIndex.normalize(a)))
                .toList();
        if (!retired.isEmpty()) {
            repository.removeRetiredAliases(node.getId(), node.getCanonicalName(), retired);
        }
    }

    // Lamb is sheep meat, and unqualified mutton is regionally ambiguous.
    // Neither is a reliable exact identity for goat meat. Keep authored edges intact.
    void retireMisplacedGoatAliases() {
        var owners = repository.findAll().stream()
                .filter(n -> "goat meat".equals(KnowledgeIngredientIdentityIndex.normalize(n.getCanonicalName())))
                .toList();
        if (owners.size() != 1) return;
        var node = owners.getFirst();
        if (node.getAliases() == null) return;
        var retired = node.getAliases().stream()
                .filter(a -> List.of("lamb", "mutton").contains(KnowledgeIngredientIdentityIndex.normalize(a)))
                .toList();
        if (!retired.isEmpty()) {
            repository.removeRetiredAliases(node.getId(), node.getCanonicalName(), retired);
        }
    }

    // Juice and zest have different culinary forms from whole lemon.
    void retireMisplacedLemonAliases() {
        var owners = repository.findAll().stream()
                .filter(n -> "lemon".equals(KnowledgeIngredientIdentityIndex.normalize(n.getCanonicalName())))
                .toList();
        if (owners.size() != 1) return;
        var node = owners.getFirst();
        if (node.getAliases() == null) return;
        var retired = node.getAliases().stream()
                .filter(a -> List.of("lemon juice", "lemon zest").contains(KnowledgeIngredientIdentityIndex.normalize(a)))
                .toList();
        if (!retired.isEmpty()) {
            repository.removeRetiredAliases(node.getId(), node.getCanonicalName(), retired);
        }
    }

    void reconcile(List<KnowledgeIngredient> seeds) {
        var nodes=new ArrayList<>(repository.findAll());
        for(var seed:seeds) {
            var index=new KnowledgeIngredientIdentityIndex(nodes);
            String canonical=KnowledgeIngredientIdentityIndex.normalize(seed.getCanonicalName());
            var canonicalOwners=nodes.stream().filter(n->canonical.equals(KnowledgeIngredientIdentityIndex.normalize(n.getCanonicalName()))).toList();
            if(canonicalOwners.size()>1 || (canonicalOwners.isEmpty() && index.resolve(canonical).ingredient()!=null)
                    || index.resolve(canonical).ambiguous()) {
                log.warn("[KG] Seed identity conflict {}; no write",canonical);
                continue;
            }
            KnowledgeIngredient existing=canonicalOwners.isEmpty()?null:canonicalOwners.getFirst();
            var aliases=new ArrayList<String>();
            for(String alias:seed.getAliases()==null?List.<String>of():seed.getAliases()) {
                if(index.ownedByOther(alias,existing)) {
                    log.warn("[KG] Seed alias {} for {} conflicts with another record; omitted",alias,canonical);
                } else if(existing==null || existing.getAliases()==null || existing.getAliases().stream()
                        .noneMatch(a->KnowledgeIngredientIdentityIndex.normalize(a).equals(KnowledgeIngredientIdentityIndex.normalize(alias)))) {
                    aliases.add(alias);
                }
            }
            if(existing!=null) {
                if(!aliases.isEmpty()) {
                    repository.addReviewedAliasesById(existing.getId(),aliases);
                    var merged=new ArrayList<>(existing.getAliases()==null?List.<String>of():existing.getAliases());
                    merged.addAll(aliases); existing.setAliases(merged);
                }
                continue;
            }
            seed.setAliases(aliases);
            seed.setId("kg-seed-v2:"+canonical);
            try { nodes.add(repository.insert(seed)); }
            catch(DuplicateKeyException race) { log.warn("[KG] Concurrent seed insert {}; retry on next reconciliation",canonical); }
        }
        var index=new KnowledgeIngredientIdentityIndex(nodes);
        long dangling=nodes.stream().filter(n->n.getSubstitutions()!=null).flatMap(n->n.getSubstitutions().stream())
                .filter(edge->edge.getAlternative()!=null && !edge.getAlternative().isBlank())
                .filter(edge->index.resolve(edge.getAlternative()).ingredient()==null).count();
        log.info("[KG] Reconciliation nodes={} ambiguousIdentities={} unresolvedRelations={}",nodes.size(),index.ambiguousKeys().size(),dangling);
        // Missing targets remain explicitly unresolved. A label in an edge is not evidence of a full ingredient record.
    }
}
