package com.chefkix.culinary.features.knowledge.product;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.boot.test.context.runner.ApplicationContextRunner;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;
import org.springframework.context.annotation.Configuration;
import org.springframework.context.annotation.Import;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import org.junit.jupiter.api.Assumptions;

import java.io.ByteArrayOutputStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.security.MessageDigest;
import java.util.HashSet;
import java.util.HexFormat;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.zip.ZipEntry;
import java.util.zip.ZipOutputStream;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.springframework.http.MediaType.APPLICATION_JSON;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

class FoodbProductGraphServiceTest {
    private static final ObjectMapper JSON = new ObjectMapper();

    @TempDir
    Path tempDir;

    @Test
    void serviceIsConstructibleBySpringWithItsRuntimeProperties() {
        new ApplicationContextRunner()
                .withUserConfiguration(ServiceContext.class)
                .run(context -> assertTrue(context.getStartupFailure() == null));
    }

    @Test
    void servesTypedSourcePresenceAndArchiveLabelsOnlyAfterAllPinsMatch() throws Exception {
        Fixture fixture = fixture(tempDir.resolve("valid"));
        FoodbProductGraphService service = service(fixture);

        var search = service.searchFoods("sample", 10);
        assertEquals(1, search.foods().size());
        assertEquals("1", search.foods().getFirst().foodId());
        assertEquals("Sample Food", search.foods().getFirst().name());
        assertEquals(fixture.manifestSha256(), search.provenance().manifestSha256());

        var composition = service.getFoodComposition("1");
        assertEquals("AVAILABLE", composition.status());
        assertEquals("foodb:1.0:food-id:1", composition.food().id());
        assertEquals("Food", composition.food().type());
        assertEquals(1, composition.compounds().size());
        assertEquals("foodb:1.0:compound-id:10", composition.compounds().getFirst().id());
        assertEquals("Sample Compound", composition.compounds().getFirst().name());
        assertEquals("has_compound", composition.compounds().getFirst().predicate());
        assertEquals("PRESENT", composition.compounds().getFirst().presence());
        assertEquals("CC BY-NC 4.0", composition.provenance().license());
    }

    @Test
    void refusesMissingOrWrongConfiguredManifestPinAndChangedOutputBytes() throws Exception {
        Fixture fixture = fixture(tempDir.resolve("tampered"));

        var missingPin = new FoodbProductGraphProperties();
        missingPin.setEnabled(true);
        missingPin.setBundlePath(fixture.bundle());
        missingPin.setSourceArchivePath(fixture.archive());
        assertThrows(FoodbProductGraphService.ProductGraphUnavailableException.class,
                () -> new FoodbProductGraphService(missingPin).searchFoods("sample", 1));

        var wrongPin = new FoodbProductGraphProperties();
        wrongPin.setEnabled(true);
        wrongPin.setBundlePath(fixture.bundle());
        wrongPin.setSourceArchivePath(fixture.archive());
        wrongPin.setExpectedManifestSha256("0".repeat(64));
        assertThrows(FoodbProductGraphService.ProductGraphUnavailableException.class,
                () -> new FoodbProductGraphService(wrongPin).searchFoods("sample", 1));

        Files.writeString(fixture.bundle().resolve("edges.jsonl"), "{}\n", StandardCharsets.UTF_8);
        assertThrows(FoodbProductGraphService.ProductGraphUnavailableException.class,
                () -> service(fixture).searchFoods("sample", 1));
    }

    @Test
    void keepsUnknownFoodIdentityExplicitInsteadOfReportingAbsence() throws Exception {
        Fixture fixture = fixture(tempDir.resolve("unknown"));
        var result = service(fixture).getFoodComposition("999");
        assertEquals("UNKNOWN_OR_OUT_OF_SCOPE", result.status());
        assertEquals(null, result.food());
        assertTrue(result.compounds().isEmpty());
    }

    @Test
    void returnsOnlyEligibleReverseNeighborsInStableOrderAndHonorsExclusionAndCap() throws Exception {
        var service = service(reverseFixture(tempDir.resolve("reverse")));

        var response = service.getCompoundFoods("10", 4, "1");
        assertEquals("AVAILABLE", response.status());
        assertEquals("foodb:1.0:compound-id:10", response.compoundId());
        assertEquals("CC BY-NC 4.0", response.provenance().license());
        assertEquals(List.of("3", "2", "6", "7"),
                response.foods().stream().map(FoodbProductGraphService.FoodCandidate::foodId).toList());
        assertEquals(List.of("Alpha Food", "Beta Food", "Candidate 06", "Candidate 07"),
                response.foods().stream().map(FoodbProductGraphService.FoodCandidate::name).toList());

        var first = service.getCompoundFoods("10", 2, null);
        var second = service.getCompoundFoods("10", 2, null);
        assertEquals(List.of("3", "2"),
                first.foods().stream().map(FoodbProductGraphService.FoodCandidate::foodId).toList());
        assertEquals(first.foods(), second.foods());
    }

