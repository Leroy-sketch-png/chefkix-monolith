package com.chefkix.culinary.common.specification;

import java.text.Normalizer;
import java.util.Locale;
import java.util.regex.Pattern;

/** Match the stable editorial source key without changing ordinary recipe titles. */
public final class EditorialRecipeSearch {
    private EditorialRecipeSearch() {}

    public static Pattern sourceKeyPrefix(String query) {
        if (query == null || query.length() > 200) return null;
        String folded = Normalizer.normalize(query.toLowerCase(Locale.ROOT).replace('đ', 'd'),
                        Normalizer.Form.NFD)
                .replaceAll("\\p{M}+", "").replaceAll("[^a-z0-9]+", "-")
                .replaceAll("^-+|-+$", "");
        if (folded.isEmpty()) return null;
        return Pattern.compile("^" + folded);
    }
}
