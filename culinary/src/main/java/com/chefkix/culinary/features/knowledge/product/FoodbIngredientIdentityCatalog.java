package com.chefkix.culinary.features.knowledge.product;

import com.chefkix.culinary.features.knowledge.dto.PhotoSubstitutionResponse;

import java.util.LinkedHashMap;
import java.util.Locale;
import java.util.Map;
import java.util.Optional;

/**
 * Explicit exact-name crosswalk from selected ingredient-KG canonical nodes to FooDB 1.0 Food rows.
 *
 * The IDs below are FooDB's numeric Food.id values, which are the IDs used by the pinned product
 * graph namespace. FooDB's public_id is recorded as a cross-check because it is a separate field
 * and must not be substituted for numeric Food.id. This table deliberately has no fuzzy lookup.
 */
public final class FoodbIngredientIdentityCatalog {
    public static final String RELEASE = "FooDB 1.0 JSON 2020-04-07";
    public static final String FOOD_JSON_SHA256 =
            "c8a0bcd193ea37b11f7a2e5ade6306fe27309a4bda2e390924548483ec7c881e";

    private static final Map<String, Identity> IDENTITIES;

    static {
        Map<String, Identity> entries = new LinkedHashMap<>();
        add(entries, "almond milk", "969", "Almond milk", "FOOD00937");
        add(entries, "avocado oil", "977", "Avocado oil", "FOOD00945");
        add(entries, "butter", "667", "Butter", "FOOD00648");
        add(entries, "buttermilk", "714", "Buttermilk", "FOOD00692");
        add(entries, "chicken", "334", "Chicken", "FOOD00329");
        add(entries, "coconut milk", "970", "Coconut milk", "FOOD00938");
        add(entries, "coconut oil", "973", "Coconut oil", "FOOD00941");
        add(entries, "eggs", "633", "Eggs", "FOOD00619");
        add(entries, "flour", "825", "Flour", "FOOD00799");
        add(entries, "garlic", "8", "Garlic", "FOOD00008");
        add(entries, "ginger", "206", "Ginger", "FOOD00206");
        add(entries, "honey", "643", "Honey", "FOOD00626");
        add(entries, "ketchup", "781", "Ketchup", "FOOD00756");
        add(entries, "lemon", "54", "Lemon", "FOOD00054");
        add(entries, "lime", "53", "Lime", "FOOD00053");
        add(entries, "olive oil", "941", "Olive oil", "FOOD00909");
        add(entries, "parsley", "131", "Parsley", "FOOD00131");
        add(entries, "pasta", "274", "Pasta", "FOOD00273");
        add(entries, "quinoa", "450", "Quinoa", "FOOD00441");
        add(entries, "rice", "125", "Rice", "FOOD00125");
        add(entries, "salt", "666", "Salt", "FOOD00647");
        add(entries, "soy sauce", "716", "Soy sauce", "FOOD00694");
        add(entries, "sugar", "670", "Sugar", "FOOD00651");
        add(entries, "tofu", "718", "Tofu", "FOOD00696");
        add(entries, "turkey", "505", "Turkey", "FOOD00494");
        IDENTITIES = Map.copyOf(entries);
    }

    private FoodbIngredientIdentityCatalog() {}

    /** Exact KG canonical-name lookup after harmless case/whitespace normalization only. */
    public static Optional<Identity> resolve(String graphCanonicalName) {
        if (graphCanonicalName == null || graphCanonicalName.isBlank()) return Optional.empty();
        return Optional.ofNullable(IDENTITIES.get(normalize(graphCanonicalName)));
    }

    /** Resolve both ends only through the reviewed, pinned exact-name crosswalk. */
    public static PhotoSubstitutionResponse.ProductGraphPairIdentity resolvePair(
            String originalName, String candidateName) {
        Identity original = resolve(originalName).orElse(null);
        Identity candidate = resolve(candidateName).orElse(null);
        return new PhotoSubstitutionResponse.ProductGraphPairIdentity(
                original != null && candidate != null ? "resolved" : "unresolved",
                original == null ? null : original.foodId(),
                original == null ? null : original.officialName(),
                original == null ? null : original.publicId(),
                candidate == null ? null : candidate.foodId(),
                candidate == null ? null : candidate.officialName(),
                candidate == null ? null : candidate.publicId(),
                RELEASE,
                FOOD_JSON_SHA256);
    }

    private static void add(Map<String, Identity> entries, String graphName,
                            String foodId, String officialName, String publicId) {
        Identity identity = new Identity(foodId, officialName, publicId, RELEASE, FOOD_JSON_SHA256);
        if (entries.putIfAbsent(normalize(graphName), identity) != null) {
            throw new IllegalStateException("duplicate FooDB crosswalk key: " + graphName);
        }
    }

    private static String normalize(String value) {
        return value.trim().replaceAll("\\s+", " ").toLowerCase(Locale.ROOT);
    }

    public record Identity(String foodId, String officialName, String publicId,
                           String release, String sourceFoodJsonSha256) {}
}