    @Test
    void requiresAnEligibleRootEdgeBeforeUsingAnExclusionAnchor() throws Exception {
        var service = service(reverseFixture(tempDir.resolve("ungrounded")));

        var withheldAnchor = service.getCompoundFoods("10", 8, "4");
        assertEquals("NO_ELIGIBLE_RELATION_UNKNOWN", withheldAnchor.status());
        assertEquals("foodb:1.0:compound-id:10", withheldAnchor.compoundId());
        assertTrue(withheldAnchor.foods().isEmpty());

        var unrelatedAnchor = service.getCompoundFoods("11", 8, "1");
        assertEquals("NO_ELIGIBLE_RELATION_UNKNOWN", unrelatedAnchor.status());
        assertTrue(unrelatedAnchor.foods().isEmpty());
    }

    @Test
    void distinguishesUnknownCompoundFromKnownCompoundWithoutEligibleRelations() throws Exception {
        var service = service(reverseFixture(tempDir.resolve("unknown-compound")));

        var unknown = service.getCompoundFoods("999", 8, null);
        assertEquals("UNKNOWN_OR_OUT_OF_SCOPE", unknown.status());
        assertEquals(null, unknown.compoundId());
        assertTrue(unknown.foods().isEmpty());

        var knownEmpty = service.getCompoundFoods("12", 8, null);
        assertEquals("NO_ELIGIBLE_RELATION_UNKNOWN", knownEmpty.status());
        assertEquals("foodb:1.0:compound-id:12", knownEmpty.compoundId());
        assertTrue(knownEmpty.foods().isEmpty());
    }

    @Test
    void rejectsNonCanonicalIdsAndOutOfRangeLimits() throws Exception {
        var service = service(reverseFixture(tempDir.resolve("invalid")));
        assertThrows(IllegalArgumentException.class, () -> service.getCompoundFoods("010", 8, null));
        assertThrows(IllegalArgumentException.class, () -> service.getCompoundFoods("10", 8, "01"));
        assertThrows(IllegalArgumentException.class, () -> service.getCompoundFoods("10", 21, null));
    }

    @Test
    void realPinnedFoodbBundleReturnsOneNonEmptyTypedSourceQueryWhenOptedIn() throws Exception {
        Assumptions.assumeTrue(Boolean.getBoolean("chefkix.productGraph.realArtifactTest"));
        Path workspace = findWorkspaceRoot();
        Path bundle = workspace.resolve("evidence/member-foodb-native-output-20261111");
        Path archive = workspace.resolve("evidence/member-foodb-source-20261114/foodb_2020_04_07_json.zip");
        var properties = new FoodbProductGraphProperties();
        properties.setEnabled(true);
        properties.setBundlePath(bundle);
        properties.setSourceArchivePath(archive);
        properties.setExpectedManifestSha256(FoodbProductGraphService.EXPECTED_MANIFEST_SHA256);
        var service = new FoodbProductGraphService(properties);

        var candidates = service.searchFoods("a", 20).foods();
        assertTrue(!candidates.isEmpty());
        var response = service.getFoodComposition(candidates.getFirst().foodId());
        assertEquals("AVAILABLE", response.status());
        assertTrue(!response.compounds().isEmpty());
        assertTrue(response.provenance().manifestSha256()
                .equals(FoodbProductGraphService.EXPECTED_MANIFEST_SHA256));
    }

