package com.chefkix.culinary.features.knowledge.service;

import com.chefkix.culinary.features.knowledge.entity.KnowledgeIngredient;
import com.chefkix.culinary.features.knowledge.repository.KnowledgeIngredientRepository;
import com.chefkix.culinary.features.knowledge.repository.KnowledgeTechniqueRepository;
import java.util.*;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

class KnowledgeIngredientAliasPolicyTest {
    private KnowledgeIngredient goat() {
        return KnowledgeIngredient.builder().id("goat").canonicalName("goat meat").name("Goat Meat")
            .aliases(List.of("mutton","lamb")).substitutions(List.of(
                KnowledgeIngredient.Substitution.builder().alternative("Lamb").ratio(1.0).build())).build();
    }
    @Test void lambDoesNotResolveAsTheSameIngredientAsGoat() {
        var index=new KnowledgeIngredientIdentityIndex(List.of(goat()));
        assertNotNull(index.resolve("goat meat").ingredient());
        assertNull(index.resolve("lamb").ingredient());
    }
    @Test void existingGoatToLambRelationIsNotDiscardedAsASelfEdge() {
        var repo=mock(KnowledgeIngredientRepository.class);
        when(repo.findByCanonicalName("goat meat")).thenReturn(Optional.of(goat()));
        var service=new KnowledgeGraphService(repo,mock(KnowledgeTechniqueRepository.class));
        assertEquals(1,service.getSubstitutions("goat meat").size());
    }
}
