package com.chefkix.culinary.features.knowledge.evidence;

import com.fasterxml.jackson.core.JsonFactory;
import com.fasterxml.jackson.core.StreamReadFeature;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.time.OffsetDateTime;
import java.util.HashMap;
import java.util.HashSet;
import java.util.HexFormat;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.regex.Pattern;

/** Resolves FooDB Food.id to T395 ids only from a separately pinned, reviewed crosswalk file. */
public final class FooDbT395CrosswalkResolver {
    public static final String SCHEMA = "chefkix.foodb-t395-crosswalk-candidate.v1";
    public static final String CONTRACT = "graph-evidence.foodb-t395-join.v1";
    private static final int MAX_BYTES = 4 * 1024 * 1024;
    private static final Pattern SHA256 = Pattern.compile("(?i)[0-9a-f]{64}");
    private static final Pattern NUMERIC_ID = Pattern.compile("0|[1-9][0-9]*");
    private static final ObjectMapper JSON = new ObjectMapper(JsonFactory.builder()
            .enable(StreamReadFeature.STRICT_DUPLICATE_DETECTION).build());

    private final GraphEvidenceProperties properties;
    private volatile Snapshot cached;

    public FooDbT395CrosswalkResolver(GraphEvidenceProperties properties) {
        this.properties = properties;
    }

    public Lookup resolve(String foodDbFoodId) {
        if (foodDbFoodId == null || !NUMERIC_ID.matcher(foodDbFoodId).matches()) {
            return new Lookup(LookupStatus.INVALID_ID, null, null);
        }
        Snapshot snapshot = loadOnce();
        if (snapshot == null) return new Lookup(LookupStatus.UNAVAILABLE, null, null);
        Entry entry = snapshot.entries().get(foodDbFoodId);
        if (entry == null) return new Lookup(LookupStatus.NOT_FOUND, null, snapshot.provenance());
        return switch (entry.matchStatus()) {
            case "UNMATCHED" -> new Lookup(LookupStatus.UNMAPPED, entry.identity(), snapshot.provenance());
            case "AMBIGUOUS" -> new Lookup(LookupStatus.AMBIGUOUS, entry.identity(), snapshot.provenance());
            case "EXACT_LABEL_CANDIDATE" -> new Lookup(LookupStatus.PENDING_REVIEW,
                    entry.identity(), snapshot.provenance());
            case "EXACT_IDENTITY_APPROVED" -> new Lookup(LookupStatus.RESOLVED,
                    entry.identity(), snapshot.provenance());
            default -> new Lookup(LookupStatus.UNAVAILABLE, null, snapshot.provenance());
        };
    }

    private Snapshot loadOnce() {
        Snapshot current = cached;
        if (current != null) return current;
        synchronized (this) {
            current = cached;
            if (current == null) {
                current = loadConfiguredCrosswalk();
                cached = current;
            }
        }
        return current;
    }

    private Snapshot loadConfiguredCrosswalk() {
        String configuredPath = properties.getCrosswalkPath();
        String configuredHash = properties.getExpectedCrosswalkSha256();
        String expectedGraphHash = properties.getExpectedManifestSha256();
        if (blank(configuredPath) || !validHash(configuredHash) || !validHash(expectedGraphHash)) return null;
        try {
            Path path = Path.of(configuredPath).toAbsolutePath().normalize();
            if (!path.isAbsolute() || Files.isSymbolicLink(path) || !Files.isRegularFile(path)
                    || Files.size(path) < 2 || Files.size(path) > MAX_BYTES) return null;
            byte[] bytes = Files.readAllBytes(path);
            String observedHash = sha256(bytes);
            if (!configuredHash.equalsIgnoreCase(observedHash)) return null;
            JsonNode root = JSON.readTree(bytes);
            if (root == null || !SCHEMA.equals(text(root, "schema"))) return null;
            String rootStatus = text(root, "status");
            if (!Set.of("CANDIDATE_ONLY_PENDING_LEAD_REVIEW", "APPROVED_WITH_PENDING_ROWS")
                    .contains(rootStatus)) return null;
            JsonNode source = root.path("source");
            JsonNode target = root.path("target");
            String sourceCollectionHash = text(source, "collectionSha256");
            String targetManifestHash = text(target, "manifestSha256");
            if (!validHash(sourceCollectionHash) || !validHash(targetManifestHash)
                    || !expectedGraphHash.equalsIgnoreCase(targetManifestHash)) return null;
            JsonNode rows = root.path("entries");
            if (!rows.isArray() || rows.isEmpty()
                    || !root.path("counts").path("sourceRows").canConvertToInt()
                    || root.path("counts").path("sourceRows").intValue() != rows.size()
                    || !source.path("recordCount").canConvertToInt()
                    || source.path("recordCount").intValue() != rows.size()) return null;

            Map<String, Entry> entries = new HashMap<>();
            for (JsonNode row : rows) {
                Entry entry = parseEntry(row, rootStatus);
                if (entry == null || entries.putIfAbsent(entry.identity().foodDbFoodId(), entry) != null) return null;
            }
            CrosswalkProvenance provenance = new CrosswalkProvenance(
                    text(source, "release"), sourceCollectionHash, targetManifestHash, observedHash,
                    rootStatus, entries.size());
            return new Snapshot(Map.copyOf(entries), provenance);
        } catch (IOException | RuntimeException invalid) {
            return null;
        }
    }

