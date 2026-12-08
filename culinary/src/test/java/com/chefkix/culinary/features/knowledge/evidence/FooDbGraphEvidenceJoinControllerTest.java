package com.chefkix.culinary.features.knowledge.evidence;

import com.chefkix.culinary.features.knowledge.evidence.GraphEvidenceContractV1.*;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import org.springframework.beans.factory.ObjectProvider;
import org.springframework.http.HttpStatus;

import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.time.OffsetDateTime;
import java.util.HexFormat;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

class FooDbGraphEvidenceJoinControllerTest {
    private static final String GRAPH_HASH = "a".repeat(64);
    private static final ObjectMapper JSON = new ObjectMapper();

    @Test
    void approvedFooDbIdsAreJoinedToExactT395IdsBeforeCallingGraph(@TempDir Path temp) throws Exception {
        FooDbT395CrosswalkResolver resolver = resolver(temp, true);
        GraphEvidenceProvider provider = mock(GraphEvidenceProvider.class);
        when(provider.findEvidence(any())).thenAnswer(invocation -> {
            Request request = invocation.getArgument(0);
            IdentityResolution identity = new IdentityResolution(IdentityStatus.RESOLVED,
                    request.sourceIngredientId(), request.sourceIngredientId(), List.of(),
                    request.candidateIngredientId(), request.candidateIngredientId(), List.of());
            Evidence evidence = new Evidence(identity,
                    new TrainPairEvidence(true, 2L, GraphEvidenceContractV1.TRAIN_PAIR_UNIT),
                    List.of(new Provenance("recipe1msubs-train", "UNKNOWN_NOT_REVIEWED", "TRAIN",
                            "PROVISIONAL_PRIVATE_CANDIDATE_NOT_ACCEPTED", "b".repeat(64), GRAPH_HASH)),
                    new Availability(AvailabilityStatus.NOT_IN_ARTIFACT, null),
                    new Availability(AvailabilityStatus.NOT_IN_ARTIFACT, null),
                    new DeclaredGroupScreening(ScreeningStatus.UNAVAILABLE, "No safety inference."),
                    new Calibration(null, null, CalibrationStatus.NO_GUARANTEE, null),
                    new DecisionResult(Decision.ABSTAIN, "Evidence only."));
            return new ProviderResult(new ArtifactIntegrity(ArtifactIntegrityStatus.VERIFIED,
                    GRAPH_HASH, GRAPH_HASH), evidence);
        });
        GraphEvidenceController evidenceController = graphEvidenceController(provider);
        FooDbGraphEvidenceJoinController controller = new FooDbGraphEvidenceJoinController(resolver, evidenceController);

        var result = controller.getFoodbPairEvidence("667", "973");

        assertEquals(HttpStatus.OK, result.getStatusCode());
        assertEquals(FooDbGraphEvidenceJoinController.JoinStatus.AVAILABLE, result.getBody().status());
        assertEquals("726", result.getBody().source().resolvedT395CanonicalId());
        assertEquals("1351", result.getBody().candidate().resolvedT395CanonicalId());
        assertEquals(ResponseStatus.AVAILABLE, result.getBody().graphEvidence().status());
        verify(provider).findEvidence(new Request("726", "1351"));
    }

    @Test
    void pendingExactLabelCandidatesFailClosedAndNeverCallGraph(@TempDir Path temp) throws Exception {
        FooDbT395CrosswalkResolver resolver = resolver(temp, false);
        ObjectProvider<GraphEvidenceProvider> providers = mock(ObjectProvider.class);
        GraphEvidenceController evidenceController = graphEvidenceController(providers);
        FooDbGraphEvidenceJoinController controller = new FooDbGraphEvidenceJoinController(resolver, evidenceController);

        var result = controller.getFoodbPairEvidence("667", "973");

        assertEquals(HttpStatus.SERVICE_UNAVAILABLE, result.getStatusCode());
        assertEquals(FooDbGraphEvidenceJoinController.JoinReason.CROSSWALK_REVIEW_REQUIRED, result.getBody().reason());
        assertEquals(FooDbT395CrosswalkResolver.LookupStatus.PENDING_REVIEW, result.getBody().source().status());
        assertEquals("726", result.getBody().source().candidateT395CanonicalId());
        assertNull(result.getBody().source().resolvedT395CanonicalId());
        assertNull(result.getBody().graphEvidence());
        verifyNoInteractions(providers);
    }

