package com.chefkix.culinary.features.recipe.service;

import com.chefkix.culinary.common.enums.Difficulty;
import com.chefkix.culinary.common.enums.RecipeStatus;
import com.chefkix.culinary.common.enums.RecipeVisibility;
import com.chefkix.culinary.features.recipe.dto.request.IngredientRequest;
import com.chefkix.culinary.features.recipe.dto.request.RecipeRequest;
import com.chefkix.culinary.features.recipe.dto.request.StepRequest;
import com.chefkix.culinary.features.recipe.entity.Recipe;
import com.chefkix.culinary.features.recipe.mapper.RecipeMapper;
import com.chefkix.culinary.features.recipe.repository.RecipeRepository;
import com.chefkix.shared.exception.AppException;
import com.fasterxml.jackson.databind.ObjectMapper;
import jakarta.validation.Validator;
import java.util.HashMap;
import java.util.List;
import java.util.Optional;
import java.util.Set;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.*;
import static org.mockito.Mockito.*;

class EditorialRecipeImportServiceTest {
    private final RecipeRepository recipes = mock(RecipeRepository.class);
    private final RecipeMapper mapper = mock(RecipeMapper.class);
    private final DraftService drafts = mock(DraftService.class);
    private final Validator validator = mock(Validator.class);
    private final EditorialOperationLock lock = mock(EditorialOperationLock.class);
    private final HashMap<String, Recipe> stored = new HashMap<>();
    private final EditorialRecipeImportService service = new EditorialRecipeImportService(
            recipes, mapper, drafts, validator, new ObjectMapper(), lock);

    @BeforeEach void setup() {
        when(lock.acquire()).thenReturn(mock(EditorialOperationLock.Lease.class));
        when(validator.validate(any())).thenReturn(Set.of());
        when(recipes.findById(anyString())).thenAnswer(i -> Optional.ofNullable(stored.get(i.getArgument(0))));
        when(recipes.findByTitleIgnoreCase(anyString())).thenReturn(List.of());
        when(recipes.insert(any(Recipe.class))).thenAnswer(i -> {
            Recipe r = i.getArgument(0); stored.put(r.getId(), r); return r;
        });
        when(mapper.toRecipe(any())).thenAnswer(i -> {
            RecipeRequest r = i.getArgument(0);
            return Recipe.builder().title(r.getTitle()).description(r.getDescription())
                    .coverImageUrl(r.getCoverImageUrl()).difficulty(r.getDifficulty())
                    .servings(r.getServings()).build();
        });
        when(drafts.publishEditorialRecipe(anyString())).thenAnswer(i -> {
            Recipe r = stored.get(i.getArgument(0));
            r.setStatus(RecipeStatus.PUBLISHED);
            r.setRecipeVisibility(RecipeVisibility.PUBLIC);
            return null;
        });
    }

    private EditorialRecipeImportService.Item item(String key, String title) {
        var recipe = RecipeRequest.builder().title(title).description("A recipe")
                .difficulty(Difficulty.BEGINNER).servings(1).coverImageUrl(List.of("https://example.org/cover.webp"))
                .fullIngredientList(List.of(IngredientRequest.builder().name("rice").quantity("1").unit("cup").build()))
                .steps(List.of(StepRequest.builder().stepNumber(1).title("Cook").description("Cook rice").build())).build();
        return new EditorialRecipeImportService.Item(key, recipe, "https://example.org/source", "Public domain", "Credit");
    }

    @Test void previewDoesNotWriteAndReplayDoesNotRepublish() {
        var batch = new EditorialRecipeImportService.Batch(null, List.of(item("banh-xeo", "Rice")));
        assertEquals("new", service.preview(batch).get(0).state());
        assertTrue(stored.isEmpty());
        var first = service.publish(batch);
        assertEquals(first, service.publish(batch));
        verify(recipes, times(1)).insert(any(Recipe.class));
        verify(drafts, times(1)).publishEditorialRecipe(anyString());
    }

    @Test void rejectsConflictsBeforeWriting() {
        var batch = new EditorialRecipeImportService.Batch(null, List.of(item("banh-xeo", "Rice"), item("banh-xeo", "Other")));
        assertThrows(AppException.class, () -> service.publish(batch));
        assertTrue(stored.isEmpty());
        assertThrows(AppException.class, () -> service.preview(new EditorialRecipeImportService.Batch(
                "not-editorial", List.of(item("banh-xeo", "Rice")))));
    }

    @Test void changedContentCannotReplacePublishedRecipe() {
        service.publish(new EditorialRecipeImportService.Batch(null, List.of(item("banh-xeo", "Rice"))));
        assertThrows(AppException.class, () -> service.publish(new EditorialRecipeImportService.Batch(
                null, List.of(item("banh-xeo", "Different")))));
        assertEquals(1, stored.size());
    }

    @Test void localizedTitleAndSourceKeyCollisionsStopBeforeWrites() {
        var batch = new EditorialRecipeImportService.Batch(null, List.of(item("banh-xeo", "Crispy crepes")));
        when(recipes.existsByTitleIgnoreCaseAndIdNot(eq("Bánh xèo"), anyString())).thenReturn(true);
        assertThrows(AppException.class, () -> service.publish(batch));
        assertTrue(stored.isEmpty());
        when(recipes.existsByTitleIgnoreCaseAndIdNot(eq("Bánh xèo"), anyString())).thenReturn(false);
        when(recipes.existsByEditorialSourceKeyAndIdNot(eq("banh-xeo"), anyString())).thenReturn(true);
        assertThrows(AppException.class, () -> service.publish(batch));
        assertTrue(stored.isEmpty());
    }

    @Test void partialFailureResumesOnlyMatchingDraftWithoutDuplicateInsert() {
        var batch = new EditorialRecipeImportService.Batch(null, List.of(
                item("banh-xeo", "Crispy crepes"), item("bun-cha-ha-noi", "Grilled pork vermicelli")));
        var calls = new java.util.concurrent.atomic.AtomicInteger();
        doAnswer(i -> {
            if (calls.incrementAndGet() == 2) throw new IllegalStateException("interrupted");
            Recipe recipe = stored.get(i.getArgument(0));
            recipe.setStatus(RecipeStatus.PUBLISHED);
            recipe.setRecipeVisibility(RecipeVisibility.PUBLIC);
            return null;
        }).when(drafts).publishEditorialRecipe(anyString());
        assertThrows(IllegalStateException.class, () -> service.publish(batch));
        assertEquals(2, stored.size());
        assertEquals(2, service.publish(batch).size());
        assertTrue(stored.values().stream().allMatch(r -> r.getStatus() == RecipeStatus.PUBLISHED));
        verify(recipes, times(2)).insert(any(Recipe.class));
        verify(drafts, times(3)).publishEditorialRecipe(anyString());
    }

    @Test void bundledCoverMustMatchItsSourceKey() {
        var item = item("banh-xeo", "Rice");
        item.recipe().setCoverImageUrl(List.of("/chefkix-bep/other.webp"));
        assertThrows(AppException.class, () -> service.preview(
                new EditorialRecipeImportService.Batch(null, List.of(item))));
        item.recipe().setCoverImageUrl(List.of("/chefkix-bep/banh-xeo.webp"));
        assertEquals("new", service.preview(
                new EditorialRecipeImportService.Batch(null, List.of(item))).get(0).state());
    }
}
