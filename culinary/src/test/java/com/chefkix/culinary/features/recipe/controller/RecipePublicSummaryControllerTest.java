package com.chefkix.culinary.features.recipe.controller;

import com.chefkix.culinary.common.enums.RecipeStatus;
import com.chefkix.culinary.common.enums.RecipeVisibility;
import com.chefkix.culinary.api.RecipeProvider;
import com.chefkix.culinary.api.dto.RecipeSummaryInfo;
import com.chefkix.shared.exception.GlobalExceptionHandler;
import org.junit.jupiter.api.Test;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;

import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

class RecipePublicSummaryControllerTest {

    @Test
    void returnsTheMinimalAiCatalogEnvelopeAtTheConfiguredLookupPath() throws Exception {
        RecipeProvider provider = mock(RecipeProvider.class);
        String id = "0123456789abcdef01234567";
        when(provider.getPublicRecipeSummary(id)).thenReturn(RecipeSummaryInfo.builder()
                .id(id)
                .title("Pho")
                .recipeStatus("PUBLISHED")
                .recipeVisibility("PUBLIC")
                .build());
        var mvc = MockMvcBuilders.standaloneSetup(new PublicRecipeSummaryController(provider))
                .setControllerAdvice(new GlobalExceptionHandler())
                .build();

        mvc.perform(get("/recipes/public-summary/{id}", id))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.success").value(true))
                .andExpect(jsonPath("$.data.id").value(id))
                .andExpect(jsonPath("$.data.title").value("Pho"))
                .andExpect(jsonPath("$.data.recipeStatus").value("PUBLISHED"))
                .andExpect(jsonPath("$.data.recipeVisibility").value("PUBLIC"))
                .andExpect(jsonPath("$.data.description").doesNotExist())
                .andExpect(jsonPath("$.data.steps").doesNotExist());

        verify(provider).getPublicRecipeSummary(id);
    }

    @Test
    void doesNotSerializeAnEnvelopeForMissingOrNonPublicRecipes() throws Exception {
        RecipeProvider provider = mock(RecipeProvider.class);
        String id = "0123456789abcdef01234567";
        when(provider.getPublicRecipeSummary(id)).thenReturn(null);
        var mvc = MockMvcBuilders.standaloneSetup(new PublicRecipeSummaryController(provider))
                .setControllerAdvice(new GlobalExceptionHandler())
                .build();

        mvc.perform(get("/recipes/public-summary/{id}", id))
                .andExpect(status().isNotFound())
                .andExpect(jsonPath("$.success").value(false))
                .andExpect(jsonPath("$.data").doesNotExist());
    }
}
