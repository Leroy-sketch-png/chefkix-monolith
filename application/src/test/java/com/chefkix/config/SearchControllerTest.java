package com.chefkix.config;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;
import static org.mockito.Mockito.verifyNoInteractions;

import com.fasterxml.jackson.databind.ObjectMapper;
import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;
import org.springframework.data.mongodb.core.MongoTemplate;
import org.springframework.data.mongodb.core.query.Query;
import org.springframework.test.util.ReflectionTestUtils;
import org.springframework.web.client.RestClient;

class SearchControllerTest {

    @Test
    void editorialVietnameseAliasUsesKeywordSearchWithoutEmbedding() {
        TypesenseService typesense = mock(TypesenseService.class);
        MongoTemplate mongo = mock(MongoTemplate.class);
        RestClient ai = mock(RestClient.class);
        when(mongo.exists(org.mockito.ArgumentMatchers.any(Query.class), eq("recipes"))).thenReturn(true);
        when(typesense.searchOrEmpty(eq("recipes"), org.mockito.ArgumentMatchers.any()))
                .thenReturn(Map.of("found", 0, "hits", List.of()));
        SearchController controller = new SearchController(typesense, mongo, new ObjectMapper(), "http://ai.test", "");
        ReflectionTestUtils.setField(controller, "aiRestClient", ai);
        controller.unifiedSearch("Cà phê sữa đá", "recipes", 10, 1, null, null, null, null, null, null);
        verify(typesense).searchOrEmpty(eq("recipes"), org.mockito.ArgumentMatchers.any());
        verifyNoInteractions(ai);
    }

    @Test
    void combinedRecipeSearchAppliesEveryVisibleConstraint() {
        TypesenseService typesenseService = mock(TypesenseService.class);
        when(typesenseService.search(eq("recipes"), org.mockito.ArgumentMatchers.any()))
                .thenReturn(Map.of("found", 0, "hits", List.of()));
        SearchController controller = new SearchController(
                typesenseService, mock(MongoTemplate.class), new ObjectMapper(), "http://ai.test", "");

        controller.unifiedSearch(
                "chicken",
                "recipes",
                20,
                2,
                List.of("Beginner", "Advanced"),
                List.of("Vietnamese", "Italian"),
                List.of("gluten-free", "high-protein"),
                30,
                4.0,
                "Foolproof");

        @SuppressWarnings("unchecked")
        ArgumentCaptor<Map<String, String>> params = ArgumentCaptor.forClass(Map.class);
        verify(typesenseService).search(eq("recipes"), params.capture());
        // Only the verified, deduplicated list is paged.
        assertEquals("1", params.getValue().get("page"));
        assertEquals("250", params.getValue().get("per_page"));
        assertEquals(
                "difficulty:=[`Beginner`, `Advanced`]"
                        + " && cuisine:=[`Vietnamese`, `Italian`]"
                        + " && tags:=`gluten-free`"
                        + " && tags:=`high-protein`"
                        + " && totalTime:<=30"
                        + " && avgRating:>=4.0"
                        + " && qualityTier:=`Foolproof`",
                params.getValue().get("filter_by"));
    }

    @Test
    void unfilteredRecipeSearchRequiresAllQueryTokensAndKeepsTypoTolerance() {
        TypesenseService typesenseService = mock(TypesenseService.class);
        when(typesenseService.search(eq("recipes"), org.mockito.ArgumentMatchers.any()))
                .thenReturn(Map.of("found", 0, "hits", List.of()));
        SearchController controller = new SearchController(
                typesenseService, mock(MongoTemplate.class), new ObjectMapper(), "http://ai.test", "");

        controller.unifiedSearch("Bánh xèo", "recipes", 10, 1, null, null, null, null, null, null);

        @SuppressWarnings("unchecked")
        ArgumentCaptor<Map<String, String>> params = ArgumentCaptor.forClass(Map.class);
        verify(typesenseService).search(eq("recipes"), params.capture());
        assertFalse(params.getValue().containsKey("filter_by"));
        assertEquals("0", params.getValue().get("drop_tokens_threshold"));
        assertEquals("2", params.getValue().get("num_typos"));
        assertEquals("1", params.getValue().get("typo_tokens_threshold"));
    }

    @Test
    void recipeAutocompleteRequiresAllTokensAndKeepsTypoTolerance() {
        TypesenseService typesenseService = mock(TypesenseService.class);
        when(typesenseService.searchOrEmpty(eq("recipes"), org.mockito.ArgumentMatchers.any()))
                .thenReturn(Map.of("found", 0, "hits", List.of()));
        SearchController controller = new SearchController(
                typesenseService, mock(MongoTemplate.class), new ObjectMapper(), "http://ai.test", "");

        controller.autocomplete("Bánh xèo", "recipes", 5);

        @SuppressWarnings("unchecked")
        ArgumentCaptor<Map<String, String>> params = ArgumentCaptor.forClass(Map.class);
        verify(typesenseService).searchOrEmpty(eq("recipes"), params.capture());
        assertEquals("0", params.getValue().get("drop_tokens_threshold"));
        assertEquals("2", params.getValue().get("num_typos"));
        assertEquals("1", params.getValue().get("typo_tokens_threshold"));
    }

    @Test
    void nonRecipeAutocompleteKeepsExistingTokenDroppingBehavior() {
        TypesenseService typesenseService = mock(TypesenseService.class);
        when(typesenseService.searchOrEmpty(eq("ingredients"), org.mockito.ArgumentMatchers.any()))
                .thenReturn(Map.of("found", 0, "hits", List.of()));
        SearchController controller = new SearchController(
                typesenseService, mock(MongoTemplate.class), new ObjectMapper(), "http://ai.test", "");

        controller.autocomplete("Bánh xèo", "ingredients", 5);

        @SuppressWarnings("unchecked")
        ArgumentCaptor<Map<String, String>> params = ArgumentCaptor.forClass(Map.class);
        verify(typesenseService).searchOrEmpty(eq("ingredients"), params.capture());
        assertFalse(params.getValue().containsKey("drop_tokens_threshold"));
    }
}
