package com.chefkix.culinary.features.recipe.service;

import com.chefkix.culinary.features.recipe.entity.Recipe;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

class PlatformEditorialAuthorTest {
    @Test void attributionIsNotAnAccountOrVerifiedProfile() throws Exception {
        var recipe = Recipe.builder().editorialAuthorKey(PlatformEditorialAuthor.KEY).build();
        var author = PlatformEditorialAuthor.response(recipe);
        var json = new ObjectMapper().valueToTree(author);
        assertEquals("PLATFORM_EDITORIAL", json.get("type").asText());
        assertEquals("Bếp ChefKix", json.get("displayName").asText());
        assertTrue(json.get("userId").isNull());
        assertTrue(json.get("username").isNull());
        assertFalse(json.get("isVerified").asBoolean());
        recipe.setUserId("real-user");
        assertNull(PlatformEditorialAuthor.response(recipe));
        recipe.setUserId(null);
        recipe.setEditorialAuthorKey("unrecognized");
        assertNull(PlatformEditorialAuthor.response(recipe));
    }
}
