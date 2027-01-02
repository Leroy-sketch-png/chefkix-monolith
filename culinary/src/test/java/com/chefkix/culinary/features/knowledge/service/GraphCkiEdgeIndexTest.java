package com.chefkix.culinary.features.knowledge.service;

import com.chefkix.culinary.features.knowledge.entity.KnowledgeIngredient;
import org.junit.jupiter.api.Test;

import java.util.List;

import static org.junit.jupiter.api.Assertions.*;

class GraphCkiEdgeIndexTest {
    @Test void preciseTargetsCannotUseTheBroaderIngredientCki() {
        var lemon = node("lemon", "CKI-0039");
        var juice = node("lemon juice", "CKI-0230");
        var zest = node("lemon zest", "CKI-0231");
        var goat = node("goat meat", "CKI-0139");
        var lamb = node("lamb", "CKI-0229");
        var index = new GraphCkiEdgeIndex(List.of(lemon, juice, zest, goat, lamb));
        assertSame(juice, index.resolve(edge("Lemon juice", "CKI-0230")).target());
        assertSame(zest, index.resolve(edge("Lemon zest", "CKI-0231")).target());
        assertSame(lamb, index.resolve(edge("Lamb", "CKI-0229")).target());
        assertNull(index.resolve(edge("lemon juice", "CKI-0039")).target());
        assertNull(index.resolve(edge("lemon zest", "CKI-0039")).target());
        assertNull(index.resolve(edge("lamb", "CKI-0139")).target());
    }
    private KnowledgeIngredient node(String name, String id) {
        return KnowledgeIngredient.builder().canonicalName(name).name(name).ckiId(id).build();
    }

    private KnowledgeIngredient.Substitution edge(String name, String id) {
        return KnowledgeIngredient.Substitution.builder().alternative(name).alternativeCkiId(id).build();
    }

    @Test void followsIdAfterRenameAndFallsBackForLegacyEdges() {
        var butter = node("cultured butter", "CKI-0001");
        butter.setAliases(List.of("old butter"));
        var index = new GraphCkiEdgeIndex(List.of(butter));
        assertSame(butter, index.resolve(edge("old butter", "CKI-0001")).target());
        assertSame(butter, index.resolve(edge("cultured butter", null)).target());
    }

    @Test void rejectsConflictingAndMissingIds() {
        var a = node("butter", "CKI-0001");
        var b = node("ghee", "CKI-0002");
        var index = new GraphCkiEdgeIndex(List.of(a, b));
        assertNull(index.resolve(edge("ghee", "CKI-0001")).target());
        assertNull(index.resolve(edge("ghee", "CKI-9999")).target());
        assertNull(index.resolve(edge("unknown butter", "CKI-0001")).target());
        var review = edge("ghee", null);
        review.setAlternativeCkiStatus("needs_review");
        assertNull(index.resolve(review).target());
    }

    @Test void sharedIdRequiresUnambiguousName() {
        var a = node("shallot", "CKI-0062");
        var b = node("shallots", "CKI-0062");
        var index = new GraphCkiEdgeIndex(List.of(a, b));
        assertSame(a, index.resolve(edge("shallot", "CKI-0062")).target());
        assertNull(index.resolve(edge("unknown", "CKI-0062")).target());
    }

    @Test void sourceUsesCkiAndNeverFallsBackOnConflict() {
        var chicken = node("chicken", "CKI-0014");
        var rice = node("rice", "CKI-0058");
        var index = new GraphCkiEdgeIndex(List.of(chicken, rice));
        assertSame(chicken, index.resolveSource("chicken", "CKI-0014").target());
        assertSame(chicken, index.resolveSource("chicken", null).target());
        assertEquals("cki_name_conflict", index.resolveSource("chicken", "CKI-0058").reason());
        assertNull(index.resolveSource("chicken", "CKI-9999").target());
    }
}
