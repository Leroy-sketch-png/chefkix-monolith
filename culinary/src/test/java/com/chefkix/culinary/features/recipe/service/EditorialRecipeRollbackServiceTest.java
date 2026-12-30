package com.chefkix.culinary.features.recipe.service;

import com.chefkix.culinary.common.enums.RecipeStatus;
import com.chefkix.culinary.common.enums.SessionStatus;
import com.chefkix.culinary.features.recipe.entity.Recipe;
import com.chefkix.culinary.features.recipe.events.RecipeIndexEvent;
import com.chefkix.culinary.features.recipe.repository.RecipeRepository;
import com.chefkix.culinary.features.session.repository.CookingSessionRepository;
import com.chefkix.identity.api.EditorialAuthorVerifier;
import com.chefkix.shared.exception.AppException;
import java.nio.charset.StandardCharsets;
import java.util.Optional;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.springframework.context.ApplicationEventPublisher;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

class EditorialRecipeRollbackServiceTest {
    @Test void onlyMatchingCatalogRecordWithoutActiveSessionsCanBeArchived() {
        String author = "editorial-test";
        String key = "banh-xeo";
        String id = UUID.nameUUIDFromBytes(("editorial:" + author + ":" + key)
                .getBytes(StandardCharsets.UTF_8)).toString();
        var recipe = Recipe.builder().id(id).userId(author).editorialSourceKey(key)
                .editorialPayloadHash("hash").status(RecipeStatus.PUBLISHED).build();
        var repo = mock(RecipeRepository.class);
        var sessions = mock(CookingSessionRepository.class);
        var authors = mock(EditorialAuthorVerifier.class);
        var events = mock(ApplicationEventPublisher.class);
        when(repo.findById(id)).thenReturn(Optional.of(recipe));
        when(authors.findEditorialAuthorId()).thenReturn(author);
        var lock = mock(EditorialOperationLock.class);
        when(lock.acquire()).thenReturn(mock(EditorialOperationLock.Lease.class));
        var service = new EditorialRecipeRollbackService(repo, sessions, authors, events, lock);
        assertThrows(AppException.class, () -> service.archive(id, "wrong"));
        when(sessions.countByRecipeIdAndStatus(id, SessionStatus.PAUSED)).thenReturn(1L);
        assertThrows(AppException.class, () -> service.archive(id, "hash"));
        verify(repo, never()).save(any());
        when(sessions.countByRecipeIdAndStatus(id, SessionStatus.PAUSED)).thenReturn(0L);
        service.archive(id, "hash");
        assertEquals(RecipeStatus.ARCHIVED, recipe.getStatus());
        service.archive(id, "hash");
        verify(repo, times(1)).save(recipe);
        verify(events, times(1)).publishEvent(RecipeIndexEvent.remove(id));
    }
}
