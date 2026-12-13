package com.chefkix.culinary.features.recipe.service;

import static org.assertj.core.api.Assertions.assertThat;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.*;

import com.chefkix.culinary.common.dto.response.AuthorResponse;
import com.chefkix.culinary.common.enums.RecipeStatus;
import com.chefkix.culinary.common.enums.RecipeVisibility;
import com.chefkix.culinary.common.helper.AsyncHelper;
import com.chefkix.culinary.common.helper.RecipeHelper;
import com.chefkix.culinary.features.ai.service.AiIntegrationService;
import com.chefkix.culinary.features.interaction.service.InteractionService;
import com.chefkix.culinary.features.recipe.controller.DraftController;
import com.chefkix.culinary.features.recipe.dto.request.RecipePublishRequest;
import com.chefkix.culinary.features.recipe.entity.Ingredient;
import com.chefkix.culinary.features.recipe.entity.Recipe;
import com.chefkix.culinary.features.recipe.entity.Step;
import com.chefkix.culinary.features.recipe.mapper.*;
import com.chefkix.culinary.features.recipe.repository.RecipeRepository;
import com.chefkix.culinary.features.session.dto.request.StartSessionRequest;
import com.chefkix.culinary.features.session.entity.CookingSession;
import com.chefkix.culinary.features.session.mapper.CookingSessionMapperImpl;
import com.chefkix.culinary.features.session.repository.ActiveCookingRedisRepository;
import com.chefkix.culinary.features.session.repository.CookingSessionRepository;
import com.chefkix.culinary.features.session.service.CookingSessionService;
import com.chefkix.identity.api.ProfileProvider;
import com.chefkix.shared.dto.ApiResponse;
import com.chefkix.shared.exception.AppException;
import com.chefkix.shared.exception.ErrorCode;
import com.chefkix.shared.exception.GlobalExceptionHandler;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.nio.file.Path;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.concurrent.CompletableFuture;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.Test;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.Spy;
import org.mockito.junit.jupiter.MockitoExtension;
import org.junit.jupiter.api.extension.ExtendWith;
import org.springframework.context.ApplicationEventPublisher;
import org.springframework.context.annotation.AnnotationConfigApplicationContext;
import org.springframework.security.authentication.TestingAuthenticationToken;
import org.springframework.security.core.context.SecurityContextHolder;

@ExtendWith(MockitoExtension.class)
class CreatorPublicationWireTest {
    @Mock RecipeRepository recipeRepository;
    @Mock CookingSessionRepository sessionRepository;
    @Mock ActiveCookingRedisRepository activeCookingRepository;
    @Mock AsyncHelper asyncHelper;
    @Mock RecipeHelper recipeHelper;
    @Mock ProfileProvider profileProvider;
    @Mock InteractionService interactionService;
    @Mock ApplicationEventPublisher events;
    @Mock AiIntegrationService moderation;
    @Mock RecipeMapper detailMapper;
    @Spy CookingSessionMapperImpl sessionMapper = new CookingSessionMapperImpl();
    @InjectMocks RecipeService reader;
    @InjectMocks CookingSessionService cooking;

    @AfterEach
    void clearAuthentication() {
        SecurityContextHolder.clearContext();
    }

    private void authenticate(String actor) {
        SecurityContextHolder.getContext().setAuthentication(new TestingAuthenticationToken(actor, null));
    }

    private Recipe draft(String id) {
        Step step = new Step();
        step.setStepNumber(1);
        step.setTitle("Whisk");
        step.setDescription("Whisk the oats with water.");
        return Recipe.builder().id(id).userId("creator").title("Manual Oats")
            .status(RecipeStatus.DRAFT).servings(2).coverImageUrl(List.of("/fixture.jpg"))
            .fullIngredientList(List.of(new Ingredient("oats", "100", "g")))
            .steps(List.of(step)).build();
    }

