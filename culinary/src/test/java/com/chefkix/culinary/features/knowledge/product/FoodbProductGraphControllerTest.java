package com.chefkix.culinary.features.knowledge.product;

import com.chefkix.shared.exception.GlobalExceptionHandler;
import org.junit.jupiter.api.Test;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;

import java.util.List;

import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;
import static org.hamcrest.Matchers.nullValue;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;
import static org.springframework.http.MediaType.APPLICATION_JSON;

class FoodbProductGraphControllerTest {
    @Test
    void resolvesExpandedSameProposalPairsAndKeepsUnknownCandidatesUnresolved() throws Exception {
        var mvc = MockMvcBuilders.standaloneSetup(
                new FoodbProductGraphController(mock(FoodbProductGraphService.class))).build();
        mvc.perform(post("/knowledge/product/pair-identities")
                        .contentType(APPLICATION_JSON)
                        .content("""
                                {"originalIngredient":"cucumber","candidateIngredients":["Jicama","Daikon radish","Green apple","applesauce"]}
                                """))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.candidates[0].productGraphIdentity.status").value("resolved"))
                .andExpect(jsonPath("$.data.candidates[0].productGraphIdentity.originalFoodId").value("65"))
                .andExpect(jsonPath("$.data.candidates[0].productGraphIdentity.candidateFoodId").value("520"))
                .andExpect(jsonPath("$.data.candidates[0].productGraphIdentity.candidateFoodPublicId").value("FOOD00509"))
                .andExpect(jsonPath("$.data.candidates[0].productGraphIdentity.candidateChefKixIdentityId").value(nullValue()))
                .andExpect(jsonPath("$.data.candidates[1].productGraphIdentity.candidateFoodId").value("261"))
                .andExpect(jsonPath("$.data.candidates[2].productGraphIdentity.candidateFoodId").value("992"))
                .andExpect(jsonPath("$.data.candidates[3].productGraphIdentity.status").value("unresolved"))
                .andExpect(jsonPath("$.data.candidates[3].productGraphIdentity.candidateFoodId").value(nullValue()));
    }

    @Test
    void resolvesCookingProposalPairsOnlyThroughTheExactPinnedCrosswalk() throws Exception {
        var service = mock(FoodbProductGraphService.class);
        var mvc = MockMvcBuilders.standaloneSetup(new FoodbProductGraphController(service)).build();

        mvc.perform(post("/knowledge/product/pair-identities")
                        .contentType(APPLICATION_JSON)
                        .content("""
                                {"originalIngredient":"butter","candidateIngredients":["coconut oil","ghee"]}
                                """))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.originalIngredient").value("butter"))
                .andExpect(jsonPath("$.data.candidates[0].candidateIngredient").value("coconut oil"))
                .andExpect(jsonPath("$.data.candidates[0].productGraphIdentity.status").value("resolved"))
                .andExpect(jsonPath("$.data.candidates[0].productGraphIdentity.originalChefKixIdentityId")
                        .value("CKI-0008"))
                .andExpect(jsonPath("$.data.candidates[0].productGraphIdentity.originalFoodId").value("667"))
                .andExpect(jsonPath("$.data.candidates[0].productGraphIdentity.candidateChefKixIdentityId")
                        .value("CKI-0020"))
                .andExpect(jsonPath("$.data.candidates[0].productGraphIdentity.candidateFoodId").value("973"))
                .andExpect(jsonPath("$.data.candidates[0].productGraphIdentity.candidateFoodPublicId")
                        .value("FOOD00941"))
                .andExpect(jsonPath("$.data.candidates[0].productGraphIdentity.sourceFoodJsonSha256")
                        .value(FoodbIngredientIdentityCatalog.FOOD_JSON_SHA256))
                .andExpect(jsonPath("$.data.candidates[1].candidateIngredient").value("ghee"))
                .andExpect(jsonPath("$.data.candidates[1].productGraphIdentity.status").value("unresolved"))
                .andExpect(jsonPath("$.data.candidates[1].productGraphIdentity.candidateChefKixIdentityId")
                        .value("CKI-0033"))
                .andExpect(jsonPath("$.data.candidates[1].productGraphIdentity.candidateFoodId").value(nullValue()));

        PreAuthorize authorization = FoodbProductGraphController.class.getAnnotation(PreAuthorize.class);
        org.junit.jupiter.api.Assertions.assertEquals("isAuthenticated()", authorization.value());
    }

