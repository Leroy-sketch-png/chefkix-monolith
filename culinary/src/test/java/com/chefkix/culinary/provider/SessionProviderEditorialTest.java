package com.chefkix.culinary.provider;

import com.chefkix.culinary.features.recipe.entity.Recipe;
import com.chefkix.culinary.features.recipe.repository.RecipeRepository;
import com.chefkix.culinary.features.room.repository.CookingRoomRedisRepository;
import com.chefkix.culinary.features.session.entity.CookingSession;
import com.chefkix.culinary.features.session.service.CookingSessionService;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.util.Optional;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

class SessionProviderEditorialTest {
    @Test void sessionSerializationPreservesNullableAuthorAndRealCook() {
        var sessions = mock(CookingSessionService.class);
        var recipes = mock(RecipeRepository.class);
        var rooms = mock(CookingRoomRedisRepository.class);
        var session = CookingSession.builder().id("session").userId("cook").recipeId("recipe").build();
        var recipe = Recipe.builder().id("recipe").editorialAuthorKey("chefkix-platform").build();
        when(sessions.getSessionById("session")).thenReturn(session);
        when(recipes.findById("recipe")).thenReturn(Optional.of(recipe));
        var provider = new SessionProviderImpl(sessions, recipes, rooms);
        var info = provider.getSession("session");
        var json = new ObjectMapper().valueToTree(info);
        assertEquals("cook", json.get("userId").asText());
        assertTrue(json.get("recipeAuthorId").isNull());
        recipe.setUserId("ordinary-author");
        recipe.setEditorialAuthorKey(null);
        assertEquals("ordinary-author", provider.getSession("session").getRecipeAuthorId());
    }
}
