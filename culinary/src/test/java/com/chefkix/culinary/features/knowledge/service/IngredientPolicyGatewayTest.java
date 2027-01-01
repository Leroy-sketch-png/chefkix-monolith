package com.chefkix.culinary.features.knowledge.service;

import com.chefkix.culinary.common.client.AIRestClient;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;
import java.util.*;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

class IngredientPolicyGatewayTest {
    @Test void passesBoundIngredientsAndSeparateAnswers() {
        var client=mock(AIRestClient.class);
        var answers=Map.of("hummus", Map.of("allergyExtras","tahini"));
        var named=List.of("hummus (chickpeas, lemon juice)");
        new IngredientPolicyGateway(client).evaluate("butter",List.of("hummus"),List.of("sesame"),
            List.of(),"Mix butter with hummus","Sauce",null,"","vi",true,answers,named);
        @SuppressWarnings("unchecked") ArgumentCaptor<Map<String,Object>> captor=ArgumentCaptor.forClass(Map.class);
        verify(client).evaluateIngredientPolicy(captor.capture());
        assertEquals(named,captor.getValue().get("recipe_ingredients"));
        assertEquals(answers,captor.getValue().get("clarifications"));
        assertEquals(true,captor.getValue().get("require_cross_contact"));
    }
    @Test void forwardsProfileAndUsesOnlyPairBoundResults() {
        var client=mock(AIRestClient.class);
        when(client.evaluateIngredientPolicy(anyMap())).thenReturn(Map.of("catalogVersion","test-v1",
            "results",List.of(Map.of("original","butter","candidate","olive oil",
                "allergenAssessment",Map.of("decision","allow_bounded")))));
        var result=new IngredientPolicyGateway(client).evaluate("butter",List.of("olive oil"),
            List.of("milk"),List.of(),"Mix the dressing","Salad",2,"tbsp","vi",true);
        assertEquals("test-v1",result.get("catalogVersion"));
        @SuppressWarnings("unchecked") ArgumentCaptor<Map<String,Object>> captor=ArgumentCaptor.forClass(Map.class);
        verify(client).evaluateIngredientPolicy(captor.capture());
        assertEquals(List.of("milk"),captor.getValue().get("allergen_flags"));
        assertEquals(true,captor.getValue().get("require_cross_contact"));
        assertEquals(2,captor.getValue().get("quantity"));
    }

    @Test void mismatchedCandidateCannotAuthorizeTheRequestedOne() {
        var client=mock(AIRestClient.class);
        when(client.evaluateIngredientPolicy(anyMap())).thenReturn(Map.of("catalogVersion","test-v1",
            "results",List.of(Map.of("original","butter","candidate","wrong ingredient",
                "allergenAssessment",Map.of("decision","allow_bounded")))));
        var result=new IngredientPolicyGateway(client).evaluate("butter",List.of("ghee"),
            List.of("milk"),List.of(),"","",null,"","vi",false);
        assertEquals("unavailable",result.get("catalogVersion"));
    }

    @Test void serviceFailureNeverBecomesAnEmptyUnrestrictedProfile() {
        var client=mock(AIRestClient.class);
        when(client.evaluateIngredientPolicy(anyMap())).thenThrow(new IllegalStateException("offline"));
        var result=new IngredientPolicyGateway(client).evaluate("butter",List.of("ghee"),
            List.of("milk"),List.of(),"","",null,"","vi",false);
        @SuppressWarnings("unchecked") var rows=(List<Map<String,Object>>)result.get("results");
        assertEquals("unknown",((Map<?,?>)rows.get(0).get("allergenAssessment")).get("decision"));
    }
}
