package com.chefkix.culinary.features.recipe.service;

import com.chefkix.culinary.common.dto.response.AuthorResponse;
import com.chefkix.culinary.features.recipe.entity.Recipe;

/** Platform attribution, never a user, login, profile or authorization principal. */
public final class PlatformEditorialAuthor {
    public static final String KEY = "chefkix-platform";
    public static final String TYPE = "PLATFORM_EDITORIAL";
    public static final String DISPLAY_NAME = "Bếp ChefKix";

    private PlatformEditorialAuthor() {}

    public static boolean matches(Recipe recipe) {
        return recipe != null && recipe.getUserId() == null && KEY.equals(recipe.getEditorialAuthorKey());
    }

    public static AuthorResponse response(Recipe recipe) {
        return matches(recipe) ? AuthorResponse.builder().type(TYPE).displayName(DISPLAY_NAME)
                .verified(false).build() : null;
    }
}
