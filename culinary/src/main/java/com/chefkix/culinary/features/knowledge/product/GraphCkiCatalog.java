package com.chefkix.culinary.features.knowledge.product;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.chefkix.culinary.features.knowledge.identity.IngredientIdentityKey;

import java.io.IOException;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.Optional;

/**
 * Graph-local bindings. Reserved IDs identify a graph record for review only;
 * they must never be used to infer a FooDB/USDA identity or allergen claim.
 */
public final class GraphCkiCatalog {
    private static final String RESOURCE = "/knowledge/chefkix-ingredient-identities-v2-draft.json";
    private static final Map<String, Binding> BINDINGS = load();

    private GraphCkiCatalog() {}

    public record Binding(String graphName, String ckiId, String status) {}

    public static Optional<Binding> find(String graphName) {
        return Optional.ofNullable(BINDINGS.get(IngredientIdentityKey.normalize(graphName)));
    }

    public static Map<String, Binding> bindings() {
        return BINDINGS;
    }

    private static Map<String, Binding> load() {
        try (var input = GraphCkiCatalog.class.getResourceAsStream(RESOURCE)) {
            if (input == null) throw new IllegalStateException("Missing graph CKI bindings");
            var root = new ObjectMapper().readTree(input);
            if (!"chefkix.ingredient-identity-draft.v2".equals(root.path("schema").asText()))
                throw new IllegalStateException("Invalid graph CKI schema");
            if (!"active_graph_bindings_provisional".equals(root.path("status").asText()))
                throw new IllegalStateException("Invalid graph CKI catalog status");
            var identities = new LinkedHashMap<String, String>();
            for (var row : root.path("identities")) {
                String id = row.path("id").asText();
                if (!id.matches("CKI-[0-9]{4}") || identities.putIfAbsent(id, row.path("status").asText()) != null)
                    throw new IllegalStateException("Invalid or duplicate CKI");
            }
            var bindings = new LinkedHashMap<String, Binding>();
            for (var row : root.path("graphBindings")) {
                var binding = new Binding(row.path("graphName").asText(), row.path("ckiId").asText(),
                        row.path("status").asText());
                String key = IngredientIdentityKey.normalize(binding.graphName());
                if (key.isBlank() || !identities.containsKey(binding.ckiId())
                        || !java.util.Set.of("existing_v1", "proposed_new", "reserved_needs_review", "proposed_alias")
                                .contains(binding.status()) || bindings.putIfAbsent(key, binding) != null)
                    throw new IllegalStateException("Invalid or duplicate graph CKI binding");
            }
            // Inventory size may grow with a reviewed release. The pinned
            // snapshot tests verify the current release count separately.
            if (bindings.isEmpty() || identities.isEmpty())
                throw new IllegalStateException("Empty graph CKI inventory");
            return Map.copyOf(bindings);
        } catch (IOException exception) {
            throw new IllegalStateException("Cannot load graph CKI bindings", exception);
        }
    }
}
