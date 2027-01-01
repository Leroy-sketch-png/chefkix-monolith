package com.chefkix.culinary.features.knowledge.product;

import com.fasterxml.jackson.core.JsonFactory;
import com.fasterxml.jackson.core.StreamReadFeature;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.stereotype.Service;

import java.io.IOException;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HashSet;
import java.util.HexFormat;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.Set;

/** Exact source forms are separate from the frozen parent-Food graph. */
@Service
public class FoodbFormEvidenceService {
    public static final String CATALOG_SHA256 = "22f93e21de6f3fbf4590f11ffc591af340b97406afc7fb1292b00b8500de60a0";
    public static final String CONTENT_SHA256 = "d0b9b151d54ec5491b53a1b2166d2a3e2d93c111953c82e828778a8c496968ed";
    private static final String ARCHIVE_SHA256 = "3a37305b2a46d7fbd41969bdc5c3f9233bd837cde7c6f46e34316d08879a999c";
    private static final String SCHEMA = "chefkix.foodb-form-evidence.v1";
    private static final ObjectMapper JSON = new ObjectMapper(JsonFactory.builder()
            .enable(StreamReadFeature.STRICT_DUPLICATE_DETECTION).build());
    private volatile Map<String, Form> forms;

    public Optional<Response> getForm(String id) {
        if (id == null || !id.matches("FDF-[a-f0-9]{16}")) {
            throw new IllegalArgumentException("Invalid source form ID");
        }
        return catalog().containsKey(id) ? Optional.of(new Response(SCHEMA, CATALOG_SHA256,
                "FooDB 1.0 JSON 2020-04-07", ARCHIVE_SHA256, CONTENT_SHA256, catalog().get(id))) : Optional.empty();
    }

    private Map<String, Form> catalog() {
        if (forms != null) return forms;
        synchronized (this) {
            if (forms != null) return forms;
            try (var stream = getClass().getResourceAsStream("/knowledge/foodb-form-evidence-v1.json")) {
                if (stream == null) throw new IOException("Missing source form catalog");
                forms = validate(stream.readAllBytes(), CATALOG_SHA256);
                return forms;
            } catch (IOException | IllegalArgumentException e) {
                throw new IllegalStateException("Source form evidence unavailable", e);
            }
        }
    }

    static Map<String, Form> validate(byte[] bytes, String expectedSha) throws IOException {
        try {
            if (!HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(bytes)).equals(expectedSha)) {
                throw new IllegalArgumentException("Source form catalog checksum mismatch");
            }
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException(e);
        }
        var document = JSON.readTree(bytes);
        if (!SCHEMA.equals(document.path("schema").asText())
                || !CONTENT_SHA256.equals(document.path("contentSha256").asText())
                || !ARCHIVE_SHA256.equals(document.path("archiveSha256").asText())
                || !"FooDB 1.0 JSON 2020-04-07".equals(document.path("sourceRelease").asText())
                || !document.path("forms").isArray()) {
            throw new IllegalArgumentException("Invalid form source metadata");
        }
        Map<String, Form> result = new LinkedHashMap<>();
        for (var row : document.path("forms")) {
            Form form = JSON.treeToValue(row, Form.class);
            if (form.formId() == null || !form.formId().matches("FDF-[a-f0-9]{16}")
                    || form.parentFoodId() == null || !form.parentFoodId().matches("[1-9][0-9]*")
                    || form.originalName() == null || form.originalName().isBlank()
                    || form.ingredients() == null || form.ingredients().isEmpty()
                    || form.quality() == null || form.compounds() == null
                    || !Set.of("available", "excluded_by_export_policy", "no_verified_positive_evidence").contains(form.status())) {
                throw new IllegalArgumentException("Invalid source form");
            }
            Set<String> ids = new HashSet<>();
            long support = 0;
            for (Compound compound : form.compounds()) {
                if (compound.id() == null || !compound.id().matches("foodb:1\\.0:compound-id:[1-9][0-9]*")
                        || !ids.add(compound.id()) || compound.name() == null || compound.name().isBlank()
                        || compound.positiveRowSupport() < 1 || compound.sourceRowSamples() == null
                        || compound.sourceRowSamples().isEmpty() || compound.sourceRowSamples().size() > 3
                        || compound.sourceRowSamples().stream().anyMatch(id -> id == null || id <= 0)) {
                    throw new IllegalArgumentException("Invalid positive compound evidence");
                }
                support += compound.positiveRowSupport();
            }
            if (form.quality().values().stream().anyMatch(value -> value == null || value < 0)
                    || support != form.quality().getOrDefault("positiveExportRows", 0L)
                    || ("available".equals(form.status()) != !form.compounds().isEmpty())
                    || (!form.compounds().isEmpty() && !form.parentFoodExport())
                    || result.putIfAbsent(form.formId(), form) != null) {
                throw new IllegalArgumentException("Contradictory form evidence");
            }
        }
        if (result.isEmpty()) throw new IllegalArgumentException("Empty source form catalog");
        return Map.copyOf(result);
    }

    public record Compound(String id, String name, long positiveRowSupport, List<Long> sourceRowSamples) {}
    public record Form(String formId, String parentFoodId, String parentFoodName, boolean parentFoodExport,
                       String originalName, String part, String preparation, List<String> ingredients,
                       String status, Map<String, Long> quality, List<Compound> compounds) {}
    public record Response(String schema, String catalogSha256, String sourceRelease, String archiveSha256,
                           String contentSha256, Form form) {}
}
