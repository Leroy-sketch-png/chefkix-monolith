package com.chefkix.culinary.features.knowledge.service;

import com.chefkix.culinary.features.knowledge.entity.KnowledgeIngredient;
import com.chefkix.culinary.features.knowledge.repository.KnowledgeIngredientRepository;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.boot.context.event.ApplicationReadyEvent;
import org.springframework.context.event.EventListener;
import org.springframework.core.annotation.Order;
import org.springframework.dao.DuplicateKeyException;
import org.springframework.stereotype.Component;

import java.util.ArrayList;
import java.util.List;
import java.util.Set;

import static com.chefkix.culinary.features.knowledge.service.KnowledgeIngredientIdentityIndex.normalize;

/** Additive after base seeding and optional v1 examples. Never replace existing relations. */
@Slf4j
@Component
@RequiredArgsConstructor
class DetectorGraphProvisioner {
    private final KnowledgeIngredientRepository ingredients;

    @Order(7)
    @EventListener(ApplicationReadyEvent.class)
    public void provision() {
        var nodes = new ArrayList<>(ingredients.findAll());
        // Sources first: apple is also a banana alternative, eggplant a mushroom alternative.
        for (var entry : MemberPhotoGraphCatalog.ENTRIES) addExample(nodes, entry, MemberPhotoGraphCatalog.VERSION);
        for (var entry : DetectorGraphCatalog.EXAMPLES) addExample(nodes, entry, DetectorGraphCatalog.VERSION);

        var index = new KnowledgeIngredientIdentityIndex(nodes);
        for (var ref : DetectorGraphCatalog.REFERENCES) {
            var owner = index.resolve(ref.owner()).ingredient();
            if (owner == null || !ref.owner().equals(owner.getCanonicalName()) || owner.getSubstitutions() == null) continue;
            if (owner.getSubstitutions().stream().filter(e -> e != null && ref.label().equals(e.getAlternative())
                    && ref.context().equals(e.getContext())).count() != 1) continue;
            String key = normalize(ref.label());
            if (isExampleSource(key) || !absent(index, key)) continue;
            insert(nodes, node("authored-reference-v1", key, ref.label(), ref.category(), List.of()));
            index = new KnowledgeIngredientIdentityIndex(nodes);
        }
    }

    private void addExample(List<KnowledgeIngredient> nodes, MemberPhotoGraphCatalog.Entry entry, String version) {
        var index = new KnowledgeIngredientIdentityIndex(nodes);
        var source = index.resolve(entry.source());
        if (source.ambiguous() || normalize(entry.source()).equals(normalize(entry.target()))) return;
        var existing = source.ingredient();
        if (existing != null && (!("kg-seed-v2:" + entry.source()).equals(existing.getId())
                || !entry.source().equals(existing.getCanonicalName()) || !"reference".equals(existing.getCategory())
                || !Boolean.FALSE.equals(existing.getIsCommon()) || !List.of().equals(existing.getSubstitutions()))) return;
        var target = index.resolve(entry.target());
        if (target.ambiguous()) return;
        if (target.ingredient() == null) {
            if (isExampleSource(entry.target())) return;
            String category = Set.of("scallops", "trout", "tempeh").contains(entry.target()) ? "protein" : "produce";
            if (!insert(nodes, node(version, entry.target(), display(entry.target()), category, List.of()))) return;
        } else if (!entry.target().equals(target.ingredient().getCanonicalName())) {
            return; // Never borrow another form's alias.
        }
        var edge = entry.edge().toBuilder().memberCatalogVersion(version).build();
        if (existing != null) {
            ingredients.appendExampleToEmptySeed(existing.getId(), entry.source(), edge);
            return;
        }
        String category = Set.of("beef", "pork", "crab", "oyster", "salmon", "shrimp", "tofu")
                .contains(entry.source()) ? "protein" : "produce";
        insert(nodes, node(version, entry.source(), display(entry.source()), category, List.of(edge)));
    }

    private boolean isExampleSource(String key) {
        return MemberPhotoGraphCatalog.ENTRIES.stream().anyMatch(e -> e.source().equals(key))
                || DetectorGraphCatalog.EXAMPLES.stream().anyMatch(e -> e.source().equals(key));
    }

    private boolean absent(KnowledgeIngredientIdentityIndex index, String key) {
        var match = index.resolve(key);
        return !match.ambiguous() && match.ingredient() == null;
    }

    private boolean insert(List<KnowledgeIngredient> nodes, KnowledgeIngredient node) {
        try {
            nodes.add(ingredients.insert(node));
            return true;
        } catch (DuplicateKeyException concurrent) {
            log.warn("[KG] Concurrent detector catalog insert skipped for {}", node.getCanonicalName());
            return false;
        }
    }

    private String display(String key) {
        return Character.toUpperCase(key.charAt(0)) + key.substring(1);
    }

    private KnowledgeIngredient node(String version, String key, String name, String category,
                                     List<KnowledgeIngredient.Substitution> edges) {
        return KnowledgeIngredient.builder().id(version + ":" + key).canonicalName(key).name(name)
                .category(category).aliases(List.of()).commonUnits(List.of()).allergenFlags(null)
                .isCommon(!edges.isEmpty()).substitutions(edges).build();
    }
}
