package com.chefkix.culinary.features.knowledge.identity;

import java.text.Normalizer;
import java.util.Locale;
import java.util.regex.Pattern;

/** Exact text key only: no accent folding, food-form stripping, stemming or fuzzy matching. */
public final class IngredientIdentityKey {
    private static final Pattern SPACING=Pattern.compile("[\\s\\p{Z}]+",Pattern.UNICODE_CHARACTER_CLASS);
    private IngredientIdentityKey() {}
    public static String normalize(String text) {
        if(text==null) return "";
        return Normalizer.normalize(SPACING.matcher(text).replaceAll(" ").strip().toLowerCase(Locale.ROOT),Normalizer.Form.NFC);
    }
}
