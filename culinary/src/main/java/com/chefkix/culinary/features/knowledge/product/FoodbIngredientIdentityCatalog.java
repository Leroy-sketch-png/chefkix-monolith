package com.chefkix.culinary.features.knowledge.product;

import com.chefkix.culinary.features.knowledge.dto.PhotoSubstitutionResponse;

import java.util.Optional;

/**
 * Exact source identity mappings keyed by the versioned ChefKix identity registry.
 *
 * FooDB's numeric Food.id values are used by the pinned product graph namespace. FooDB's public_id
 * is recorded as a cross-check because it is a separate field and must not replace Food.id. Lookup
 * accepts canonical names and source-specific synonyms. Source IDs are not inherited through graph aliases.
 */
public final class FoodbIngredientIdentityCatalog {
    public static final String RELEASE = "FooDB 1.0 JSON 2020-04-07";
    public static final String FOOD_JSON_SHA256 =
            "c8a0bcd193ea37b11f7a2e5ade6306fe27309a4bda2e390924548483ec7c881e";

    private FoodbIngredientIdentityCatalog() {}

    /** Canonical IDs plus source-specific synonyms checked against the pinned Food records. */
    public static Optional<Identity> resolve(String graphCanonicalName) {
        // The reviewed source catalog can narrow historical registry mappings.
        // In particular, FooDB's "Lime" is Key lime, not every possible lime.
        var reviewed = IngredientFoodbReferences.resolve(graphCanonicalName);
        if (graphCanonicalName == null ||
                ChefKixIngredientIdentityCatalog.resolveGraphName(
                        FoodbExactNameExpansion.normalize(graphCanonicalName)).kind()
                        != ChefKixIngredientIdentityCatalog.ResolutionKind.UNKNOWN) return reviewed;
        // Exact source names do not acquire ChefKix IDs through source synonyms.
        return FoodbExactNameExpansion.resolve(graphCanonicalName).or(() -> reviewed);
    }

    /** Resolve a graph node through its CKI while retaining source-specific
     * form restrictions. A shared CKI alone cannot prove an exact FooDB food.
     */
    public static Optional<Identity> resolveGraphNode(String ckiId, String sourceName) {
        return resolveGraphNode(ckiId, sourceName, sourceName);
    }

    public static Optional<Identity> resolveGraphNode(String ckiId, String sourceName, String graphCanonicalName) {
        if (ckiId == null || ckiId.isBlank()) return resolve(sourceName);
        // A source-only FoodDB hit must never validate an unrelated graph CKI.
        if (GraphCkiCatalog.find(graphCanonicalName).filter(binding -> ckiId.equals(binding.ckiId())).isEmpty())
            return Optional.empty();
        var byId = IngredientFoodbReferences.byCki(ckiId);
        if (byId.isPresent()) {
            // A graph alias may be absent from the older CKI name catalog but
            // explicitly reviewed in the FooDB crosswalk (for example shallot).
            // Prefer only that exact source alias when it agrees with the CKI.
            var reviewed = IngredientFoodbReferences.resolve(sourceName)
                    .filter(value -> ckiId.equals(value.chefkixIdentityId())
                            && byId.get().foodId().equals(value.foodId()));
            if (reviewed.isPresent()) return reviewed;
            var named = resolve(sourceName);
            return named.filter(value -> ckiId.equals(value.chefkixIdentityId())
                    && byId.get().foodId().equals(value.foodId()));
        }
        // Exact source-only records have no reviewed ChefKix binding.
        return resolve(sourceName).filter(value -> value.chefkixIdentityId() == null);
    }

    /** Resolve both ends through the pinned canonical and source-synonym catalogs. */
    public static PhotoSubstitutionResponse.ProductGraphPairIdentity resolvePair(
            String originalName, String candidateName) {
        Identity original = resolve(originalName).orElse(null);
        Identity candidate = resolve(candidateName).orElse(null);
        String originalIdentityId = original == null ? graphIdentityId(originalName) : original.chefkixIdentityId();
        String candidateIdentityId = candidate == null ? graphIdentityId(candidateName) : candidate.chefkixIdentityId();
        return new PhotoSubstitutionResponse.ProductGraphPairIdentity(
                original != null && candidate != null ? "resolved" : "unresolved",
                originalIdentityId,
                original == null ? null : original.foodId(),
                original == null ? null : original.officialName(),
                original == null ? null : original.publicId(),
                candidateIdentityId,
                candidate == null ? null : candidate.foodId(),
                candidate == null ? null : candidate.officialName(),
                candidate == null ? null : candidate.publicId(),
                RELEASE,
                FOOD_JSON_SHA256);
    }

    /** Keep a reviewed graph alias attached to its ChefKix identity without promoting it to FooDB. */
    private static String graphIdentityId(String name) {
        var resolution = ChefKixIngredientIdentityCatalog.resolveGraphName(name);
        return switch (resolution.kind()) {
            case CANONICAL, GRAPH_ALIAS_ONLY -> resolution.identity().id();
            case FORM_VARIANT, AMBIGUOUS, UNKNOWN -> null;
        };
    }

    public record Identity(String chefkixIdentityId, String foodId, String officialName, String publicId,
                           String release, String sourceFoodJsonSha256) {}
}
