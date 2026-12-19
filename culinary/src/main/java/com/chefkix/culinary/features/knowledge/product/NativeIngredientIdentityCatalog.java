package com.chefkix.culinary.features.knowledge.product;

import com.fasterxml.jackson.core.JsonFactory;
import com.fasterxml.jackson.core.StreamReadFeature;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;

import java.io.BufferedReader;
import java.io.ByteArrayInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.LinkedHashMap;
import java.util.Locale;
import java.util.Map;
import java.util.Optional;

/**
 * Exact native graph-name inventory. This is an identity tier only: it carries no
 * FooDB, USDA, safety, or substitution meaning. Only case/spacing and the native
 * catalog's underscore separator are normalized; labels are never fuzzy-matched.
 */
public final class NativeIngredientIdentityCatalog {
    public static final String CATALOG_ID = "gismo-native-ingredient-catalog";
    public static final String VERSION = "4";
    public static final int NODE_COUNT = 6632;
    public static final String RESOURCE_SHA256 =
            "89b8ba22ab73ccad1c4de4d55706ff6efdf45f071ec5929934be7b73b0f74e75";
    private static final String RESOURCE = "/knowledge/native-ingredient-catalog-v4.jsonl";
    private static final ObjectMapper JSON = new ObjectMapper(JsonFactory.builder()
            .enable(StreamReadFeature.STRICT_DUPLICATE_DETECTION)
            .build());
    private static final Map<String, Identity> BY_NAME = load();

    private NativeIngredientIdentityCatalog() {}

    /** Exact native display-name lookup; delimiter normalization is the only form adaptation. */
    public static Optional<Identity> resolve(String name) {
        if (name == null || name.isBlank()) return Optional.empty();
        return Optional.ofNullable(BY_NAME.get(normalize(name)));
    }

    public static int size() {
        return BY_NAME.size();
    }

    private static Map<String, Identity> load() {
        try (InputStream input = NativeIngredientIdentityCatalog.class.getResourceAsStream(RESOURCE)) {
            if (input == null) throw new IllegalStateException("missing native ingredient catalog resource");
            byte[] bytes = input.readAllBytes();
            if (!RESOURCE_SHA256.equalsIgnoreCase(sha256(bytes))) {
                throw new IllegalStateException("native ingredient catalog hash mismatch");
            }
            Map<String, Identity> result = new LinkedHashMap<>();
            try (BufferedReader reader = new BufferedReader(new InputStreamReader(
                    new ByteArrayInputStream(bytes), StandardCharsets.UTF_8))) {
                String line;
                while ((line = reader.readLine()) != null) {
                    if (line.isBlank()) continue;
                    JsonNode row = JSON.readTree(line);
                    String id = requiredText(row, "canonical_id");
                    String displayName = requiredText(row, "display_name");
                    if (!"resolved".equals(requiredText(row, "identity_status"))
                            || !"ingredient".equals(requiredText(row, "node_type"))) {
                        throw new IllegalStateException("native catalog contains non-ingredient row");
                    }
                    String key = normalize(displayName);
                    if (result.putIfAbsent(key, new Identity(id, displayName)) != null) {
                        throw new IllegalStateException("native catalog has a normalized-name collision");
                    }
                }
            }
            if (result.size() != NODE_COUNT) {
                throw new IllegalStateException("unexpected native catalog size: " + result.size());
            }
            return Map.copyOf(result);
        } catch (IOException exception) {
            throw new IllegalStateException("could not load native ingredient catalog", exception);
        }
    }

    private static String requiredText(JsonNode row, String field) {
        JsonNode value = row == null ? null : row.get(field);
        if (value == null || !value.isTextual() || value.textValue().isBlank()) {
            throw new IllegalStateException("native catalog row missing " + field);
        }
        return value.textValue();
    }

    private static String normalize(String value) {
        return value.trim().replace('_', ' ').replaceAll("\\s+", " ").toLowerCase(Locale.ROOT);
    }

    private static String sha256(byte[] bytes) {
        try {
            return java.util.HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(bytes));
        } catch (java.security.NoSuchAlgorithmException exception) {
            throw new IllegalStateException("SHA-256 unavailable", exception);
        }
    }

    public record Identity(String canonicalId, String displayName) {}
}
