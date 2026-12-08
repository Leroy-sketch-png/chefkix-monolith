package com.chefkix.culinary.features.knowledge.evidence;

import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.time.OffsetDateTime;
import java.util.HexFormat;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.*;

class FooDbT395CrosswalkResolverTest {
    private static final String GRAPH_HASH = "a".repeat(64);
    private static final String FOOD_HASH = "b".repeat(64);
    private static final ObjectMapper JSON = new ObjectMapper();

    @Test
    void exactNameCandidateIsVisibleForReviewButNeverResolved(@TempDir Path temp) throws Exception {
        FooDbT395CrosswalkResolver resolver = resolver(temp, crosswalk(false, false));

        var result = resolver.resolve("667");

        assertEquals(FooDbT395CrosswalkResolver.LookupStatus.PENDING_REVIEW, result.status());
        assertEquals("726", result.identity().candidateT395CanonicalIds().get(0));
        assertNull(result.identity().t395CanonicalId());
        assertEquals("PENDING_LEAD_REVIEW", result.identity().reviewStatus());
        assertEquals(GRAPH_HASH, result.provenance().t395ManifestSha256());
    }

    @Test
    void onlyExplicitlyApprovedExactIdentityCanResolve(@TempDir Path temp) throws Exception {
        FooDbT395CrosswalkResolver resolver = resolver(temp, crosswalk(true, false));

        var butter = resolver.resolve("667");
        var unknown = resolver.resolve("999999");
        var malformed = resolver.resolve("0667");

        assertEquals(FooDbT395CrosswalkResolver.LookupStatus.RESOLVED, butter.status());
        assertEquals("726", butter.identity().t395CanonicalId());
        assertEquals("lead", butter.identity().approvedBy());
        assertEquals(FooDbT395CrosswalkResolver.LookupStatus.NOT_FOUND, unknown.status());
        assertEquals(FooDbT395CrosswalkResolver.LookupStatus.INVALID_ID, malformed.status());
    }

    @Test
    void duplicateOrAmbiguousCandidateNeverResolves(@TempDir Path temp) throws Exception {
        FooDbT395CrosswalkResolver resolver = resolver(temp, crosswalk(false, true));

        var ambiguous = resolver.resolve("741");

        assertEquals(FooDbT395CrosswalkResolver.LookupStatus.AMBIGUOUS, ambiguous.status());
        assertNull(ambiguous.identity().t395CanonicalId());
        assertEquals(List.of("726", "727"), ambiguous.identity().candidateT395CanonicalIds());
    }

    @Test
    void wrongCrosswalkHashFailsClosed(@TempDir Path temp) throws Exception {
        Path path = write(temp, crosswalk(true, false));
        GraphEvidenceProperties properties = properties(path, "0".repeat(64));

        var result = new FooDbT395CrosswalkResolver(properties).resolve("667");

        assertEquals(FooDbT395CrosswalkResolver.LookupStatus.UNAVAILABLE, result.status());
        assertNull(result.identity());
    }

    private static FooDbT395CrosswalkResolver resolver(Path temp, Map<String, Object> document) throws Exception {
        Path path = write(temp, document);
        return new FooDbT395CrosswalkResolver(properties(path, sha(Files.readAllBytes(path))));
    }

    private static GraphEvidenceProperties properties(Path path, String hash) {
        GraphEvidenceProperties properties = new GraphEvidenceProperties();
        properties.setExpectedManifestSha256(GRAPH_HASH);
        properties.setCrosswalkPath(path.toString());
        properties.setExpectedCrosswalkSha256(hash);
        return properties;
    }

    private static Path write(Path temp, Map<String, Object> document) throws Exception {
        Path path = temp.resolve("crosswalk.json");
        Files.write(path, JSON.writeValueAsBytes(document));
        return path;
    }

    private static Map<String, Object> crosswalk(boolean approved, boolean ambiguous) {
        Map<String, Object> butter = row("667", "Butter", "EXACT_LABEL_CANDIDATE", List.of("726"), "butter");
        Map<String, Object> coconut = row("973", "Coconut oil", "EXACT_LABEL_CANDIDATE", List.of("1351"), "coconut_oil");
        if (approved) approve(butter);
        Map<String, Object> source = new LinkedHashMap<>();
        source.put("release", "FooDB 1.0 JSON 2020-04-07");
        source.put("collectionSha256", FOOD_HASH);
        source.put("recordCount", ambiguous ? 3 : 2);
        Map<String, Object> target = Map.of("manifestSha256", GRAPH_HASH);
        Map<String, Object> counts = Map.of("sourceRows", ambiguous ? 3 : 2);
        List<Map<String, Object>> rows = new java.util.ArrayList<>(List.of(butter, coconut));
        if (ambiguous) rows.add(row("741", "Example", "AMBIGUOUS", List.of("726", "727"), null));
        Map<String, Object> root = new LinkedHashMap<>();
        root.put("schema", FooDbT395CrosswalkResolver.SCHEMA);
        root.put("status", approved ? "APPROVED_WITH_PENDING_ROWS" : "CANDIDATE_ONLY_PENDING_LEAD_REVIEW");
        root.put("source", source);
        root.put("target", target);
        root.put("counts", counts);
        root.put("entries", rows);
        return root;
    }

    private static Map<String, Object> row(String foodId, String name, String match,
                                           List<String> ids, String displayName) {
        Map<String, Object> row = new LinkedHashMap<>();
        row.put("foodDbFoodId", foodId);
        row.put("foodDbName", name);
        row.put("matchStatus", match);
        row.put("candidateT395CanonicalIds", ids);
        row.put("candidateT395DisplayName", displayName);
        row.put("reviewStatus", "PENDING_LEAD_REVIEW");
        return row;
    }

    private static void approve(Map<String, Object> row) {
        row.put("matchStatus", "EXACT_IDENTITY_APPROVED");
        row.put("reviewStatus", "APPROVED");
        row.put("approvedBy", "lead");
        row.put("approvedAt", OffsetDateTime.parse("2026-12-08T18:00:00+07:00").toString());
        row.put("approvalReference", "M-03 cross-source identity review");
    }

    private static String sha(byte[] bytes) throws Exception {
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(bytes));
    }
}