    @Test
    void preservesChefKixIdentityWhenThereIsNoExactFoodbMapping() throws Exception {
        var service = mock(FoodbProductGraphService.class);
        var mvc = MockMvcBuilders.standaloneSetup(new FoodbProductGraphController(service)).build();

        mvc.perform(post("/knowledge/product/pair-identities")
                        .contentType(APPLICATION_JSON)
                        .content("""
                                {"originalIngredient":"milk","candidateIngredients":["almond milk"]}
                                """))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.candidates[0].productGraphIdentity.status").value("unresolved"))
                .andExpect(jsonPath("$.data.candidates[0].productGraphIdentity.originalChefKixIdentityId")
                        .value("CKI-0043"))
                .andExpect(jsonPath("$.data.candidates[0].productGraphIdentity.originalFoodId").value(nullValue()))
                .andExpect(jsonPath("$.data.candidates[0].productGraphIdentity.candidateChefKixIdentityId")
                        .value("CKI-0003"))
                .andExpect(jsonPath("$.data.candidates[0].productGraphIdentity.candidateFoodId").value("969"));
    }

    @Test
    void reverseEndpointUsesAuthenticatedControllerAndSerializesTheAgreedContract() throws Exception {
        var service = mock(FoodbProductGraphService.class);
        var mvc = MockMvcBuilders.standaloneSetup(new FoodbProductGraphController(service)).build();
        var response = new FoodbProductGraphService.ProductFoodsResponse(
                "AVAILABLE",
                new FoodbProductGraphService.Provenance("manifest", "nodes", "edges", "FooDB 1.0",
                        "2020-04-07", "CC BY-NC 4.0", "Top-255", "Presence is not substitution evidence."),
                "foodb:1.0:compound-id:10",
                List.of(new FoodbProductGraphService.FoodCandidate("3", "Alpha Food")));
        when(service.getCompoundFoods("10", 8, "1")).thenReturn(response);

        mvc.perform(get("/knowledge/product/compounds/10/foods").param("excludeFoodId", "1"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.status").value("AVAILABLE"))
                .andExpect(jsonPath("$.data.compoundId").value("foodb:1.0:compound-id:10"))
                .andExpect(jsonPath("$.data.provenance.manifestSha256").value("manifest"))
                .andExpect(jsonPath("$.data.foods[0].foodId").value("3"))
                .andExpect(jsonPath("$.data.foods[0].name").value("Alpha Food"));

        verify(service).getCompoundFoods("10", 8, "1");
        PreAuthorize authorization = FoodbProductGraphController.class.getAnnotation(PreAuthorize.class);
        org.junit.jupiter.api.Assertions.assertEquals("isAuthenticated()", authorization.value());
    }

    @Test
    void mapsInvalidIdsAndUnavailablePinnedGraphToExistingHttpConventions() throws Exception {
        var invalidService = mock(FoodbProductGraphService.class);
        when(invalidService.getCompoundFoods("010", 8, null))
                .thenThrow(new IllegalArgumentException("invalid source ID"));
        var invalidMvc = MockMvcBuilders.standaloneSetup(new FoodbProductGraphController(invalidService))
                .setControllerAdvice(new GlobalExceptionHandler()).build();
        invalidMvc.perform(get("/knowledge/product/compounds/010/foods"))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.success").value(false));

        var disabledProperties = new FoodbProductGraphProperties();
        disabledProperties.setEnabled(false);
        var unavailableService = new FoodbProductGraphService(disabledProperties);
        var unavailableMvc = MockMvcBuilders.standaloneSetup(new FoodbProductGraphController(unavailableService))
                .setControllerAdvice(new GlobalExceptionHandler()).build();
        unavailableMvc.perform(get("/knowledge/product/compounds/10/foods"))
                .andExpect(status().isServiceUnavailable())
                .andExpect(jsonPath("$.message").value(
                        "Product graph unavailable; no other graph was substituted"));
    }
}
