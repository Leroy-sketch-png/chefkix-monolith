package com.chefkix.culinary.features.knowledge.controller;

import com.chefkix.culinary.features.knowledge.entity.KnowledgeIngredient;
import com.chefkix.culinary.features.knowledge.dto.KnowledgeGraphResponse;
import com.chefkix.culinary.features.knowledge.dto.PhotoSubstitutionRequest;
import com.chefkix.culinary.features.knowledge.repository.KnowledgeIngredientRepository;
import com.chefkix.culinary.features.knowledge.repository.KnowledgeTechniqueRepository;
import com.chefkix.culinary.features.knowledge.service.KnowledgeGraphService;
import com.chefkix.identity.api.ProfileProvider;
import com.chefkix.shared.exception.AppException;
import com.chefkix.shared.exception.ErrorCode;
import com.chefkix.shared.exception.GlobalExceptionHandler;
import org.junit.jupiter.api.Test;
import org.springframework.dao.DataAccessResourceFailureException;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;

import java.util.List;
import java.util.Optional;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

class KnowledgeGraphControllerTest {
    @Test
    void unauthenticatedPhotoSubstitutionReturnsNoCandidatesWithoutReadingAProfile() {
        var profiles = mock(ProfileProvider.class);
        var controller = new KnowledgeGraphController(
                new KnowledgeGraphService(
                        mock(KnowledgeIngredientRepository.class),
                        mock(KnowledgeTechniqueRepository.class)),
                profiles);
        var request = new PhotoSubstitutionRequest("Lemon", "", List.of("Lemon"), List.of(), List.of());

        var response = controller.resolvePhotoSubstitutions(request, null).getData();

        assertEquals("allergen_profile_unavailable", response.status());
        assertTrue(response.candidates().isEmpty());
        verifyNoInteractions(profiles);
    }

    @Test
    void savedMilkProfileFiltersGheeEvenWhenClientSendsAnEmptyList() {
        var ingredients = mock(KnowledgeIngredientRepository.class);
        var profiles = mock(ProfileProvider.class);
        var controller = new KnowledgeGraphController(
                new KnowledgeGraphService(ingredients, mock(KnowledgeTechniqueRepository.class)), profiles);
        var principal = Jwt.withTokenValue("fixture").header("alg", "RS256").subject("cook").build();
        var butter = KnowledgeIngredient.builder().name("Butter").canonicalName("butter")
                .substitutions(List.of(
                        KnowledgeIngredient.Substitution.builder().alternative("Ghee").build(),
                        KnowledgeIngredient.Substitution.builder().alternative("Coconut oil").build())).build();
        var ghee = KnowledgeIngredient.builder().name("Ghee").canonicalName("ghee")
                .allergenFlags(List.of("milk")).build();
        when(ingredients.searchByNameOrAlias("^\\QButter\\E$")).thenReturn(List.of(butter));
        when(ingredients.searchByNameOrAlias("^\\QGhee\\E$")).thenReturn(List.of(ghee));
        var request = new PhotoSubstitutionRequest("Butter", "", List.of("Butter"), List.of(), List.of());

        when(profiles.findAllergenFlags("cook")).thenReturn(Optional.of(List.of()));
        assertEquals("recommendations", controller.resolvePhotoSubstitutions(request, principal).getData().status());

        when(profiles.findAllergenFlags("cook")).thenReturn(Optional.of(List.of("milk")));
        var blocked = controller.resolvePhotoSubstitutions(request, principal).getData();
        assertEquals("constraint_evidence_incomplete", blocked.status());
        assertEquals(1, blocked.blockedCount());
        assertEquals(1, blocked.withheldCount());
        assertTrue(blocked.candidates().isEmpty());

        when(profiles.findAllergenFlags("cook")).thenReturn(Optional.empty());
        assertEquals("allergen_profile_unavailable", controller.resolvePhotoSubstitutions(request, principal).getData().status());
        when(profiles.findAllergenFlags("cook")).thenThrow(new DataAccessResourceFailureException("unavailable"));
        var unavailable = controller.resolvePhotoSubstitutions(request, principal).getData();
        assertEquals("allergen_profile_unavailable", unavailable.status());
        assertTrue(unavailable.candidates().isEmpty());
    }

    @Test
    void exposesOptionalExplicitCulinaryUseTagsWithoutChangingLegacyFields() throws Exception {
        var service = mock(KnowledgeGraphService.class);
        var mvc = MockMvcBuilders.standaloneSetup(new KnowledgeGraphController(service, mock(ProfileProvider.class))).build();
        when(service.getSubstitutions("butter")).thenReturn(List.of(
                KnowledgeIngredient.Substitution.builder()
                        .alternative("coconut oil")
                        .context("in baking")
                        .ratio(1.0)
                        .culinaryUses(List.of(KnowledgeIngredient.CulinaryUse.BAKING))
                        .build(),
                KnowledgeIngredient.Substitution.builder()
                        .alternative("ghee")
                        .context("general, lactose-free alternative")
                        .ratio(1.0)
                        .build()));

        mvc.perform(get("/knowledge/ingredients/butter/substitutions"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data[0].alternative").value("coconut oil"))
                .andExpect(jsonPath("$.data[0].culinaryUses[0]").value("BAKING"))
                .andExpect(jsonPath("$.data[1].alternative").value("ghee"))
                .andExpect(jsonPath("$.data[1].culinaryUses").doesNotExist());
    }

    @Test
    void bindsBoundedGraphQueryAndSerializesCounts() throws Exception {
        var service = mock(KnowledgeGraphService.class);
        var mvc = MockMvcBuilders.standaloneSetup(new KnowledgeGraphController(service, mock(ProfileProvider.class))).build();
        when(service.getGraph("butter", null, 2, 25))
                .thenReturn(new KnowledgeGraphResponse(List.of(), List.of(), 24, true));

        mvc.perform(get("/knowledge/graph")
                        .param("root", "butter").param("depth", "2").param("limit", "25"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.totalNodeCount").value(24))
                .andExpect(jsonPath("$.data.hasMore").value(true));

        verify(service).getGraph("butter", null, 2, 25);
    }

    @Test
    void missingRootReturnsNotFoundThroughSharedHandler() throws Exception {
        var service = mock(KnowledgeGraphService.class);
        var mvc = MockMvcBuilders.standaloneSetup(new KnowledgeGraphController(service, mock(ProfileProvider.class)))
                .setControllerAdvice(new GlobalExceptionHandler()).build();
        when(service.getGraph("missing", null, 1, 100))
                .thenThrow(new AppException(ErrorCode.KNOWLEDGE_INGREDIENT_NOT_FOUND));

        mvc.perform(get("/knowledge/graph").param("root", "missing"))
                .andExpect(status().isNotFound())
                .andExpect(jsonPath("$.success").value(false));
    }
}
