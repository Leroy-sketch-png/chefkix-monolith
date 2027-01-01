package com.chefkix.culinary.features.recipe.service;

import com.chefkix.culinary.common.enums.RecipeStatus;
import com.chefkix.culinary.common.enums.RecipeVisibility;
import com.chefkix.culinary.features.recipe.entity.Recipe;
import com.chefkix.culinary.features.recipe.mapper.*;
import com.chefkix.culinary.features.recipe.repository.RecipeRepository;
import com.fasterxml.jackson.databind.ObjectMapper;
import jakarta.validation.Validation;
import java.util.HashMap;
import java.util.List;
import java.util.Optional;
import org.junit.jupiter.api.Test;
import org.mapstruct.factory.Mappers;
import org.springframework.test.util.ReflectionTestUtils;
import org.springframework.data.domain.PageImpl;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

class VietnameseCatalogTest {
    @Test void realCatalogValidatesMapsAndReplaysWithoutDuplicateWrites() {
        var ingredient = Mappers.getMapper(IngredientMapper.class);
        var step = Mappers.getMapper(StepMapper.class);
        ReflectionTestUtils.setField(step, "ingredientMapper", ingredient);
        ReflectionTestUtils.setField(step, "stepVariationMapper", Mappers.getMapper(StepVariationMapper.class));
        var mapper = Mappers.getMapper(RecipeMapper.class);
        ReflectionTestUtils.setField(mapper, "ingredientMapper", ingredient);
        ReflectionTestUtils.setField(mapper, "stepMapper", step);
        var repo = mock(RecipeRepository.class);
        var stored = new HashMap<String, Recipe>();
        when(repo.findById(anyString())).thenAnswer(i -> Optional.ofNullable(stored.get(i.getArgument(0))));
        when(repo.findByTitleIgnoreCase(anyString())).thenReturn(List.of());
        when(repo.insert(any(Recipe.class))).thenAnswer(i -> {
            Recipe r = i.getArgument(0);
            stored.put(r.getId(), r);
            return r;
        });
        when(repo.searchRecipes(any(), any())).thenAnswer(i -> {
            com.chefkix.culinary.common.dto.query.RecipeSearchQuery query = i.getArgument(0);
            return new PageImpl<>(stored.values().stream()
                    .filter(r -> r.getStatus() == RecipeStatus.PUBLISHED
                            && r.getRecipeVisibility() == RecipeVisibility.PUBLIC
                            && (r.getTitle().equals(query.getQuery())
                            || r.getEditorialSourceKey().replace('-', ' ').equals(query.getQuery()))).toList());
        });
        var drafts = mock(DraftService.class);
        var lock = mock(EditorialOperationLock.class);
        when(lock.acquire()).thenReturn(mock(EditorialOperationLock.Lease.class));
        when(drafts.publishEditorialRecipe(anyString())).thenAnswer(i -> {
            Recipe r = stored.get(i.getArgument(0));
            r.setStatus(RecipeStatus.PUBLISHED);
            r.setRecipeVisibility(RecipeVisibility.PUBLIC);
            return null;
        });
        try (var factory = Validation.buildDefaultValidatorFactory()) {
            var service = new EditorialRecipeImportService(repo, mapper, drafts,
                    factory.getValidator(), new ObjectMapper(), lock);
            assertEquals(6, service.operatorPreview().size());
            assertTrue(stored.isEmpty());
            verify(drafts, times(6)).checkEditorialRecipe(any());
            var preview = service.vietnameseCatalog(false);
            assertEquals(6, preview.size());
            assertTrue(stored.isEmpty());
            var published = service.vietnameseCatalog(true);
            assertEquals(6, stored.size());
            assertEquals(published, service.vietnameseCatalog(true));
            assertTrue(service.vietnameseReadback().stream().allMatch(r ->
                    r.contentMatches() && r.published() && r.publicVisible() && r.searchVisible()));
            verify(repo, times(6)).insert(any(Recipe.class));
            verify(drafts, times(6)).publishEditorialRecipe(anyString());
            assertTrue(stored.values().stream().allMatch(PlatformEditorialAuthor::matches));
            var detail = mapper.toRecipeDetailResponse(stored.values().iterator().next());
            assertEquals("Bếp ChefKix", detail.getAuthor().getDisplayName());
            assertNull(detail.getAuthor().getUserId());
            assertEquals("PLATFORM_EDITORIAL", detail.getAuthor().getType());
            assertEquals(2, service.kitchenPreview().size());
            var kitchen = service.kitchenCatalog(true);
            assertEquals(8, stored.size());
            assertEquals(kitchen, service.kitchenCatalog(true));
            assertTrue(service.kitchenReadback().stream().allMatch(r ->
                    r.contentMatches() && r.published() && r.publicVisible() && r.searchVisible()));
            assertEquals(6, service.vietnameseReadback().size());
            verify(repo, times(8)).insert(any(Recipe.class));
        }
    }
}
