package com.chefkix.culinary.features.knowledge.service;

import com.chefkix.culinary.features.knowledge.entity.KnowledgeIngredient;
import com.chefkix.culinary.features.knowledge.repository.KnowledgeIngredientRepository;
import lombok.extern.slf4j.Slf4j;
import org.springframework.dao.DuplicateKeyException;
import java.util.ArrayList;
import java.util.List;

/** Additive seed migration. Never replaces authored relations or existing metadata. */
@Slf4j
final class KnowledgeIngredientSeedReconciler {
    private final KnowledgeIngredientRepository repository;
    KnowledgeIngredientSeedReconciler(KnowledgeIngredientRepository repository) { this.repository=repository; }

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
