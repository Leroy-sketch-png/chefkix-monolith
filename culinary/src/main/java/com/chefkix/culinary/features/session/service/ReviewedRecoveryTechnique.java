package com.chefkix.culinary.features.session.service;

import com.chefkix.culinary.features.recipe.entity.Recipe;
import com.chefkix.identity.api.ProfileProvider.PantryRestrictions;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HexFormat;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.stream.Collectors;

/** Recipe-source review, not a product-label or cross-contact assessment. */
public final class ReviewedRecoveryTechnique {
    public static final String RE_EMULSIFY = "re_emulsify_dressing";
    public record Offer(String intent, String recipeRevision, String profileRevision, int currentStep, int futureStep) {}
    private record Review(String intent, int currentStep, int futureStep, Set<String> restrictions) {}

    // Full public source reviewed: prepare cucumber; whisk the listed dressing; toss and serve.
    // Same dressing/cup/whisk, no new supply, heat, food, vessel or serving change.
    // Ingredient-policy 7fde1d6: all five declared sources allow_bounded for these groups.
    private static final Map<String, Review> REVIEWS = Map.of(
        "c88baee9cc7ffd8b03d0cdc70a947ef9b916a07549e2560cf4a38dc9dbd39ac7",
        new Review(RE_EMULSIFY, 2, 3, Set.of("eggs", "cereals_gluten"))
    );

    static Offer verify(Recipe recipe, String revision, PantryRestrictions profile) {
        if (profile == null || profile.allergenFlags() == null || profile.allergies() == null ||
                profile.diets() == null || !profile.diets().isEmpty() || recipe.getSteps() == null ||
                recipe.getFullIngredientList() == null || recipe.getFullIngredientList().isEmpty()) return null;
        for (var step : recipe.getSteps()) {
            if (step == null || step.getTimerSeconds() != null || step.getVideoUrl() != null || step.getImageUrl() != null ||
                    step.getTitle() != null || step.getAction() != null || step.getTips() != null ||
                    step.getChefTip() != null || step.getTechniqueExplanation() != null ||
                    step.getCommonMistake() != null || step.getVisualCues() != null || step.getGoal() != null ||
                    notEmpty(step.getVariations()) || notEmpty(step.getMicroSteps()) ||
                    notEmpty(step.getEquipmentNeeded()) || notEmpty(step.getIngredients())) return null;
        }
        var fields = new StringBuilder();
        append(fields, revision);
        for (var ingredient : recipe.getFullIngredientList()) {
            if (ingredient == null || ingredient.getQuantity() == null || ingredient.getUnit() == null) return null;
            append(fields, ingredient.getQuantity());
            append(fields, ingredient.getUnit());
        }
        Review review = REVIEWS.get(hash(fields.toString()));
        if (review == null) return null;
        var flags = profile.allergenFlags().stream().map(ReviewedRecoveryTechnique::group).collect(Collectors.toSet());
        var preferences = profile.allergies().stream().map(ReviewedRecoveryTechnique::group).collect(Collectors.toSet());
        if (flags.isEmpty() || !review.restrictions().containsAll(flags) || !flags.containsAll(preferences)) return null;
        var profileRevision = hash(String.join(",", flags.stream().sorted().toList()) + ":" +
                String.join(",", preferences.stream().sorted().toList()));
        return new Offer(review.intent(), revision, profileRevision, review.currentStep(), review.futureStep());
    }

    private static boolean notEmpty(List<?> values) { return values != null && !values.isEmpty(); }

    private static String group(String value) {
        if (value == null) return "";
        return switch (value.trim().toLowerCase(Locale.ROOT)) {
            case "egg", "eggs", "trứng" -> "eggs";
            case "gluten", "cereals_gluten", "ngũ cốc chứa gluten" -> "cereals_gluten";
            default -> "";
        };
    }

    private static void append(StringBuilder out, String s) { out.append(s.length()).append(':').append(s); }

    private static String hash(String value) {
        try {
            return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(value.getBytes(StandardCharsets.UTF_8)));
        } catch (NoSuchAlgorithmException impossible) {
            throw new IllegalStateException(impossible);
        }
    }
}
