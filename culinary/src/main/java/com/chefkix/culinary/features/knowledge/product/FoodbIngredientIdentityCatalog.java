package com.chefkix.culinary.features.knowledge.product;

import com.chefkix.culinary.features.knowledge.dto.PhotoSubstitutionResponse;

import java.util.Optional;

/**
 * Exact source identity mappings keyed by the versioned ChefKix identity registry.
 *
 * FooDB's numeric Food.id values are used by the pinned product graph namespace. FooDB's public_id
 * is recorded as a cross-check because it is a separate field and must not replace Food.id. Lookup
 * accepts reviewed seed names and the separately pinned exact-name expansion.
 * Graph aliases and forms do not inherit source IDs.
 */
public final class FoodbIngredientIdentityCatalog {
    public static final String RELEASE = "FooDB 1.0 JSON 2020-04-07";
    public static final String FOOD_JSON_SHA256 =
            "c8a0bcd193ea37b11f7a2e5ade6306fe27309a4bda2e390924548483ec7c881e";

    private FoodbIngredientIdentityCatalog() {}

    /** Exact source-record references; graph aliases and forms do not inherit source IDs. */
    public static Optional<Identity> resolve(String graphCanonicalName) {
        var seed = ChefKixIngredientIdentityCatalog.resolveCanonicalName(graphCanonicalName)
                .filter(identity -> identity.foodb() != null)
                .map(identity -> new Identity(identity.id(), identity.foodb().foodId(),
                        identity.foodb().officialName(), identity.foodb().publicId(),
                        RELEASE, FOOD_JSON_SHA256));
        if (seed.isPresent()) return seed;
        // Keep every existing seed, alias and preparation boundary in force.
        if (graphCanonicalName == null || graphCanonicalName.isBlank()
                || ChefKixIngredientIdentityCatalog.resolveGraphName(
                        FoodbExactNameExpansion.normalize(graphCanonicalName)).kind()
                != ChefKixIngredientIdentityCatalog.ResolutionKind.UNKNOWN) return Optional.empty();
        return FoodbExactNameExpansion.resolve(graphCanonicalName);
    }

    /** Resolve both ends only through the reviewed, pinned exact-name crosswalk. */
    public static PhotoSubstitutionResponse.ProductGraphPairIdentity resolvePair(
            String originalName, String candidateName) {
        Identity original = resolve(originalName).orElse(null);
        Identity candidate = resolve(candidateName).orElse(null);
        String originalIdentityId = graphIdentityId(originalName);
        String candidateIdentityId = graphIdentityId(candidateName);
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