    @Test
    void publishesAndHandsOffOnlyReadableRecipe() throws Exception {
        Recipe normal = draft("manual-1");
        Recipe privateRecipe = draft("private-1");
        Recipe untouched = draft("draft-1");
        Recipe blocked = draft("blocked-1");
        Map<String, Recipe> stored = Map.of(
            normal.getId(), normal, privateRecipe.getId(), privateRecipe,
            untouched.getId(), untouched, blocked.getId(), blocked);
        when(recipeRepository.findById(any())).thenAnswer(query -> Optional.ofNullable(stored.get(query.getArgument(0))));
        when(recipeRepository.save(any(Recipe.class))).thenAnswer(write -> write.getArgument(0));
        when(asyncHelper.getProfileAsync("creator")).thenReturn(
            CompletableFuture.completedFuture(AuthorResponse.builder().userId("creator").displayName("Fixture chef").build()));
        when(sessionRepository.save(any(CookingSession.class))).thenAnswer(write -> {
            CookingSession session = write.getArgument(0);
            session.setId("cook-" + session.getRecipeId());
            return session;
        });
        doAnswer(call -> {
            if (call.<Recipe>getArgument(0).getId().equals("blocked-1")) {
                throw new AppException(ErrorCode.RECIPE_MODERATION_FAILED);
            }
            return null;
        }).when(moderation).moderateRecipeContent(any());

        var wire = new LinkedHashMap<String, Object>();
        var errors = new GlobalExceptionHandler();
        ObjectMapper json = new ObjectMapper().findAndRegisterModules();
        try (var mapperContext = new AnnotationConfigApplicationContext(
                RecipeMapperImpl.class, IngredientMapperImpl.class, StepMapperImpl.class, StepVariationMapperImpl.class)) {
            var mapper = mapperContext.getBean(RecipeMapper.class);
            when(detailMapper.toRecipeDetailResponse(any())).thenAnswer(invocation ->
                mapper.toRecipeDetailResponse(invocation.getArgument(0)));
            var publisher = new DraftController(new DraftService(recipeRepository, mapper,
                mapperContext.getBean(StepMapper.class), mapperContext.getBean(IngredientMapper.class),
                asyncHelper, moderation, events));
            authenticate("creator");
            wire.put("draft", ApiResponse.success(mapper.toRecipeDetailResponse(normal)));
            var acknowledgement = publisher.publishRecipe("manual-1", new RecipePublishRequest());
            assertThat(acknowledgement.getData().getIsPublished()).isTrue();
            assertThat(normal.getRecipeVisibility()).isEqualTo(RecipeVisibility.PUBLIC);
            wire.put("published", acknowledgement);
            var privateRequest = new RecipePublishRequest();
            privateRequest.setVisibility(RecipeVisibility.PRIVATE);
            publisher.publishRecipe("private-1", privateRequest);
            assertThat(privateRecipe.getRecipeVisibility()).isEqualTo(RecipeVisibility.PRIVATE);
            var rejected = assertThrows(AppException.class,
                () -> publisher.publishRecipe("blocked-1", new RecipePublishRequest()));
            assertThat(blocked.getStatus()).isEqualTo(RecipeStatus.DRAFT);
            wire.put("publishFailure", errors.handleAppException(rejected).getBody());

            authenticate("viewer");
            var detail = reader.getRecipeById("manual-1");
            assertThat(detail.getId()).isEqualTo("manual-1");
            assertThat(detail.getRecipeStatus()).isEqualTo(RecipeStatus.PUBLISHED);
            assertThat(detail.getSteps().getFirst().getDescription()).contains("Whisk");
            wire.put("detail", ApiResponse.success(detail));
            when(profileProvider.isShowCookingActivity("viewer")).thenReturn(true);
            var session = cooking.startSession("viewer", StartSessionRequest.builder().recipeId("manual-1").build());
            assertThat(session.getSessionId()).isEqualTo("cook-manual-1");
            wire.put("started", ApiResponse.success(session));
            for (var id : List.of("draft-1", "missing-1", "private-1")) {
                var detailError = assertThrows(AppException.class, () -> reader.getRecipeById(id));
                assertThat(detailError.getErrorCode()).isEqualTo(ErrorCode.RECIPE_NOT_FOUND);
                wire.put(id, errors.handleAppException(detailError).getBody());
                var startError = assertThrows(AppException.class, () ->
                    cooking.startSession("viewer", StartSessionRequest.builder().recipeId(id).build()));
                assertThat(startError.getErrorCode()).isEqualTo(ErrorCode.RECIPE_NOT_FOUND);
            }
            verify(sessionRepository, times(1)).save(any());
            verify(activeCookingRepository, times(1)).setActive(any());

            authenticate("creator");
            assertThat(reader.getRecipeById("private-1").getId()).isEqualTo("private-1");
            assertThat(cooking.startSession("creator", StartSessionRequest.builder().recipeId("private-1").build())
                .getSessionId()).isEqualTo("cook-private-1");
            verify(activeCookingRepository, times(1)).setActive(any());
        }
        String output = System.getProperty("creatorPublicationReceiptPath");
        if (output != null) json.writeValue(Path.of(output).toFile(), wire);
    }
}
