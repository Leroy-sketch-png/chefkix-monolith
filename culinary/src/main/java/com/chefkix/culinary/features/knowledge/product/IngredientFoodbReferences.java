package com.chefkix.culinary.features.knowledge.product;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.io.IOException;
import java.io.InputStream;
import java.text.Normalizer;
import java.util.LinkedHashMap;
import java.util.Locale;
import java.util.Map;
import java.util.Optional;
import java.util.regex.Pattern;

/** Source-specific synonyms. Graph aliases and prepared forms do not inherit a source ID. */
final class IngredientFoodbReferences {
    private static final Pattern QUANTITY = Pattern.compile(
            "^(?:\\d+\\s+\\d+\\s*/\\s*\\d+|\\d+\\s*/\\s*\\d+|\\d+(?:\\.\\d+)?|[¼½¾⅓⅔⅛⅜⅝⅞])\\s*"
                    + "(?:(?:kg|g|mg|ml|l|oz|lb|tsp|tbsp|tablespoons?|teaspoons?|cups?|grams?|kilograms?|"
                    + "milliliters?|liters?|pounds?|ounces?|cloves?)\\b\\.?\\s*(?:of\\s+)?)?");
    private static final Map<String, FoodbIngredientIdentityCatalog.Identity> BY_NAME = load();

    static Optional<FoodbIngredientIdentityCatalog.Identity> byCki(String id) {
        if (id == null || id.isBlank()) return Optional.empty();
        return BY_NAME.values().stream().filter(value -> id.equals(value.chefkixIdentityId())).findFirst();
    }

    private IngredientFoodbReferences() {}

    static Optional<FoodbIngredientIdentityCatalog.Identity> resolve(String input) {
        if (input == null || input.isBlank() || input.length() > 240) return Optional.empty();
        String name = QUANTITY.matcher(normalize(input)).replaceFirst("").trim();
        if (name.contains("+") || name.contains("/") || name.matches(".*\\s(?:and|or|mixed with)\\s.*")) {
            return Optional.empty();
        }
        return Optional.ofNullable(BY_NAME.get(name));
    }

    private static String normalize(String value) {
        return Normalizer.normalize(value, Normalizer.Form.NFC).toLowerCase(Locale.ROOT)
                .replace('\u2019', '\'').replace('\u2018', '\'')
                .replaceAll("[_\\-‐‑–—]", " ").replaceAll("[\\s\\p{Z}]+", " ").strip();
    }

    private static Map<String, FoodbIngredientIdentityCatalog.Identity> load() {
        try (InputStream input = IngredientFoodbReferences.class.getResourceAsStream(
                "/knowledge/ingredient-foodb-references-v2.json")) {
            if (input == null) throw new IllegalStateException("Missing ingredient source references");
            JsonNode document = new ObjectMapper().readTree(input);
            if (document.path("version").asInt() != 2
                    || !FoodbIngredientIdentityCatalog.RELEASE.equals(document.path("sourceRelease").asText())
                    || !FoodbIngredientIdentityCatalog.FOOD_JSON_SHA256
                    .equals(document.path("sourceFoodJsonSha256").asText())
                    || !document.path("mappings").isArray()) {
                throw new IllegalStateException("Invalid ingredient source reference metadata");
            }
            Map<String, FoodbIngredientIdentityCatalog.Identity> names = new LinkedHashMap<>();
            for (JsonNode row : document.path("mappings")) {
                var ingredient = ChefKixIngredientIdentityCatalog.findById(row.path("chefkixId").asText())
                        .orElseThrow(() -> new IllegalStateException("Unknown ChefKix reference identity"));
                if (!ingredient.canonicalName().equals(row.path("canonicalName").asText())
                        || !row.path("foodId").asText().matches("[1-9][0-9]*")
                        || !row.path("publicId").asText().matches("FOOD[0-9]{5}")
                        || row.path("officialName").asText().isBlank()
                        || row.path("basis").asText().isBlank()
                        || !row.path("aliases").isArray()) {
                    throw new IllegalStateException("Invalid ingredient source reference");
                }
                var identity = new FoodbIngredientIdentityCatalog.Identity(
                        ingredient.id(), row.path("foodId").asText(), row.path("officialName").asText(),
                        row.path("publicId").asText(), FoodbIngredientIdentityCatalog.RELEASE,
                        FoodbIngredientIdentityCatalog.FOOD_JSON_SHA256);
                if (row.path("acceptCanonical").asBoolean()) register(names, ingredient.canonicalName(), identity);
                if (row.path("acceptCanonical").asBoolean()
                        || !normalize(identity.officialName()).equals(normalize(ingredient.canonicalName()))) {
                    register(names, identity.officialName(), identity);
                }
                for (JsonNode alias : row.path("aliases")) register(names, alias.asText(), identity);
            }
            return Map.copyOf(names);
        } catch (IOException exception) {
            throw new IllegalStateException("Could not load ingredient source references", exception);
        }
    }

    private static void register(Map<String, FoodbIngredientIdentityCatalog.Identity> names,
                                 String name, FoodbIngredientIdentityCatalog.Identity identity) {
        String normalized = normalize(name);
        if (normalized.isBlank()) throw new IllegalStateException("Blank ingredient source alias");
        var previous = names.putIfAbsent(normalized, identity);
        if (previous != null && !previous.equals(identity)) {
            throw new IllegalStateException("Ambiguous ingredient source alias " + normalized);
        }
    }
}
