package com.chefkix.culinary.features.knowledge.product;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.chefkix.culinary.features.knowledge.identity.IngredientIdentityKey;

import java.io.IOException;
import java.io.InputStream;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Optional;
import java.util.Set;

/** Versioned ChefKix ingredient identities for the currently authored substitution-seed scope. */
public final class ChefKixIngredientIdentityCatalog {
    public static final String CATALOG_ID = "chefkix-seed-ingredient-identities";
    public static final String VERSION = "1.0.0";
    public static final int IDENTITY_COUNT = 79;
    private static final String GRAPH_ALIAS_POLICY =
            "Graph lookup only. Aliases do not inherit FooDB or other source identities.";
    private static final String ENDPOINT_ROLE_DEFINITION =
            "SOURCE, CANDIDATE, and BOTH describe usage in the authored substitution edges only.";
    private static final String IDENTIFIER_POLICY =
            "IDs are explicit values, not generated from labels; retain assigned IDs across label changes and never recycle retired IDs.";
    private static final List<SeedSource> EXPECTED_SEED_SOURCES = List.of(
            new SeedSource("culinary/src/main/java/com/chefkix/culinary/features/knowledge/service/KnowledgeGraphSeeder.java",
                    "4D451E1AC69EF9004F1E47C643B6FDF886F48D226A3E989192C757B32B686A40"),
            new SeedSource("culinary/src/main/java/com/chefkix/culinary/features/knowledge/service/KnowledgeIngredientSeedCatalog.java",
                    "635C2E6728680646FF8B8A84CED7BA13ECCAC5487DFA26FF62F36197EDD3FEDF"));
    private static final String EXPECTED_ENDPOINT_INVENTORY =
            "evidence/member-m01-all-seed-pairs-crosswalk-20261208.md";

    private static final String RESOURCE = "/knowledge/chefkix-ingredient-identities-v1.json";
    private static final ObjectMapper JSON = new ObjectMapper();
    private static final LoadedCatalog CATALOG = load();

    private ChefKixIngredientIdentityCatalog() {}

    public static List<Identity> identities() {
        return CATALOG.document().identities();
    }

    public static List<FormVariant> forms() {
        return CATALOG.document().forms();
    }

    public static Provenance provenance() {
        return CATALOG.document().provenance();
    }

    public static String scope() {
        return CATALOG.document().scope();
    }

    public static String identifierPolicy() {
        return CATALOG.document().identifierPolicy();
    }

    public static Set<String> ambiguousNames() {
        return CATALOG.ambiguousNames();
    }

    public static Optional<Identity> findById(String id) {
        return Optional.ofNullable(CATALOG.byId().get(id));
    }

    /** Exact canonical identity lookup; aliases and forms are intentionally not promoted. */
    public static Optional<Identity> resolveCanonicalName(String name) {
        if (name == null || name.isBlank()) return Optional.empty();
        String normalized = normalize(name);
        if (CATALOG.ambiguousNames().contains(normalized)) return Optional.empty();
        return Optional.ofNullable(CATALOG.byCanonicalName().get(normalized));
    }

    /** Graph-only resolution exposes aliases and forms without treating them as source identities. */
    public static NameResolution resolveGraphName(String name) {
        if (name == null || name.isBlank()) return new NameResolution(ResolutionKind.UNKNOWN, null, null);
        String normalized = normalize(name);
        if (CATALOG.ambiguousNames().contains(normalized)) {
            return new NameResolution(ResolutionKind.AMBIGUOUS, null, null);
        }
        Identity canonical = CATALOG.byCanonicalName().get(normalized);
        if (canonical != null) return new NameResolution(ResolutionKind.CANONICAL, canonical, null);

        FormVariant form = CATALOG.byFormName().get(normalized);
        if (form != null) return new NameResolution(ResolutionKind.FORM_VARIANT, null, form);

        Set<Identity> aliases = CATALOG.byGraphAlias().get(normalized);
        if (aliases == null || aliases.isEmpty()) return new NameResolution(ResolutionKind.UNKNOWN, null, null);
        if (aliases.size() > 1) return new NameResolution(ResolutionKind.AMBIGUOUS, null, null);
        return new NameResolution(ResolutionKind.GRAPH_ALIAS_ONLY, aliases.iterator().next(), null);
    }

