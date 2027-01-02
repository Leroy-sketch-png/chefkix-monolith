package com.chefkix.culinary.features.knowledge.product;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.*;

class GraphCkiCatalogTest {
    @Test
    void preservesInventoryAndSeparatesProvisionalBindings() {
        var bindings = GraphCkiCatalog.bindings().values();
        assertEquals(229, bindings.size());
        assertEquals(228, bindings.stream().map(GraphCkiCatalog.Binding::ckiId).distinct().count());
        assertEquals(79, bindings.stream().filter(b -> b.status().equals("existing_v1")).count());
        assertEquals(40, bindings.stream().filter(b -> b.status().equals("reserved_needs_review")).count());
        assertEquals("CKI-0062", GraphCkiCatalog.find("shallot").orElseThrow().ckiId());
        assertTrue(GraphCkiCatalog.find("unregistered ingredient").isEmpty());
    }
}
