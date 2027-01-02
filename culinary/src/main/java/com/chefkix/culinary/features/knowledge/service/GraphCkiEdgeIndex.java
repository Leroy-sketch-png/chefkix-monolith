package com.chefkix.culinary.features.knowledge.service;

import com.chefkix.culinary.features.knowledge.entity.KnowledgeIngredient;

import java.util.ArrayList;
import java.util.Collection;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** Resolve stored graph edges by CKI; old edges without a CKI retain exact-name lookup. */
final class GraphCkiEdgeIndex {
    private final KnowledgeIngredientIdentityIndex names;
    private final Map<String, List<KnowledgeIngredient>> ids = new LinkedHashMap<>();
    private final Map<String, List<KnowledgeIngredient>> canonical = new LinkedHashMap<>();

    GraphCkiEdgeIndex(Collection<KnowledgeIngredient> nodes) {
        names = new KnowledgeIngredientIdentityIndex(nodes);
        for (var node : nodes) {
            String name = KnowledgeIngredientIdentityIndex.normalize(node.getCanonicalName());
            if (!name.isBlank()) canonical.computeIfAbsent(name, ignored -> new ArrayList<>()).add(node);
            String id = node.getCkiId();
            if (id != null && !id.isBlank()) ids.computeIfAbsent(id, ignored -> new ArrayList<>()).add(node);
        }
    }

    record Result(KnowledgeIngredient target, String reason) {}

    /** Resolve an explicitly identified source with the same checks as an edge. */
    Result resolveSource(String name, String ckiId) {
        return resolve(KnowledgeIngredient.Substitution.builder()
                .alternative(name).alternativeCkiId(ckiId).build());
    }

    Result resolve(KnowledgeIngredient.Substitution edge) {
        if (edge == null) return new Result(null, "missing_edge");
        if ("needs_review".equals(edge.getAlternativeCkiStatus()))
            return new Result(null, "cki_review_required");
        String id = edge.getAlternativeCkiId();
        String key = KnowledgeIngredientIdentityIndex.normalize(edge.getAlternative());
        var exact = canonical.getOrDefault(key, List.of());
        var named = exact.isEmpty() ? names.resolve(edge.getAlternative())
                : new KnowledgeIngredientIdentityIndex.Resolution(exact.size() == 1 ? exact.getFirst() : null,
                        exact.size() > 1);
        if (id == null || id.isBlank()) {
            return new Result(named.ingredient(), named.ambiguous() ? "ambiguous_name" : "legacy_name");
        }
        var matches = ids.getOrDefault(id, List.of());
        if (matches.isEmpty()) return new Result(null, "unknown_cki");
        if (matches.size() > 1) {
            // Historical alias rows can share an ID. Preserve their exact
            // graph node only when the stored name identifies one of them.
            if (!named.ambiguous() && named.ingredient() != null
                    && id.equals(named.ingredient().getCkiId()))
                return new Result(named.ingredient(), "shared_cki_name_confirmed");
            return new Result(null, "ambiguous_cki");
        }
        var target = matches.getFirst();
        if (named.ambiguous() || (named.ingredient() != null && named.ingredient() != target))
            return new Result(null, "cki_name_conflict");
        // An unrecognized label may be a different food or form. A rename
        // must be registered as an explicit alias before its CKI is followed.
        if (named.ingredient() == null) return new Result(null, "cki_name_unverified");
        return new Result(target, "cki");
    }
}