    private static LoadedCatalog load() {
        try (InputStream input = ChefKixIngredientIdentityCatalog.class.getResourceAsStream(RESOURCE)) {
            if (input == null) throw new IllegalStateException("missing ingredient identity catalog resource");
            CatalogDocument document = JSON.readValue(input, CatalogDocument.class);
            return validate(document);
        } catch (IOException exception) {
            throw new IllegalStateException("could not load ingredient identity catalog", exception);
        }
    }

    private static LoadedCatalog validate(CatalogDocument document) {
        if (document == null
                || !CATALOG_ID.equals(document.catalogId())
                || !VERSION.equals(document.version())
                || !GRAPH_ALIAS_POLICY.equals(document.graphAliasPolicy())
                || document.identitySemantics() == null || document.identitySemantics().isBlank()
                || !IDENTIFIER_POLICY.equals(document.identifierPolicy())
                || !ENDPOINT_ROLE_DEFINITION.equals(document.endpointRoleDefinition())
                || document.scope() == null || document.scope().isBlank()
                || document.provenance() == null
                || !EXPECTED_SEED_SOURCES.equals(document.provenance().seedSources())
                || !EXPECTED_ENDPOINT_INVENTORY.equals(document.provenance().endpointInventory())
                || !FoodbIngredientIdentityCatalog.RELEASE.equals(document.provenance().foodbRelease())
                || !FoodbIngredientIdentityCatalog.FOOD_JSON_SHA256
                .equals(document.provenance().foodJsonSha256())
                || document.identities() == null
                || document.identities().size() != IDENTITY_COUNT
                || document.forms() == null) {
            throw new IllegalStateException("invalid ingredient identity catalog metadata or scope");
        }
        if (document.provenance().seedSources() == null
                || document.identities().stream().anyMatch(identity -> identity == null
                || identity.graphAliases() == null || identity.forms() == null)
                || document.forms().stream().anyMatch(form -> form == null)) {
            throw new IllegalStateException("ingredient identity catalog has missing source or term data");
        }
        document = freeze(document);

        Map<String, Identity> byId = new LinkedHashMap<>();
        Map<String, Identity> byCanonicalName = new LinkedHashMap<>();
        Map<String, Set<Identity>> byGraphAlias = new LinkedHashMap<>();
        Set<String> foodIds = new LinkedHashSet<>();
        int mappedFoodCount = 0;
        for (Identity identity : document.identities()) {
            if (identity == null
                    || identity.id() == null || !identity.id().matches("CKI-[0-9]{4}")
                    || identity.canonicalName() == null || identity.canonicalName().isBlank()
                    || identity.displayName() == null || identity.displayName().isBlank()
                    || identity.endpointRole() == null
                    || identity.graphAliases() == null
                    || identity.forms() == null
                    || byId.putIfAbsent(identity.id(), identity) != null
                    || byCanonicalName.putIfAbsent(normalize(identity.canonicalName()), identity) != null) {
                throw new IllegalStateException("invalid or duplicate ingredient identity entry");
            }
            for (String alias : identity.graphAliases()) {
                if (alias == null || alias.isBlank()) {
                    throw new IllegalStateException("blank graph alias in ingredient identity catalog");
                }
                byGraphAlias.computeIfAbsent(normalize(alias), ignored -> new LinkedHashSet<>()).add(identity);
            }
            if (identity.foodb() != null) {
                FoodbIdentity foodb = identity.foodb();
                if (foodb.foodId() == null || !foodb.foodId().matches("[1-9][0-9]*")
                        || foodb.officialName() == null || foodb.officialName().isBlank()
                        || foodb.publicId() == null || !foodb.publicId().matches("FOOD[0-9]{5}")) {
                    throw new IllegalStateException("invalid FooDB identity mapping");
                }
                if (!foodIds.add(foodb.foodId())) {
                    throw new IllegalStateException("duplicate FooDB Food.id in ingredient identity catalog");
                }
                mappedFoodCount++;
            }
        }
        if (mappedFoodCount != 25) {
            throw new IllegalStateException("unexpected reviewed FooDB mapping count");
        }

        Set<String> formIds = new LinkedHashSet<>();
        Map<String, FormVariant> byFormName = new LinkedHashMap<>();
        Set<String> ambiguousNames = new LinkedHashSet<>();
        byGraphAlias.forEach((name, matches) -> {
            if (matches.size() > 1 || byCanonicalName.containsKey(name)) ambiguousNames.add(name);
        });
        for (FormVariant form : document.forms()) {
            if (form == null || form.id() == null || !form.id().matches("CKF-[0-9]{4}")
                    || form.name() == null || form.name().isBlank()
                    || !byId.containsKey(form.parentIngredientId())
                    || form.relationship() == null || form.sourcePath() == null
                    || form.foodbMappingAllowed()
                    || !formIds.add(form.id())
                    || byFormName.putIfAbsent(normalize(form.name()), form) != null) {
                throw new IllegalStateException("invalid or duplicate ingredient form variant");
            }
            String normalizedForm = normalize(form.name());
            if (byCanonicalName.containsKey(normalizedForm) || byGraphAlias.containsKey(normalizedForm)) {
                ambiguousNames.add(normalizedForm);
            }
        }

        Map<String, Set<Identity>> immutableAliases = new LinkedHashMap<>();
        byGraphAlias.forEach((name, matches) -> immutableAliases.put(name, Set.copyOf(matches)));
        return new LoadedCatalog(document, Map.copyOf(byId), Map.copyOf(byCanonicalName),
                Map.copyOf(immutableAliases), Map.copyOf(byFormName), Set.copyOf(ambiguousNames));
    }