    @Test
    void realPinnedArtifactResolvesButterCoconutPairAndServesBothCompositionsWithUnresolvedControl()
            throws Exception {
        Assumptions.assumeTrue(Boolean.getBoolean("chefkix.productGraph.realArtifactTest"));
        Path workspace = findWorkspaceRoot();
        var properties = new FoodbProductGraphProperties();
        properties.setEnabled(true);
        properties.setBundlePath(workspace.resolve("evidence/member-foodb-native-output-20261111"));
        properties.setSourceArchivePath(workspace.resolve(
                "evidence/member-foodb-source-20261114/foodb_2020_04_07_json.zip"));
        properties.setExpectedManifestSha256(FoodbProductGraphService.EXPECTED_MANIFEST_SHA256);
        var realReader = new FoodbProductGraphService(properties);
        var http = MockMvcBuilders.standaloneSetup(new FoodbProductGraphController(realReader)).build();

        var identityResponse = http.perform(post("/knowledge/product/pair-identities")
                        .contentType(APPLICATION_JSON)
                        .content("""
                                {"originalIngredient":"Butter","candidateIngredients":["Coconut Oil","Vegetable Oil"]}
                                """))
                .andExpect(status().isOk())
                .andReturn();
        JsonNode candidates = JSON.readTree(identityResponse.getResponse().getContentAsString())
                .path("data").path("candidates");
        Path replayOutput = replayEnvelopeOutput();
        if (replayOutput != null) {
            Files.writeString(replayOutput.resolve("pair-identities.json"),
                    identityResponse.getResponse().getContentAsString(), StandardCharsets.UTF_8);
        }
        JsonNode resolved = candidates.get(0).path("productGraphIdentity");
        assertEquals("resolved", resolved.path("status").asText());
        assertEquals("667", resolved.path("originalFoodId").asText());
        assertEquals("973", resolved.path("candidateFoodId").asText());
        assertEquals(FoodbIngredientIdentityCatalog.FOOD_JSON_SHA256,
                resolved.path("sourceFoodJsonSha256").asText());

        JsonNode unresolved = candidates.get(1).path("productGraphIdentity");
        assertEquals("unresolved", unresolved.path("status").asText());
        assertEquals("CKI-0075", unresolved.path("candidateChefKixIdentityId").asText());
        assertTrue(unresolved.path("candidateFoodId").isNull());

        String butterEnvelope = compositionEnvelope(http, "667");
        String coconutEnvelope = compositionEnvelope(http, "973");
        if (replayOutput != null) {
            Files.writeString(replayOutput.resolve("composition-667.json"), butterEnvelope,
                    StandardCharsets.UTF_8);
            Files.writeString(replayOutput.resolve("composition-973.json"), coconutEnvelope,
                    StandardCharsets.UTF_8);
        }
        JsonNode butter = JSON.readTree(butterEnvelope).path("data");
        JsonNode coconutOil = JSON.readTree(coconutEnvelope).path("data");
        assertEquals("foodb:1.0:food-id:667", butter.path("food").path("id").asText());
        assertEquals("foodb:1.0:food-id:973", coconutOil.path("food").path("id").asText());
        assertEquals(FoodbProductGraphService.EXPECTED_MANIFEST_SHA256,
                butter.path("provenance").path("manifestSha256").asText());
        assertEquals(FoodbProductGraphService.EXPECTED_MANIFEST_SHA256,
                coconutOil.path("provenance").path("manifestSha256").asText());

        Set<String> butterCompoundIds = ids(butter.path("compounds"));
        Set<String> coconutCompoundIds = ids(coconutOil.path("compounds"));
        Set<String> shared = new HashSet<>(butterCompoundIds);
        shared.retainAll(coconutCompoundIds);
        assertEquals(17, shared.size());
        assertEquals(69, butterCompoundIds.size() - shared.size());
        assertEquals(0, coconutCompoundIds.size() - shared.size());
    }

    private JsonNode composition(org.springframework.test.web.servlet.MockMvc http,
                                 ObjectMapper mapper, String foodId) throws Exception {
        JsonNode data = mapper.readTree(compositionEnvelope(http, foodId)).path("data");
        assertEquals("AVAILABLE", data.path("status").asText());
        return data;
    }

    private String compositionEnvelope(org.springframework.test.web.servlet.MockMvc http,
                                       String foodId) throws Exception {
        String body = http.perform(get("/knowledge/product/foods/{foodId}/compounds", foodId))
                .andExpect(status().isOk())
                .andReturn().getResponse().getContentAsString();
        return body;
    }

    private Path replayEnvelopeOutput() throws Exception {
        String configured = System.getProperty("chefkix.productGraph.replayEnvelopeDir");
        if (configured == null || configured.isBlank()) return null;
        Path tempRoot = Path.of(System.getProperty("java.io.tmpdir")).toRealPath();
        Path output = Path.of(configured).toAbsolutePath().normalize();
        if (!output.startsWith(tempRoot)) {
            throw new IllegalArgumentException("replay envelopes must remain under the OS temp directory");
        }
        Files.createDirectories(output);
        Path realOutput = output.toRealPath();
        if (!realOutput.startsWith(tempRoot)) {
            throw new IllegalArgumentException("replay envelope path escaped the OS temp directory");
        }
        return realOutput;
    }

