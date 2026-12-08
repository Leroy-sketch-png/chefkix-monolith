package com.chefkix.culinary.features.knowledge.evidence;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.Assumptions;

import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.util.HexFormat;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.*;

/** Optional local-input check; set M03_CROSSWALK_PATH and M03_CROSSWALK_SHA256 to run it. */
class FooDbT395CandidateArtifactIntegrationTest {
    private static final String T395_MANIFEST =
            "ade85c3312b8d72c851c525d34869e70d759aec144b0d1c2d6d2be6f114c1ef1";

    @Test
    void suppliedPinnedCandidateCrosswalkHasAllLeadListedPairsAndNeverMarksThemResolved() throws Exception {
        String pathValue = System.getenv("M03_CROSSWALK_PATH");
        String expectedSha = System.getenv("M03_CROSSWALK_SHA256");
        Assumptions.assumeTrue(pathValue != null && !pathValue.isBlank()
                        && expectedSha != null && !expectedSha.isBlank(),
                "Set M03_CROSSWALK_PATH and M03_CROSSWALK_SHA256 for the local handoff-artifact check");
        Path path = Path.of(pathValue);
        assertEquals(expectedSha.toLowerCase(), HexFormat.of().formatHex(
                MessageDigest.getInstance("SHA-256").digest(Files.readAllBytes(path))));

        GraphEvidenceProperties properties = new GraphEvidenceProperties();
        properties.setExpectedManifestSha256(T395_MANIFEST);
        properties.setCrosswalkPath(path.toString());
        properties.setExpectedCrosswalkSha256(expectedSha);
        FooDbT395CrosswalkResolver resolver = new FooDbT395CrosswalkResolver(properties);

        Map<String, String> reviewedFooDbIds = Map.ofEntries(
                Map.entry("667", "726"), Map.entry("973", "1351"), Map.entry("941", "4156"),
                Map.entry("977", "210"), Map.entry("334", "1064"), Map.entry("718", "6003"),
                Map.entry("505", "6073"), Map.entry("125", "5041"), Map.entry("450", "4813"),
                Map.entry("666", "5211"), Map.entry("716", "5582"), Map.entry("54", "3466"),
                Map.entry("53", "3578"), Map.entry("643", "3071"), Map.entry("670", "5750"));

        for (Map.Entry<String, String> expected : reviewedFooDbIds.entrySet()) {
            var result = resolver.resolve(expected.getKey());
            assertEquals(FooDbT395CrosswalkResolver.LookupStatus.PENDING_REVIEW, result.status(), expected.getKey());
            assertEquals(expected.getValue(), result.identity().candidateT395CanonicalIds().get(0), expected.getKey());
            assertNull(result.identity().t395CanonicalId(), expected.getKey());
            assertEquals("PENDING_LEAD_REVIEW", result.identity().reviewStatus(), expected.getKey());
        }
        assertEquals(992, resolver.resolve("667").provenance().sourceRows());
        assertEquals(T395_MANIFEST, resolver.resolve("667").provenance().t395ManifestSha256());
    }
}