    @Test
    void invalidOrUnmappedFooDbIdsDoNotCallGraph(@TempDir Path temp) throws Exception {
        FooDbT395CrosswalkResolver resolver = resolver(temp, true);
        ObjectProvider<GraphEvidenceProvider> providers = mock(ObjectProvider.class);
        FooDbGraphEvidenceJoinController controller = new FooDbGraphEvidenceJoinController(
                resolver, graphEvidenceController(providers));

        var malformed = controller.getFoodbPairEvidence("067", "973");
        var missing = controller.getFoodbPairEvidence("999999", "973");

        assertEquals(HttpStatus.BAD_REQUEST, malformed.getStatusCode());
        assertEquals(HttpStatus.SERVICE_UNAVAILABLE, missing.getStatusCode());
        assertEquals(FooDbGraphEvidenceJoinController.JoinReason.FOOD_ID_NOT_IN_CROSSWALK,
                missing.getBody().reason());
        verifyNoInteractions(providers);
    }

    private static GraphEvidenceController graphEvidenceController(GraphEvidenceProvider provider) {
        ObjectProvider<GraphEvidenceProvider> providers = mock(ObjectProvider.class);
        when(providers.getIfAvailable()).thenReturn(provider);
        return graphEvidenceController(providers);
    }

    private static GraphEvidenceController graphEvidenceController(ObjectProvider<GraphEvidenceProvider> providers) {
        GraphEvidenceProperties properties = new GraphEvidenceProperties();
        properties.setEnabled(true);
        properties.setExpectedManifestSha256(GRAPH_HASH);
        return new GraphEvidenceController(properties, providers);
    }

    private static FooDbT395CrosswalkResolver resolver(Path temp, boolean approved) throws Exception {
        Map<String, Object> source = Map.of("release", "FooDB 1.0 JSON 2020-04-07",
                "collectionSha256", "c".repeat(64), "recordCount", 2);
        List<Map<String, Object>> rows = List.of(row("667", "Butter", "726", "butter", approved),
                row("973", "Coconut oil", "1351", "coconut_oil", approved));
        Map<String, Object> root = new LinkedHashMap<>();
        root.put("schema", FooDbT395CrosswalkResolver.SCHEMA);
        root.put("status", approved ? "APPROVED_WITH_PENDING_ROWS" : "CANDIDATE_ONLY_PENDING_LEAD_REVIEW");
        root.put("source", source);
        root.put("target", Map.of("manifestSha256", GRAPH_HASH));
        root.put("counts", Map.of("sourceRows", rows.size()));
        root.put("entries", rows);
        Path file = temp.resolve("crosswalk.json");
        byte[] bytes = JSON.writeValueAsBytes(root);
        Files.write(file, bytes);
        GraphEvidenceProperties properties = new GraphEvidenceProperties();
        properties.setCrosswalkPath(file.toString());
        properties.setExpectedCrosswalkSha256(HexFormat.of().formatHex(
                MessageDigest.getInstance("SHA-256").digest(bytes)));
        properties.setExpectedManifestSha256(GRAPH_HASH);
        return new FooDbT395CrosswalkResolver(properties);
    }

    private static Map<String, Object> row(String foodId, String name, String targetId,
                                           String targetName, boolean approved) {
        Map<String, Object> row = new LinkedHashMap<>();
        row.put("foodDbFoodId", foodId);
        row.put("foodDbName", name);
        row.put("matchStatus", approved ? "EXACT_IDENTITY_APPROVED" : "EXACT_LABEL_CANDIDATE");
        row.put("candidateT395CanonicalIds", List.of(targetId));
        row.put("candidateT395DisplayName", targetName);
        row.put("reviewStatus", approved ? "APPROVED" : "PENDING_LEAD_REVIEW");
        if (approved) {
            row.put("approvedBy", "lead");
            row.put("approvedAt", OffsetDateTime.parse("2026-12-08T18:00:00+07:00").toString());
            row.put("approvalReference", "M-03 cross-source identity review");
        }
        return row;
    }
}
