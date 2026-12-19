package com.chefkix.culinary.features.knowledge.product;

import com.fasterxml.jackson.core.JsonFactory;
import com.fasterxml.jackson.core.StreamReadFeature;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;

import java.io.InputStream;
import java.util.LinkedHashMap;
import java.util.Locale;
import java.util.Map;
import java.util.Optional;

/**
 * Literal culinary vocabulary for seed forms not present in reviewed external catalogs.
 * It is deliberately local-only: no external ID, synonym, family, or safety meaning is
 * inferred from these records.
 */
public final class LocalCulinaryVocabulary {
    public static final String VERSION = "1";
    public static final int ENTRY_COUNT = 60;
    private static final String RESOURCE = "/knowledge/local-culinary-vocabulary-v1.json";
    private static final ObjectMapper JSON = new ObjectMapper(JsonFactory.builder()
            .enable(StreamReadFeature.STRICT_DUPLICATE_DETECTION)
            .build());
    private static final Map<String, Entry> BY_NAME = load();

    private LocalCulinaryVocabulary() {}

    public static Optional<Entry> resolve(String name) {
        if (name == null || name.isBlank()) return Optional.empty();
        return Optional.ofNullable(BY_NAME.get(normalize(name)));
    }

    public static int size() { return BY_NAME.size(); }

    private static Map<String, Entry> load() {
        try (InputStream input = LocalCulinaryVocabulary.class.getResourceAsStream(RESOURCE)) {
            if (input == null) throw new IllegalStateException("missing local culinary vocabulary");
            JsonNode rows = JSON.readTree(input);
            if (rows == null || !rows.isArray()) throw new IllegalStateException("local vocabulary must be an array");
            Map<String, Entry> result = new LinkedHashMap<>();
            for (JsonNode row : rows) {
                String displayName = required(row, "displayName");
                String canonicalFood = required(row, "canonicalFood");
                String tier = required(row, "tier");
                if (!"local_exact_literal".equals(tier)) throw new IllegalStateException("invalid local vocabulary tier");
                Entry entry = new Entry(displayName, canonicalFood, optional(row, "form"), optional(row, "preparation"));
                if (result.putIfAbsent(normalize(displayName), entry) != null) {
                    throw new IllegalStateException("local vocabulary collision");
                }
            }
            if (result.size() != ENTRY_COUNT) throw new IllegalStateException("unexpected local vocabulary size: " + result.size());
            return Map.copyOf(result);
        } catch (Exception exception) {
            if (exception instanceof IllegalStateException state) throw state;
            throw new IllegalStateException("could not load local culinary vocabulary", exception);
        }
    }

    private static String required(JsonNode row, String field) {
        JsonNode value = row == null ? null : row.get(field);
        if (value == null || !value.isTextual() || value.textValue().isBlank()) {
            throw new IllegalStateException("local vocabulary row missing " + field);
        }
        return value.textValue();
    }

    private static String optional(JsonNode row, String field) {
        JsonNode value = row == null ? null : row.get(field);
        return value == null || value.isNull() ? null : required(row, field);
    }

    private static String normalize(String value) {
        return value.trim().replaceAll("\\s+", " ").toLowerCase(Locale.ROOT);
    }

    public record Entry(String displayName, String canonicalFood, String form, String preparation) {}
}
