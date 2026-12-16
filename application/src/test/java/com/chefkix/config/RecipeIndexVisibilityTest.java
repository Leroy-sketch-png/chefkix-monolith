package com.chefkix.config;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import com.chefkix.culinary.common.enums.RecipeStatus;
import com.chefkix.culinary.common.enums.RecipeVisibility;
import com.chefkix.culinary.features.knowledge.repository.KnowledgeIngredientRepository;
import com.chefkix.culinary.features.recipe.entity.Recipe;
import com.chefkix.culinary.features.recipe.events.RecipeIndexEvent;
import java.util.List;
import java.util.Optional;
import java.util.Set;
import org.bson.Document;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.ArgumentCaptor;
import org.springframework.boot.test.system.CapturedOutput;
import org.springframework.boot.test.system.OutputCaptureExtension;
import org.springframework.data.mongodb.core.MongoTemplate;
import org.springframework.data.mongodb.core.query.Query;

@ExtendWith(OutputCaptureExtension.class)
class RecipeIndexVisibilityTest {
    private final TypesenseService search = mock(TypesenseService.class);
    private final MongoTemplate mongo = mock(MongoTemplate.class);
    private final TypesenseDataSyncer syncer = new TypesenseDataSyncer(
            search, mongo, mock(KnowledgeIngredientRepository.class), false);

    @Test
    void eventRemovesIneligibleRecipesAndNeverIndexesThem() {
        when(search.isHealthy()).thenReturn(true);
        for (Recipe recipe : List.of(
                recipe("private", RecipeStatus.PUBLISHED, RecipeVisibility.PRIVATE),
                recipe("friends", RecipeStatus.PUBLISHED, RecipeVisibility.FRIENDS_ONLY),
                recipe("pending", RecipeStatus.PUBLISHED, RecipeVisibility.PENDING),
                recipe("unknown-visibility", RecipeStatus.PUBLISHED, null),
                recipe("draft", RecipeStatus.DRAFT, RecipeVisibility.PUBLIC),
                recipe("unknown-status", null, RecipeVisibility.PUBLIC))) {
            syncer.onRecipeIndexEvent(RecipeIndexEvent.index(recipe));
            verify(search).deleteDocument("recipes", recipe.getId());
        }
        verify(search, never()).upsertDocument(eq("recipes"), any());
    }

    @Test
    void publicPublishedEventStillIndexes() {
        when(search.isHealthy()).thenReturn(true);
        when(search.upsertDocument(eq("recipes"), any())).thenReturn(true);
        syncer.onRecipeIndexEvent(RecipeIndexEvent.index(
                recipe("public", RecipeStatus.PUBLISHED, RecipeVisibility.PUBLIC)));
        verify(search).upsertDocument(eq("recipes"), any());
        verify(search, never()).deleteDocument("recipes", "public");
    }

    @Test
    void startupImportsOnlyPublicAndPrunesNonpublic() {
        when(mongo.find(any(Query.class), eq(Document.class), eq("recipes")))
                .thenReturn(List.of(
                        new Document("_id", "public").append("status", "PUBLISHED")
                                .append("recipeVisibility", "PUBLIC"),
                        new Document("_id", "private").append("status", "PUBLISHED")
                                .append("recipeVisibility", "PRIVATE"),
                        new Document("_id", "unknown").append("status", "PUBLISHED"),
                        new Document("_id", "draft").append("status", "DRAFT")
                                .append("recipeVisibility", "PUBLIC")));
        when(search.importDocuments(eq("recipes"), any())).thenReturn(1);
        when(search.listDocumentIds("recipes"))
                .thenReturn(Optional.of(Set.of("public", "private", "unknown", "draft")));
        syncer.syncRecipes();
        ArgumentCaptor<Query> query = ArgumentCaptor.forClass(Query.class);
        verify(mongo).find(query.capture(), eq(Document.class), eq("recipes"));
        assertEquals(RecipeStatus.PUBLISHED, query.getValue().getQueryObject().get("status"));
        assertEquals(RecipeVisibility.PUBLIC, query.getValue().getQueryObject().get("recipeVisibility"));
        verify(search).deleteDocument("recipes", "private");
        verify(search).deleteDocument("recipes", "unknown");
        verify(search).deleteDocument("recipes", "draft");
        verify(search, never()).deleteDocument("recipes", "public");
    }

    @Test
    void startupWithNoPublicRecipesPrunesStaleDocuments() {
        when(mongo.find(any(Query.class), eq(Document.class), eq("recipes"))).thenReturn(List.of());
        when(search.listDocumentIds("recipes")).thenReturn(Optional.of(Set.of("stale")));
        syncer.syncRecipes();
        verify(search).deleteDocument("recipes", "stale");
    }

    @Test
    void failedUpsertIsNotReportedAsIndexed(CapturedOutput output) {
        when(search.isHealthy()).thenReturn(true);
        when(search.upsertDocument(eq("recipes"), any())).thenReturn(false);
        syncer.onRecipeIndexEvent(RecipeIndexEvent.index(
                recipe("failed-public", RecipeStatus.PUBLISHED, RecipeVisibility.PUBLIC)));
        assertTrue(output.getAll().contains("Could not upsert public recipe failed-public"));
        assertFalse(output.getAll().contains("Real-time indexed recipe failed-public"));
    }

    private static Recipe recipe(String id, RecipeStatus status, RecipeVisibility visibility) {
        return Recipe.builder().id(id).userId("creator-fixture").title("Fixture")
                .status(status).recipeVisibility(visibility).build();
    }
}
