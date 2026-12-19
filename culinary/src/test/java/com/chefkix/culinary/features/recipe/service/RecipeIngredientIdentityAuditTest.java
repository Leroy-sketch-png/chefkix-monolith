package com.chefkix.culinary.features.recipe.service;

import org.junit.jupiter.api.Test;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.regex.Pattern;
import java.util.stream.Collectors;

import static org.assertj.core.api.Assertions.assertThat;

/** Executes every maintained seed ingredient through the production resolver. */
class RecipeIngredientIdentityAuditTest {
    private static final Pattern INGREDIENT_NAME = Pattern.compile(
            "\\{\\s*name:\\s*\"((?:\\\\.|[^\"\\\\])*)\"\\s*,\\s*quantity:");

    @Test
    void resolvesAllMaintainedSeedIngredientsWithoutChangingIdentityRules() throws Exception {
        Path seed = findSeed();
        assertThat(Files.isRegularFile(seed)).as("maintained recipe seed").isTrue();

        String source = Files.readString(seed);
        var matcher = INGREDIENT_NAME.matcher(source);
        List<String> names = new ArrayList<>();
        while (matcher.find()) names.add(unescapeJavaString(matcher.group(1)));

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

    private static String unescapeJavaString(String value) {
        return value.replace("\\\\", "\\").replace("\\\"", "\"");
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
