package com.chefkix.culinary.features.knowledge.controller;

import com.chefkix.culinary.features.knowledge.service.IngredientPolicyGateway;
import com.chefkix.culinary.features.knowledge.service.IngredientPolicyContextResolver;
import com.chefkix.culinary.features.recipe.repository.RecipeRepository;
import com.chefkix.identity.api.ProfileProvider;
import org.junit.jupiter.api.Test;
import org.springframework.security.oauth2.jwt.Jwt;
import java.util.*;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

class IngredientPolicyControllerTest {
    private IngredientPolicyController controller(IngredientPolicyGateway gateway,ProfileProvider profiles) {
        return new IngredientPolicyController(gateway,profiles,new IngredientPolicyContextResolver(mock(RecipeRepository.class)));
    }
    private Jwt principal() { return Jwt.withTokenValue("fixture").header("alg","none").subject("demo-user").build(); }
    private IngredientPolicyController.EvaluationRequest request(List<String> additional) {
        return new IngredientPolicyController.EvaluationRequest("butter",List.of("ghee"),additional,
            List.of(),"Mix the sauce","Sauce",2,"tbsp","vi",false);
    }

    @Test void anEmptyRequestDoesNotRemoveTheSavedAllergy() {
        var gateway=mock(IngredientPolicyGateway.class);var profiles=mock(ProfileProvider.class);
        when(profiles.findAllergenFlags("demo-user")).thenReturn(Optional.of(List.of("milk")));
        when(gateway.evaluate(anyString(),anyList(),anyList(),anyList(),anyString(),anyString(),any(),anyString(),anyString(),anyBoolean(),anyMap(),isNull()))
            .thenReturn(Map.of("catalogVersion","fixture","results",List.of()));
        controller(gateway,profiles).evaluate(request(List.of()),principal());
        verify(gateway).evaluate(eq("butter"),eq(List.of("ghee")),eq(List.of("milk")),eq(List.of()),
            eq("Mix the sauce"),eq("Sauce"),eq(2),eq("tbsp"),eq("vi"),eq(false),eq(Map.of()),isNull());
    }

    @Test void additionalConstraintsOnlyStrengthenTheSavedProfile() {
        var gateway=mock(IngredientPolicyGateway.class);var profiles=mock(ProfileProvider.class);
        when(profiles.findAllergenFlags("demo-user")).thenReturn(Optional.of(List.of("milk")));
        when(gateway.evaluate(anyString(),anyList(),anyList(),anyList(),anyString(),anyString(),any(),anyString(),anyString(),anyBoolean(),anyMap(),isNull()))
            .thenReturn(Map.of("results",List.of()));
        controller(gateway,profiles).evaluate(request(List.of("eggs")),principal());
        verify(gateway).evaluate(eq("butter"),eq(List.of("ghee")),eq(List.of("milk","eggs")),eq(List.of()),
            anyString(),anyString(),any(),anyString(),anyString(),eq(false),eq(Map.of()),isNull());
    }

    @Test void unreadableProfileDoesNotReachThePolicyAsEmpty() {
        var gateway=mock(IngredientPolicyGateway.class);var profiles=mock(ProfileProvider.class);
        when(profiles.findAllergenFlags("demo-user")).thenReturn(Optional.empty());
        var response=controller(gateway,profiles).evaluate(request(List.of()),principal());
        assertEquals(503,response.getStatusCode());verifyNoInteractions(gateway);
    }
}