    private static String normalize(String value) {
        return IngredientIdentityKey.normalize(value);
    }

    private static CatalogDocument freeze(CatalogDocument document) {
        List<Identity> identities = document.identities().stream()
                .map(identity -> new Identity(identity.id(), identity.canonicalName(), identity.displayName(),
                        identity.endpointRole(), List.copyOf(identity.graphAliases()),
                        List.copyOf(identity.forms()), identity.foodb()))
                .toList();
        List<FormVariant> forms = List.copyOf(document.forms());
        Provenance provenance = document.provenance();
        Provenance frozenProvenance = new Provenance(List.copyOf(provenance.seedSources()),
                provenance.endpointInventory(), provenance.foodbRelease(), provenance.foodJsonSha256());
        return new CatalogDocument(document.catalogId(), document.version(), document.authoredAt(),
                document.scope(), document.graphAliasPolicy(), document.identitySemantics(),
                document.identifierPolicy(), document.endpointRoleDefinition(), frozenProvenance, identities, forms);
    }

    public enum EndpointRole {
        SOURCE,
        CANDIDATE,
        BOTH
    }

    public enum ResolutionKind {
        CANONICAL,
        GRAPH_ALIAS_ONLY,
        FORM_VARIANT,
        AMBIGUOUS,
        UNKNOWN
    }

    public record Identity(
            String id,
            String canonicalName,
            String displayName,
            EndpointRole endpointRole,
            List<String> graphAliases,
            List<String> forms,
            FoodbIdentity foodb) {}

    public record FoodbIdentity(String foodId, String officialName, String publicId) {}

    public record FormVariant(
            String id,
            String name,
            String parentIngredientId,
            String relationship,
            String sourcePath,
            boolean foodbMappingAllowed) {}

    public record SeedSource(String path, String sha256) {}

    public record Provenance(
            List<SeedSource> seedSources,
            String endpointInventory,
            String foodbRelease,
            String foodJsonSha256) {}

    public record NameResolution(ResolutionKind kind, Identity identity, FormVariant form) {}

    private record CatalogDocument(
            String catalogId,
            String version,
            String authoredAt,
            String scope,
            String graphAliasPolicy,
            String identitySemantics,
            String identifierPolicy,
            String endpointRoleDefinition,
            Provenance provenance,
            List<Identity> identities,
            List<FormVariant> forms) {}

    private record LoadedCatalog(
            CatalogDocument document,
            Map<String, Identity> byId,
            Map<String, Identity> byCanonicalName,
            Map<String, Set<Identity>> byGraphAlias,
            Map<String, FormVariant> byFormName,
            Set<String> ambiguousNames) {}
}