    private static Entry parseEntry(JsonNode row, String rootStatus) {
        String foodId = text(row, "foodDbFoodId");
        String foodName = text(row, "foodDbName");
        String matchStatus = text(row, "matchStatus");
        String reviewStatus = text(row, "reviewStatus");
        JsonNode candidateIds = row.path("candidateT395CanonicalIds");
        if (!validId(foodId) || blank(foodName) || !candidateIds.isArray()) return null;
        List<String> ids = new java.util.ArrayList<>();
        Set<String> unique = new HashSet<>();
        for (JsonNode id : candidateIds) {
            if (!id.isTextual() || !validId(id.asText()) || !unique.add(id.asText())) return null;
            ids.add(id.asText());
        }
        String candidateDisplayName = text(row, "candidateT395DisplayName");
        String approvedBy = text(row, "approvedBy");
        String approvedAt = text(row, "approvedAt");
        String approvalReference = text(row, "approvalReference");
        String t395Id = null;
        if ("UNMATCHED".equals(matchStatus)) {
            if (!ids.isEmpty() || !"PENDING_LEAD_REVIEW".equals(reviewStatus)) return null;
        } else if ("AMBIGUOUS".equals(matchStatus)) {
            if (ids.isEmpty() || !"PENDING_LEAD_REVIEW".equals(reviewStatus)) return null;
        } else if ("EXACT_LABEL_CANDIDATE".equals(matchStatus)) {
            if (ids.size() != 1 || blank(candidateDisplayName)
                    || !"PENDING_LEAD_REVIEW".equals(reviewStatus)) return null;
        } else if ("EXACT_IDENTITY_APPROVED".equals(matchStatus)) {
            if (ids.size() != 1 || blank(candidateDisplayName) || !"APPROVED".equals(reviewStatus)
                    || blank(approvedBy) || blank(approvalReference)) return null;
            try { OffsetDateTime.parse(approvedAt); }
            catch (RuntimeException invalidDate) { return null; }
            if (!"APPROVED_WITH_PENDING_ROWS".equals(rootStatus)) return null;
            t395Id = ids.get(0);
        } else {
            return null;
        }
        Identity identity = new Identity(foodId, foodName, matchStatus, reviewStatus,
                ids, candidateDisplayName, t395Id, approvedBy, approvedAt, approvalReference);
        return new Entry(matchStatus, identity);
    }

    private static String text(JsonNode object, String field) {
        JsonNode value = object == null ? null : object.get(field);
        return value != null && value.isTextual() ? value.asText() : null;
    }

    private static boolean validId(String value) {
        return value != null && NUMERIC_ID.matcher(value).matches();
    }

    private static boolean validHash(String value) {
        return value != null && SHA256.matcher(value).matches();
    }

    private static boolean blank(String value) {
        return value == null || value.isBlank();
    }

    private static String sha256(byte[] bytes) throws IOException {
        try { return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(bytes)); }
        catch (java.security.NoSuchAlgorithmException impossible) { throw new IOException("SHA-256 unavailable", impossible); }
    }

    private record Entry(String matchStatus, Identity identity) {}
    private record Snapshot(Map<String, Entry> entries, CrosswalkProvenance provenance) {}

    public enum LookupStatus { RESOLVED, PENDING_REVIEW, UNMAPPED, AMBIGUOUS, NOT_FOUND, INVALID_ID, UNAVAILABLE }

    public record Identity(String foodDbFoodId, String foodDbName, String matchStatus, String reviewStatus,
                           List<String> candidateT395CanonicalIds, String candidateT395DisplayName,
                           String t395CanonicalId, String approvedBy, String approvedAt, String approvalReference) {
        public Identity {
            candidateT395CanonicalIds = candidateT395CanonicalIds == null
                    ? List.of() : List.copyOf(candidateT395CanonicalIds);
        }
    }

    public record CrosswalkProvenance(String fooDbRelease, String fooDbFoodJsonSha256,
                                      String t395ManifestSha256, String crosswalkSha256,
                                      String crosswalkStatus, int sourceRows) {}

    public record Lookup(LookupStatus status, Identity identity, CrosswalkProvenance provenance) {}
}