    private Set<String> ids(JsonNode compounds) {
        Set<String> result = new HashSet<>();
        compounds.forEach(compound -> result.add(compound.path("id").asText()));
        return result;
    }

    private FoodbProductGraphService service(Fixture fixture) {
        var properties = new FoodbProductGraphProperties();
        properties.setEnabled(true);
        properties.setBundlePath(fixture.bundle());
        properties.setSourceArchivePath(fixture.archive());
        properties.setExpectedManifestSha256(fixture.manifestSha256());
        return new FoodbProductGraphService(properties, fixture.manifestSha256());
    }

    private Fixture fixture(Path root) throws Exception {
        Path bundle = Files.createDirectories(root.resolve("bundle"));
        Path archive = root.resolve("foodb.zip");
        byte[] nodes = ("{\"node_id\":\"foodb:1.0:food-id:1\",\"node_type\":\"Food\",\"export_to_foodb\":true}\n"
                + "{\"node_id\":\"foodb:1.0:compound-id:10\",\"node_type\":\"Compound\"}\n")
                .getBytes(StandardCharsets.UTF_8);
        byte[] edges = ("{\"source\":\"foodb:1.0:food-id:1\",\"target\":\"foodb:1.0:compound-id:10\","
                + "\"content_row_support\":2,\"export_eligible_support\":1,"
                + "\"export_filter_state\":\"EXPORT_ELIGIBLE\",\"predicate\":\"has_compound\","
                + "\"presence\":\"PRESENT\"}\n").getBytes(StandardCharsets.UTF_8);
        byte[] foods = ("{\"id\":1,\"name\":\"Sample Food\",\"export_to_foodb\":true}\n")
                .getBytes(StandardCharsets.UTF_8);
        byte[] compounds = ("{\"id\":10,\"name\":\"Sample Compound\"}\n")
                .getBytes(StandardCharsets.UTF_8);
        Files.write(bundle.resolve("nodes.jsonl"), nodes);
        Files.write(bundle.resolve("edges.jsonl"), edges);
        writeZip(archive, Map.of(
                "foodb_2020_04_07_json/Food.json", foods,
                "foodb_2020_04_07_json/Compound.json", compounds));

        Map<String, Object> manifest = new LinkedHashMap<>();
        manifest.put("destination_graph", "graph_product_v4");
        manifest.put("schema", "chefkix.graph_product_v4.foodb_native_snapshot.v1");
        manifest.put("release", "FooDB 1.0 JSON 2020-04-07");
        manifest.put("semantics", "presence only; no concentration, equivalence, flavor, nutrient, allergen, or safety inference");
        manifest.put("absence_semantics", "not represented; missing relations remain UNKNOWN");
        manifest.put("counts", Map.of("unique_native_food_compound_pairs", 1));
        manifest.put("outputs", Map.of("nodes.jsonl", sha256(nodes), "edges.jsonl", sha256(edges)));
        manifest.put("inputs", Map.of(
                "archive_sha256", sha256(Files.readAllBytes(archive)),
                "archive_members_sha256", Map.of("Food.json", sha256(foods), "Compound.json", sha256(compounds))));
        byte[] manifestBytes = JSON.writeValueAsBytes(manifest);
        Files.write(bundle.resolve("manifest.json"), manifestBytes);
        return new Fixture(bundle, archive, sha256(manifestBytes));
    }

