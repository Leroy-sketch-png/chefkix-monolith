package com.chefkix.culinary.features.knowledge.product;

import com.fasterxml.jackson.core.JsonFactory;
import com.fasterxml.jackson.core.StreamReadFeature;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.io.InputStream;
import java.security.MessageDigest;
import java.util.HashSet;
import java.util.HexFormat;
import java.util.LinkedHashMap;
import java.util.Locale;
import java.util.Map;
import java.util.Optional;

/** Versioned exact source-record references for additional application ingredient names. */
final class FoodbExactNameExpansion {
    static final String SHA256 = "262d686738432591624de1465afacbd053715e39ed8cbe6fd84ee49ce4f48135";
    static final String RESOURCE = "/knowledge/foodb-exact-name-expansion-v1.json";
    private static final Map<String, FoodbIngredientIdentityCatalog.Identity> ENTRIES = load();

    private FoodbExactNameExpansion() {}

    static Optional<FoodbIngredientIdentityCatalog.Identity> resolve(String name) {
        if (name == null || name.isBlank() || name.length() > 120) return Optional.empty();
        return Optional.ofNullable(ENTRIES.get(normalize(name)));
    }

    static String normalize(String name) {
        return name.trim().replace('_', ' ').replaceAll("\\s+", " ").toLowerCase(Locale.ROOT);
    }

    private static Map<String, FoodbIngredientIdentityCatalog.Identity> load() {
        try (InputStream input = FoodbExactNameExpansion.class.getResourceAsStream(RESOURCE)) {
            if (input == null) throw new IllegalStateException("missing FooDB expansion");
            return validate(input.readAllBytes());
        } catch (Exception error) {
            throw new IllegalStateException("could not load verified FooDB expansion", error);
        }
    }

    static Map<String, FoodbIngredientIdentityCatalog.Identity> validate(byte[] bytes) throws Exception {
        if (!SHA256.equals(HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(bytes)))) {
            throw new IllegalStateException("FooDB expansion digest mismatch");
        }
        var json = new ObjectMapper(JsonFactory.builder().enable(StreamReadFeature.STRICT_DUPLICATE_DETECTION).build());
        JsonNode document = json.readTree(bytes);
        if (!"1.0.0".equals(document.path("version").asText())
                || !FoodbIngredientIdentityCatalog.RELEASE.equals(document.path("sourceRelease").asText())
                || !FoodbIngredientIdentityCatalog.FOOD_JSON_SHA256.equals(document.path("sourceFoodSha256").asText())
                || !"exact_normalized_source_name".equals(document.path("matchPolicy").asText())
                || !document.path("entries").isArray() || document.path("entries").size() != 335) {
            throw new IllegalStateException("invalid FooDB expansion metadata");
        }
        var result = new LinkedHashMap<String, FoodbIngredientIdentityCatalog.Identity>();
        var ids = new HashSet<String>();
        var publicIds = new HashSet<String>();
        for (var seed : ChefKixIngredientIdentityCatalog.identities()) {
            if (seed.foodb() != null) {
                ids.add(seed.foodb().foodId());
                publicIds.add(seed.foodb().publicId());
            }
        }
        for (JsonNode entry : document.path("entries")) {
            String name = entry.path("name").asText();
            String official = entry.path("officialName").asText();
            String id = entry.path("foodId").asText();
            String publicId = entry.path("publicId").asText();
            if (name.isBlank() || !name.equals(normalize(official))
                    || !id.matches("[1-9][0-9]*") || !publicId.matches("FOOD[0-9]{5}")
                    || !ids.add(id) || !publicIds.add(publicId)
                    || ChefKixIngredientIdentityCatalog.resolveGraphName(name).kind()
                    != ChefKixIngredientIdentityCatalog.ResolutionKind.UNKNOWN
                    || !entry.path("origins").isArray() || entry.path("origins").isEmpty()) {
                throw new IllegalStateException("invalid or conflicting FooDB expansion record");
            }
            for (JsonNode origin : entry.path("origins")) {
                if (!name.equals(normalize(origin.path("label").asText()))) {
                    throw new IllegalStateException("FooDB expansion origin mismatch");
                }
            }
            if (result.putIfAbsent(name, new FoodbIngredientIdentityCatalog.Identity(null, id, official,
                    publicId, FoodbIngredientIdentityCatalog.RELEASE,
                    FoodbIngredientIdentityCatalog.FOOD_JSON_SHA256)) != null) {
                throw new IllegalStateException("duplicate FooDB expansion name");
            }
        }
        return Map.copyOf(result);
    }
}
