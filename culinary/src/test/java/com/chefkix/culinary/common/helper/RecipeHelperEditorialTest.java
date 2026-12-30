package com.chefkix.culinary.common.helper;

import com.chefkix.culinary.features.recipe.entity.Recipe;
import com.chefkix.shared.event.XpRewardEvent;
import java.util.concurrent.CompletableFuture;
import org.junit.jupiter.api.Test;
import org.springframework.kafka.core.KafkaTemplate;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

class RecipeHelperEditorialTest {
    @Test void noCreatorRewardForPlatformButOrdinaryAuthorStillReceivesBonus() {
        @SuppressWarnings("unchecked") var kafka = (KafkaTemplate<String, Object>) mock(KafkaTemplate.class);
        var helper = new RecipeHelper(null, null, null, kafka, null);
        var recipe = Recipe.builder().id("recipe").editorialAuthorKey("chefkix-platform").xpReward(100).build();
        assertFalse(helper.processCreatorBonus(recipe, "cook", "session"));
        verifyNoInteractions(kafka);
        recipe.setUserId("ordinary-author");
        recipe.setEditorialAuthorKey(null);
        when(kafka.send(eq("xp-delivery"), any())).thenReturn(CompletableFuture.completedFuture(null));
        assertTrue(helper.processCreatorBonus(recipe, "cook", "session"));
        var event = org.mockito.ArgumentCaptor.forClass(Object.class);
        verify(kafka).send(eq("xp-delivery"), event.capture());
        var reward = (XpRewardEvent) event.getValue();
        assertEquals("ordinary-author", reward.getUserId());
        assertEquals(com.chefkix.shared.event.CookingXpKey.of("CREATOR_BONUS", "ordinary-author", "session"),
                reward.getEventId());
    }
}
