package com.chefkix.culinary.features.session.entity;

import com.chefkix.culinary.features.recipe.entity.Recipe;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HexFormat;
import java.util.List;
import java.util.Locale;

public record RecoveryRecipe(String revision, List<String> ingredients) {
    // Length-prefixed UTF-16 fields shared with the player. Exclude mutable view/like counters.
    public static RecoveryRecipe from(Recipe recipe) {
        StringBuilder source = new StringBuilder();
        var names = new java.util.ArrayList<String>();
        append(source, recipe.getId());
        if (recipe.getFullIngredientList() != null) {
            for (var ingredient : recipe.getFullIngredientList()) {
                append(source, "ingredient");
                append(source, ingredient.getName());
                names.add(ingredient.getName());
            }
        }
        if (recipe.getSteps() != null) {
            for (var step : recipe.getSteps()) {
                append(source, "step");
                append(source, String.valueOf(step.getStepNumber()));
                append(source, step.getDescription());
                if (step.getIngredients() != null) {
                    for (var ingredient : step.getIngredients()) {
                        append(source, "ingredient");
                        append(source, ingredient.getName());
                        names.add(ingredient.getName());
                    }
                }
            }
        }
        try {
            var digest = MessageDigest.getInstance("SHA-256").digest(source.toString().getBytes(StandardCharsets.UTF_8));
            return new RecoveryRecipe(HexFormat.of().formatHex(digest), names.stream()
                    .map(name -> name == null ? "" : java.text.Normalizer.normalize(name.trim(), java.text.Normalizer.Form.NFC)
                            .toLowerCase(Locale.ROOT).replaceAll("\\s+", " ")).distinct().toList());
        } catch (NoSuchAlgorithmException impossible) {
            throw new IllegalStateException(impossible);
        }
    }

    private static void append(StringBuilder out, String field) {
        String value = field == null ? "" : field;
        out.append(value.length()).append(':').append(value);
    }
}
