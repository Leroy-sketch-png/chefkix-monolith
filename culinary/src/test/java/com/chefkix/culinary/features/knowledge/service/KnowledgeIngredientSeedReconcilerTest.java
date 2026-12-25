package com.chefkix.culinary.features.knowledge.service;

import com.chefkix.culinary.features.knowledge.entity.KnowledgeIngredient;
import com.chefkix.culinary.features.knowledge.repository.KnowledgeIngredientRepository;
import org.junit.jupiter.api.Test;
import java.util.List;

import static org.mockito.Mockito.*;

class KnowledgeIngredientSeedReconcilerTest {
    @Test void retiresOnlyMisplacedGoatAliases() {
        var repo=mock(KnowledgeIngredientRepository.class);
        var goat=KnowledgeIngredient.builder().id("goat-id").canonicalName("goat meat")
                .aliases(List.of("Lamb", " MUTTON ", "goat", "young goat")).build();
        var other=KnowledgeIngredient.builder().id("other-id").canonicalName("other meat")
                .aliases(List.of("lamb")).build();
        when(repo.findAll()).thenReturn(List.of(goat,other));
        new KnowledgeIngredientSeedReconciler(repo).retireMisplacedGoatAliases();
        verify(repo).findAll();
        verify(repo).removeRetiredAliases("goat-id","goat meat",List.of("Lamb"," MUTTON "));
        verifyNoMoreInteractions(repo);
    }

    @Test void ambiguousOrMissingOwnersDoNotCauseWrites() {
        var repo=mock(KnowledgeIngredientRepository.class);
        var first=KnowledgeIngredient.builder().id("one").canonicalName("goat meat").aliases(List.of("lamb")).build();
        var second=KnowledgeIngredient.builder().id("two").canonicalName("GOAT  MEAT").aliases(List.of("mutton")).build();
        when(repo.findAll()).thenReturn(List.of(first,second),List.of());
        var reconciler=new KnowledgeIngredientSeedReconciler(repo);
        reconciler.retireMisplacedGoatAliases();
        reconciler.retireMisplacedGoatAliases();
        verify(repo,times(2)).findAll();
        verifyNoMoreInteractions(repo);
    }

    @Test void nullOrAlreadyCleanAliasesDoNotCauseWrites() {
        var repo=mock(KnowledgeIngredientRepository.class);
        var goat=KnowledgeIngredient.builder().id("goat-id").canonicalName("goat meat").aliases(null).build();
        when(repo.findAll()).thenReturn(List.of(goat));
        var reconciler=new KnowledgeIngredientSeedReconciler(repo);
        reconciler.retireMisplacedGoatAliases();
        goat.setAliases(List.of("goat"));
        reconciler.retireMisplacedGoatAliases();
        verify(repo,times(2)).findAll();
        verifyNoMoreInteractions(repo);
    }

    @Test void retiresOnlyLemonJuiceAndZestFromWholeFruit() {
        var repo=mock(KnowledgeIngredientRepository.class);
        var lemon=KnowledgeIngredient.builder().id("lemon-id").canonicalName("lemon")
                .aliases(List.of("Lemon Juice", "lemon zest", "fresh lemon")).build();
        when(repo.findAll()).thenReturn(List.of(lemon));
        new KnowledgeIngredientSeedReconciler(repo).retireMisplacedLemonAliases();
        verify(repo).findAll();
        verify(repo).removeRetiredAliases("lemon-id","lemon",List.of("Lemon Juice","lemon zest"));
        verifyNoMoreInteractions(repo);
    }
}
