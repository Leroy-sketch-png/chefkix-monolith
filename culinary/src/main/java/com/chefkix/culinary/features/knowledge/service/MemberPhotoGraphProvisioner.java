package com.chefkix.culinary.features.knowledge.service;

import com.chefkix.culinary.features.knowledge.entity.KnowledgeIngredient;
import com.chefkix.culinary.features.knowledge.repository.KnowledgeIngredientRepository;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.boot.context.event.ApplicationReadyEvent;
import org.springframework.core.annotation.Order;
import org.springframework.dao.DuplicateKeyException;
import org.springframework.context.event.EventListener;
import org.springframework.stereotype.Component;

import java.util.List;
import java.util.Locale;
import java.util.regex.Pattern;

/**
 * Optional, insert-only provisioning. Existing identities and ambiguous aliases are never rewritten.
 * Enable only after reviewing the catalog and the target database for this deployment.
 */
@Slf4j
@Component
@ConditionalOnProperty(prefix = "member.photo.graph.catalog", name = "enabled", havingValue = "true")
class MemberPhotoGraphProvisioner {
    private final KnowledgeIngredientRepository ingredients;
    private final boolean apply;

    MemberPhotoGraphProvisioner(KnowledgeIngredientRepository ingredients,
            @Value("${member.photo.graph.catalog.apply:false}") boolean apply) {
        this.ingredients = ingredients;
        this.apply = apply;
    }

    private enum Identity { ABSENT, EXACT, CONFLICT }

    @Order(6)
    @EventListener(ApplicationReadyEvent.class)
    public void provision() {
        for (var entry : MemberPhotoGraphCatalog.ENTRIES) {
            Identity sourceState = identity(entry.source());
            if (sourceState != Identity.ABSENT) {
                log.info("[KG] {} skipped source {} state {}", MemberPhotoGraphCatalog.VERSION, entry.source(), sourceState);
                continue;
            }
            if (!apply) {
                log.info("[KG] {} preview source {} target {} state {}", MemberPhotoGraphCatalog.VERSION,
                        entry.source(), entry.target(), identity(entry.target()));
                continue;
            }
            if (!ensureTarget(entry.target())) {
                log.warn("[KG] {} skipped source {} due to target conflict", MemberPhotoGraphCatalog.VERSION, entry.source());
                continue;
            }
            var source = node(entry.source());
            source.setSubstitutions(List.of(entry.edge()));
            try {
                ingredients.insert(source);
                log.info("[KG] Inserted {} source {}", MemberPhotoGraphCatalog.VERSION, entry.source());
            } catch (DuplicateKeyException e) {
                log.warn("[KG] Skipped concurrent catalog insert for {}", entry.source());
            }
        }
    }

    private boolean ensureTarget(String name) {
        Identity state = identity(name);
        if (state == Identity.EXACT) return true;
        if (state == Identity.CONFLICT) return false;
        try {
            ingredients.insert(node(name));
            return true;
        } catch (DuplicateKeyException e) {
            return identity(name) == Identity.EXACT;
        }
    }

    private Identity identity(String name) {
        var match = new KnowledgeIngredientIdentityIndex(ingredients.findAll()).resolve(name);
        if (match.ambiguous()) return Identity.CONFLICT;
        if (match.ingredient() == null) return Identity.ABSENT;
        if (KnowledgeIngredientIdentityIndex.normalize(name).equals(
                KnowledgeIngredientIdentityIndex.normalize(match.ingredient().getCanonicalName()))) {
            return Identity.EXACT;
        }
        return Identity.CONFLICT;
    }

    private KnowledgeIngredient node(String name) {
        return KnowledgeIngredient.builder()
                .id(MemberPhotoGraphCatalog.VERSION + ":" + name.toLowerCase(Locale.ROOT))
                .canonicalName(name)
                .name(name.substring(0, 1).toUpperCase(Locale.ROOT) + name.substring(1))
                .aliases(List.of()).category("produce").commonUnits(List.of())
                .allergenFlags(null).substitutions(List.of()).build();
    }
}
