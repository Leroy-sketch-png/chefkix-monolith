package com.chefkix.culinary.features.recipe.service;

import com.chefkix.culinary.common.enums.RecipeStatus;
import com.chefkix.culinary.common.enums.SessionStatus;
import com.chefkix.culinary.features.recipe.events.RecipeIndexEvent;
import com.chefkix.culinary.features.recipe.repository.RecipeRepository;
import com.chefkix.culinary.features.session.repository.CookingSessionRepository;
import com.chefkix.identity.api.EditorialAuthorVerifier;
import com.chefkix.shared.exception.AppException;
import com.chefkix.shared.exception.ErrorCode;
import java.nio.charset.StandardCharsets;
import java.util.Objects;
import java.util.UUID;
import lombok.RequiredArgsConstructor;
import org.springframework.context.ApplicationEventPublisher;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.stereotype.Service;

/** Soft rollback of one explicitly identified catalog record. Never deletes a document. */
@Service
@RequiredArgsConstructor
public class EditorialRecipeRollbackService {
    private final RecipeRepository recipes;
    private final CookingSessionRepository sessions;
    private final EditorialAuthorVerifier authors;
    private final ApplicationEventPublisher events;
    private final EditorialOperationLock lock;

    @PreAuthorize("hasAuthority('ROLE_ADMIN') or @localEditorialAccess.isAuthorized(authentication)")
    public void archive(String id, String expectedHash) {
        try (var lease = lock.acquire()) {
            archiveLocked(id, expectedHash, lease);
        }
    }

    private void archiveLocked(String id, String expectedHash, EditorialOperationLock.Lease lease) {
        String author = authors.findEditorialAuthorId();
        var recipe = recipes.findById(id).orElseThrow(() -> new AppException(ErrorCode.RECIPE_NOT_FOUND));
        String key = recipe.getEditorialSourceKey();
        if (author == null || !author.equals(recipe.getUserId()) || key == null
                || !EditorialRecipeImportService.VIETNAMESE_KEYS.contains(key)
                || expectedHash == null || !Objects.equals(expectedHash, recipe.getEditorialPayloadHash())
                || !id.equals(UUID.nameUUIDFromBytes(("editorial:" + author + ":" + key)
                        .getBytes(StandardCharsets.UTF_8)).toString())) {
            throw new AppException(ErrorCode.UNAUTHORIZED);
        }
        if (recipe.getStatus() == RecipeStatus.ARCHIVED) return;
        if (recipe.getStatus() != RecipeStatus.PUBLISHED && recipe.getStatus() != RecipeStatus.DRAFT) {
            throw new AppException(ErrorCode.INVALID_ACTION);
        }
        long active = sessions.countByRecipeIdAndStatus(id, SessionStatus.IN_PROGRESS)
                + sessions.countByRecipeIdAndStatus(id, SessionStatus.PAUSED);
        if (active > 0) throw new AppException(ErrorCode.INVALID_REQUEST);
        lease.renew();
        recipe.setStatus(RecipeStatus.ARCHIVED);
        recipes.save(recipe);
        events.publishEvent(RecipeIndexEvent.remove(id));
    }
}