    private Fixture reverseFixture(Path root) throws Exception {
        Path bundle = Files.createDirectories(root.resolve("bundle"));
        Path archive = root.resolve("foodb.zip");
        StringBuilder nodes = new StringBuilder();
        StringBuilder foods = new StringBuilder();
        for (int id = 1; id <= 30; id++) {
            String name = switch (id) {
                case 1 -> "Root Food";
                case 2 -> "Beta Food";
                case 3 -> "Alpha Food";
                case 4 -> "Withheld Food";
                case 5 -> "Out of Scope Food";
                default -> "Candidate %02d".formatted(id);
            };
            boolean export = id != 5;
            nodes.append("{\"node_id\":\"foodb:1.0:food-id:").append(id)
                    .append("\",\"node_type\":\"Food\",\"export_to_foodb\":")
                    .append(export).append("}\n");
            foods.append("{\"id\":").append(id).append(",\"name\":\"").append(name)
                    .append("\",\"export_to_foodb\":").append(export).append("}\n");
        }
        nodes.append("{\"node_id\":\"foodb:1.0:compound-id:10\",\"node_type\":\"Compound\"}\n")
                .append("{\"node_id\":\"foodb:1.0:compound-id:11\",\"node_type\":\"Compound\"}\n")
                .append("{\"node_id\":\"foodb:1.0:compound-id:12\",\"node_type\":\"Compound\"}\n");
        StringBuilder edges = new StringBuilder();
        appendEdge(edges, 1, 10, true);
        appendEdge(edges, 2, 10, true);
        appendEdge(edges, 3, 10, true);
        appendEdge(edges, 4, 10, false);
        appendEdge(edges, 5, 10, false);
        for (int id = 6; id <= 30; id++) appendEdge(edges, id, 10, true);
        appendEdge(edges, 3, 11, true);
        byte[] nodeBytes = nodes.toString().getBytes(StandardCharsets.UTF_8);
        byte[] edgeBytes = edges.toString().getBytes(StandardCharsets.UTF_8);
        byte[] foodBytes = foods.toString().getBytes(StandardCharsets.UTF_8);
        byte[] compoundBytes = ("{\"id\":10,\"name\":\"Shared Compound\"}\n"
                + "{\"id\":11,\"name\":\"Other Compound\"}\n"
                + "{\"id\":12,\"name\":\"No Relation Compound\"}\n")
                .getBytes(StandardCharsets.UTF_8);
        Files.write(bundle.resolve("nodes.jsonl"), nodeBytes);
        Files.write(bundle.resolve("edges.jsonl"), edgeBytes);
        writeZip(archive, Map.of(
                "foodb_2020_04_07_json/Food.json", foodBytes,
                "foodb_2020_04_07_json/Compound.json", compoundBytes));

        Map<String, Object> manifest = new LinkedHashMap<>();
        manifest.put("destination_graph", "graph_product_v4");
        manifest.put("schema", "chefkix.graph_product_v4.foodb_native_snapshot.v1");
        manifest.put("release", "FooDB 1.0 JSON 2020-04-07");
        manifest.put("semantics", "presence only; no concentration, equivalence, flavor, nutrient, allergen, or safety inference");
        manifest.put("absence_semantics", "not represented; missing relations remain UNKNOWN");
        manifest.put("counts", Map.of("unique_native_food_compound_pairs", 31));
        manifest.put("outputs", Map.of("nodes.jsonl", sha256(nodeBytes), "edges.jsonl", sha256(edgeBytes)));
        manifest.put("inputs", Map.of(
                "archive_sha256", sha256(Files.readAllBytes(archive)),
                "archive_members_sha256", Map.of("Food.json", sha256(foodBytes), "Compound.json", sha256(compoundBytes))));
        byte[] manifestBytes = JSON.writeValueAsBytes(manifest);
        Files.write(bundle.resolve("manifest.json"), manifestBytes);
        return new Fixture(bundle, archive, sha256(manifestBytes));
    }

    private void appendEdge(StringBuilder edges, int foodId, int compoundId, boolean eligible) {
        edges.append("{\"source\":\"foodb:1.0:food-id:").append(foodId)
                .append("\",\"target\":\"foodb:1.0:compound-id:").append(compoundId)
                .append("\",\"content_row_support\":1,\"export_eligible_support\":")
                .append(eligible ? 1 : 0)
                .append(",\"export_filter_state\":\"").append(eligible ? "EXPORT_ELIGIBLE" : "WITHHELD")
                .append("\",\"predicate\":\"has_compound\",\"presence\":\"PRESENT\"}\n");
    }

    private Path findWorkspaceRoot() {
        Path current = Paths.get(System.getProperty("user.dir")).toAbsolutePath().normalize();
        while (current != null) {
            if (Files.isDirectory(current.resolve("evidence/member-foodb-native-output-20261111")))
                return current;
            current = current.getParent();
        }
        throw new IllegalStateException("shared FooDB package is not present in this checkout");
    }

    private void writeZip(Path archive, Map<String, byte[]> entries) throws Exception {
        try (ZipOutputStream zip = new ZipOutputStream(Files.newOutputStream(archive))) {
            for (var entry : entries.entrySet()) {
                zip.putNextEntry(new ZipEntry(entry.getKey()));
                zip.write(entry.getValue());
                zip.closeEntry();
            }
        }
    }

    private static String sha256(byte[] bytes) throws Exception {
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(bytes));
    }

    private record Fixture(Path bundle, Path archive, String manifestSha256) {}

    @Configuration(proxyBeanMethods = false)
    @Import({FoodbProductGraphConfiguration.class, FoodbProductGraphService.class})
    static class ServiceContext {}
}
