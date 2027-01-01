package com.chefkix.culinary.features.knowledge.service;

import com.chefkix.culinary.features.knowledge.entity.KnowledgeIngredient;
import com.chefkix.culinary.features.knowledge.identity.IngredientIdentityKey;
import java.util.Collection;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** Request-scoped exact identity snapshot. No stemming, accent removal or parent/child inference. */
final class KnowledgeIngredientIdentityIndex {
    record Resolution(KnowledgeIngredient ingredient, boolean ambiguous) {}
    private final Map<String,Map<String,KnowledgeIngredient>> identities=new LinkedHashMap<>();

    KnowledgeIngredientIdentityIndex(Collection<KnowledgeIngredient> nodes) {
        int ordinal=0;
        for(var node:nodes) {
            // Two stored records with the same canonical label are still distinct records.
            String key=node.getId()==null ? "snapshot:"+(ordinal++) : "id:"+node.getId();
            register(node.getCanonicalName(),key,node);
            register(node.getName(),key,node);
            if(node.getAliases()!=null) for(var alias:node.getAliases()) if(KnowledgeIngredientAliasPolicy.accepts(node,alias)) register(alias,key,node);
        }
    }

    static String normalize(String text) {
        return IngredientIdentityKey.normalize(text);
    }

    private void register(String text,String key,KnowledgeIngredient node) {
        String normalized=normalize(text);
        if(!normalized.isBlank()) identities.computeIfAbsent(normalized,k->new LinkedHashMap<>()).put(key,node);
    }

    Resolution resolve(String text) {
        var matches=identities.getOrDefault(normalize(text),Map.of());
        return new Resolution(matches.size()==1 ? matches.values().iterator().next() : null,matches.size()>1);
    }

    boolean ownedByOther(String text,KnowledgeIngredient owner) {
        return identities.getOrDefault(normalize(text),Map.of()).values().stream().anyMatch(node->node!=owner);
    }

    List<String> ambiguousKeys() {
        return identities.entrySet().stream().filter(e->e.getValue().size()>1).map(Map.Entry::getKey).toList();
    }
}
