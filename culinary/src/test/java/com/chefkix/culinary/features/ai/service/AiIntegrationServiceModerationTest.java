package com.chefkix.culinary.features.ai.service;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.when;
import static org.mockito.Mockito.verify;

import com.chefkix.culinary.common.client.AIRestClient;
import com.chefkix.culinary.features.ai.dto.internal.AIModerationRequest;
import com.chefkix.culinary.features.ai.dto.internal.AIModerationResponse;
import com.chefkix.culinary.features.ai.dto.internal.AIValidationRequest;
import com.chefkix.culinary.features.ai.dto.internal.AIValidationResponse;
import com.chefkix.culinary.features.recipe.entity.Recipe;
import com.chefkix.culinary.features.recipe.entity.Step;
import com.chefkix.culinary.features.recipe.entity.StepVariation;
import com.chefkix.culinary.features.recipe.mapper.RecipeMapper;
import com.chefkix.culinary.features.recipe.repository.RecipeRepository;
import com.chefkix.shared.exception.AppException;
import com.chefkix.shared.exception.ErrorCode;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.Mock;
import org.mockito.ArgumentCaptor;
import org.mockito.junit.jupiter.MockitoExtension;

@ExtendWith(MockitoExtension.class)
class AiIntegrationServiceModerationTest {

    @Mock AIRestClient aiRestClient;
    @Mock RecipeMapper recipeMapper;
    @Mock RecipeRepository recipeRepository;

    @Test
    void flaggedRecipeIsNotApprovedForPublishing() {
        AIModerationResponse response = response("flag");
        when(aiRestClient.moderateContent(any(AIModerationRequest.class))).thenReturn(response);

        assertThatThrownBy(() -> service().moderateRecipeContent(recipe()))
                .isInstanceOfSatisfying(AppException.class, error ->
                        assertThat(error.getErrorCode()).isEqualTo(ErrorCode.RECIPE_MODERATION_FAILED));
    }

    @Test
    void unknownRecipeModerationActionFailsClosed() {
        when(aiRestClient.moderateContent(any(AIModerationRequest.class))).thenReturn(response("review"));

        assertThatThrownBy(() -> service().moderateRecipeContent(recipe()))
                .isInstanceOfSatisfying(AppException.class, error ->
                        assertThat(error.getErrorCode()).isEqualTo(ErrorCode.RECIPE_MODERATION_FAILED));
    }

    @Test
    void missingRecipeModerationResponseFailsClosed() {
        when(aiRestClient.moderateContent(any(AIModerationRequest.class))).thenReturn(null);

        assertThatThrownBy(() -> service().moderateRecipeContent(recipe()))
                .isInstanceOfSatisfying(AppException.class, error ->
                        assertThat(error.getErrorCode()).isEqualTo(ErrorCode.RECIPE_MODERATION_FAILED));
    }

    @Test
    void explicitlyApprovedRecipePassesModeration() {
        AIModerationResponse response = response("approve");
        when(aiRestClient.moderateContent(any(AIModerationRequest.class))).thenReturn(response);

        assertThat(service().moderateRecipeContent(recipe())).isSameAs(response);
    }

    @Test
    void sendsCreatorWrittenVariationThroughExistingValidationAndModeration() {
        StepVariation variation = new StepVariation();
        variation.setId("shiitake-form-1");
        variation.setOriginalForm("nấm hương tươi");
        variation.setAlternativeForm("nấm hương khô");
        variation.setInstruction("Ngâm theo hướng dẫn trên bao bì, để ráo rồi thái lát.");
        Step step = new Step();
        step.setStepNumber(1);
        step.setDescription("Thái lát nấm hương tươi.");
        step.setVariations(java.util.List.of(variation));
        Recipe recipe = recipe();
        recipe.setSteps(java.util.List.of(step));

        AIValidationResponse validation = new AIValidationResponse();
        validation.setContentSafe(true);
        when(aiRestClient.validateRecipe(any(AIValidationRequest.class))).thenReturn(validation);
        when(aiRestClient.moderateContent(any(AIModerationRequest.class)))
                .thenReturn(response("approve"));

        service().validateRecipeForPublish(recipe);
        service().moderateRecipeContent(recipe);

        ArgumentCaptor<AIValidationRequest> validationCaptor =
                ArgumentCaptor.forClass(AIValidationRequest.class);
        verify(aiRestClient).validateRecipe(validationCaptor.capture());
        assertThat(validationCaptor.getValue().getSteps())
                .anySatisfy(text -> {
                    assertThat(text).contains("nấm hương tươi", "nấm hương khô");
                    assertThat(text).contains("Ngâm theo hướng dẫn trên bao bì");
                });

        ArgumentCaptor<AIModerationRequest> moderationCaptor =
                ArgumentCaptor.forClass(AIModerationRequest.class);
        verify(aiRestClient).moderateContent(moderationCaptor.capture());
        assertThat(moderationCaptor.getValue().getContent())
                .contains("Creator-written step variation")
                .contains("nấm hương tươi", "nấm hương khô")
                .contains("Ngâm theo hướng dẫn trên bao bì");
    }

    private AiIntegrationService service() {
        return new AiIntegrationService(aiRestClient, recipeMapper, recipeRepository);
    }

    private static Recipe recipe() {
        return Recipe.builder().id("recipe-1").userId("creator-1").title("Test recipe").build();
    }

    private static AIModerationResponse response(String action) {
        AIModerationResponse response = new AIModerationResponse();
        response.setAction(action);
        return response;
    }
}
