package com.chefkix.culinary.features.recipe.service;

import org.junit.jupiter.api.Test;

import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.regex.Pattern;
import java.util.stream.Collectors;

import static org.assertj.core.api.Assertions.assertThat;

/** Executes every maintained seed ingredient through the production resolver. */
class RecipeIngredientIdentityAuditTest {
    private static final String SEED_SHA256 =
            "6E8EB0AF10B3A13BED4913F18D5246CD6BCF87A426E5D08AECAF8C23F75CDADD";
    private static final Pattern INGREDIENT_NAME = Pattern.compile(
            "\\{\\s*name:\\s*\"((?:\\\\.|[^\"\\\\])*)\"\\s*,\\s*quantity:");

    @Test
    void resolvesAllMaintainedSeedIngredientsWithoutChangingIdentityRules() throws Exception {
        List<String> names = loadProjection();
        Path seed = findSeed();
        if (Files.isRegularFile(seed)) {
            byte[] seedBytes = Files.readString(seed, StandardCharsets.UTF_8)
                    .replace("\r\n", "\n").getBytes(StandardCharsets.UTF_8);
            assertThat(sha256(seedBytes)).as("maintained recipe seed hash").isEqualTo(SEED_SHA256);
            assertThat(extractNames(new String(seedBytes, StandardCharsets.UTF_8)))
                    .as("projection matches maintained recipe seed")
                    .containsExactlyElementsOf(names);
        }

        assertThat(names).hasSize(264);
        Map<String, Long> counts = names.stream()
                .map(name -> RecipeIngredientIdentityResolver.resolve(name).getResolution())
                .collect(Collectors.groupingBy(value -> value, Collectors.counting()));

        assertThat(counts.getOrDefault("ambiguous", 0L)).isZero();
        assertThat(counts.getOrDefault("canonical", 0L)).isEqualTo(81);
        assertThat(counts.getOrDefault("form_variant", 0L)).isEqualTo(0);
        assertThat(counts.getOrDefault("graph_alias_only", 0L)).isEqualTo(6);
        assertThat(counts.getOrDefault("native_exact", 0L)).isEqualTo(112);
        assertThat(counts.getOrDefault("local_exact_literal", 0L)).isEqualTo(65);
        assertThat(counts.getOrDefault("unknown", 0L)).isZero();
    }

    private static List<String> loadProjection() throws IOException {
        try (InputStream stream = RecipeIngredientIdentityAuditTest.class.getResourceAsStream(
                "/maintained-recipe-ingredient-names-v1.txt")) {
            assertThat(stream).as("pinned maintained recipe projection").isNotNull();
            List<String> names = stream == null ? List.of() : new String(stream.readAllBytes(), StandardCharsets.UTF_8)
                    .lines()
                    .filter(line -> !line.isBlank() && !line.startsWith("#"))
                    .toList();
            assertThat(names).as("projection count").hasSize(264);
            return names;
        }
    }

    private static List<String> extractNames(String source) {
        var matcher = INGREDIENT_NAME.matcher(source);
        List<String> names = new ArrayList<>();
        while (matcher.find()) names.add(unescapeJavaString(matcher.group(1)));
        return names;
    }

    private static String unescapeJavaString(String value) {
        return value.replace("\\\\", "\\").replace("\\\"", "\"");
    }

    private static String sha256(byte[] bytes) throws Exception {
        byte[] digest = MessageDigest.getInstance("SHA-256").digest(bytes);
        StringBuilder result = new StringBuilder(digest.length * 2);
        for (byte value : digest) result.append(String.format("%02X", value));
        return result.toString();
    }

    private static Path findSeed() {
        Path cursor = Path.of(System.getProperty("user.dir")).toAbsolutePath();
        for (int depth = 0; depth < 6 && cursor != null; depth++) {
            Path candidate = cursor.resolve("chefkix-infrastructure/seed/modules/02-recipes.js");
            if (Files.isRegularFile(candidate)) return candidate;
            cursor = cursor.getParent();
        }
        return Path.of("missing-maintained-recipe-seed.js");
    }
}
