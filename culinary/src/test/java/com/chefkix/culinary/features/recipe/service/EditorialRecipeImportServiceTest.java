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
import com.chefkix.identity.api.EditorialAuthorVerifier;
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
    private final EditorialAuthorVerifier authors = mock(EditorialAuthorVerifier.class);
    private final RecipeRepository recipes = mock(RecipeRepository.class);
    private final RecipeMapper mapper = mock(RecipeMapper.class);
    private final DraftService drafts = mock(DraftService.class);
    private final Validator validator = mock(Validator.class);
    private final EditorialOperationLock lock = mock(EditorialOperationLock.class);
    private final HashMap<String, Recipe> stored = new HashMap<>();
    private final EditorialRecipeImportService service = new EditorialRecipeImportService(
            authors, recipes, mapper, drafts, validator, new ObjectMapper(), lock);

    @BeforeEach void setup() {
        when(lock.acquire()).thenReturn(mock(EditorialOperationLock.Lease.class));
        when(authors.isEditorialAuthor("author")).thenReturn(true);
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
        when(drafts.publishEditorialRecipe(anyString(), eq("author"))).thenAnswer(i -> {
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
        var batch = new EditorialRecipeImportService.Batch("author", List.of(item("rice", "Rice")));
        assertEquals("new", service.preview(batch).get(0).state());
        assertTrue(stored.isEmpty());
        var first = service.publish(batch);
        assertEquals(first, service.publish(batch));
        verify(recipes, times(1)).insert(any(Recipe.class));
        verify(drafts, times(1)).publishEditorialRecipe(anyString(), eq("author"));
    }

    @Test void rejectsConflictsBeforeWriting() {
        var batch = new EditorialRecipeImportService.Batch("author", List.of(item("rice", "Rice"), item("rice", "Other")));
        assertThrows(AppException.class, () -> service.publish(batch));
        assertTrue(stored.isEmpty());
        assertThrows(AppException.class, () -> service.preview(new EditorialRecipeImportService.Batch(
                "not-editorial", List.of(item("rice", "Rice")))));
    }

    @Test void changedContentCannotReplacePublishedRecipe() {
        service.publish(new EditorialRecipeImportService.Batch("author", List.of(item("rice", "Rice"))));
        assertThrows(AppException.class, () -> service.publish(new EditorialRecipeImportService.Batch(
                "author", List.of(item("rice", "Different")))));
        assertEquals(1, stored.size());
    }

    @Test void bundledCoverMustMatchItsSourceKey() {
        var item = item("rice", "Rice");
        item.recipe().setCoverImageUrl(List.of("/chefkix-bep/other.webp"));
        assertThrows(AppException.class, () -> service.preview(
                new EditorialRecipeImportService.Batch("author", List.of(item))));
        item.recipe().setCoverImageUrl(List.of("/chefkix-bep/rice.webp"));
        assertEquals("new", service.preview(
                new EditorialRecipeImportService.Batch("author", List.of(item))).get(0).state());
    }
}
