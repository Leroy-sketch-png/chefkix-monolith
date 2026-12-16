package com.chefkix.config;

import com.chefkix.culinary.common.enums.RecipeStatus;
import com.chefkix.culinary.common.enums.RecipeVisibility;
import com.chefkix.culinary.features.knowledge.pantry.PantrySubstitutionController;
import com.chefkix.culinary.features.knowledge.pantry.PantrySubstitutionService;
import com.chefkix.culinary.features.recipe.entity.Ingredient;
import com.chefkix.culinary.features.recipe.entity.Recipe;
import com.chefkix.culinary.features.recipe.entity.Step;
import com.chefkix.culinary.features.recipe.repository.RecipeRepository;
import com.chefkix.identity.entity.UserProfile;
import com.chefkix.identity.entity.UserSettings;
import com.chefkix.identity.repository.UserProfileRepository;
import com.chefkix.identity.repository.UserSettingsRepository;
import com.chefkix.identity.service.ProfileProviderImpl;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.util.List;
import java.util.Optional;
import org.junit.jupiter.api.Test;
import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Import;
import org.springframework.http.MediaType;
import org.springframework.mock.web.MockServletContext;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.security.oauth2.jwt.JwtDecoder;
import org.springframework.security.web.FilterChainProxy;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.request.MockHttpServletRequestBuilder;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;
import org.springframework.web.context.support.AnnotationConfigWebApplicationContext;
import org.springframework.web.servlet.config.annotation.EnableWebMvc;

import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

class PantryAccountAuthorityContractTest {
    @Test
    void authenticatedAccountAndLatestSavedRestrictionsControlTheSamePantryRequest() throws Exception {
        try (var context = new AnnotationConfigWebApplicationContext()) {
            context.setServletContext(new MockServletContext());
            context.register(TestApplication.class);
            context.refresh();
            MockMvc mvc = MockMvcBuilders.webAppContextSetup(context)
                    .addFilters(context.getBean(FilterChainProxy.class)).build();
            var profiles = context.getBean(UserProfileRepository.class);
            var settings = context.getBean(UserSettingsRepository.class);
            mvc.perform(request()).andExpect(status().isUnauthorized());
            verifyNoInteractions(profiles, settings);

            for (String user : List.of("first", "second")) {
                when(profiles.findByUserId(user))
                        .thenReturn(Optional.of(UserProfile.builder().userId(user).allergenFlags(List.of()).build()));
            }
            when(settings.findByUserId("first")).thenReturn(Optional.empty());
            when(settings.findByUserId("second")).thenReturn(saved("second", List.of("vegetarian")));

            mvc.perform(authenticated("fixture-first")).andExpect(status().isOk())
                    .andExpect(jsonPath("$.data.status").value("matched"))
                    .andExpect(jsonPath("$.data.candidate").value("Lard"))
                    .andExpect(jsonPath("$.data.sourceUrl").isNotEmpty());
            refuses(mvc, "fixture-second", "withheld");
            refuses(mvc, "fixture-unknown", "unavailable");
            when(settings.findByUserId("first")).thenReturn(saved("first", List.of("No Pork")));
            refuses(mvc, "fixture-first", "withheld");
            when(settings.findByUserId("first")).thenReturn(saved("first", null));
            refuses(mvc, "fixture-first", "unavailable");
        }
    }

    private static Optional<UserSettings> saved(String user, List<String> restrictions) {
        return Optional.of(UserSettings.builder().userId(user)
                .cooking(UserSettings.CookingPreferences.builder().dietaryRestrictions(restrictions).build())
                .build());
    }

    private static void refuses(MockMvc mvc, String token, String result) throws Exception {
        mvc.perform(authenticated(token)).andExpect(status().isOk())
                .andExpect(jsonPath("$.data.status").value(result))
                .andExpect(jsonPath("$.data.candidate").doesNotExist())
                .andExpect(jsonPath("$.data.sourceUrl").doesNotExist());
    }

    private static MockHttpServletRequestBuilder authenticated(String token) {
        return request().header("Authorization", "Bearer " + token);
    }

    private static MockHttpServletRequestBuilder request() {
        return post("/api/v1/knowledge/substitutions/pantry").contextPath("/api/v1")
                .contentType(MediaType.APPLICATION_JSON)
                .content("""
                        {"recipeId":"fixture-recipe","stepNumber":1,"ingredient":"Oil",
                         "available":["Lard"],"diet":"pork_allowed","actionState":"unfinished"}
                        """);
    }

    @TestConfiguration(proxyBeanMethods = false)
    @EnableWebMvc
    @Import({SecurityConfig.class, PantrySubstitutionController.class, PantrySubstitutionService.class})
    static class TestApplication {
        @Bean JwtDecoder jwtDecoder() {
            return token -> Jwt.withTokenValue(token).header("alg", "none")
                    .subject(switch (token) {
                        case "fixture-first" -> "first";
                        case "fixture-second" -> "second";
                        default -> "unknown";
                    }).build();
        }

        @Bean UserProfileRepository profiles() { return mock(UserProfileRepository.class); }
        @Bean UserSettingsRepository settings() { return mock(UserSettingsRepository.class); }
        @Bean ObjectMapper objectMapper() { return new ObjectMapper(); }

        @Bean ProfileProviderImpl profileProvider(UserProfileRepository profiles, UserSettingsRepository settings) {
            // Only the two repositories are used by this read path.
            return new ProfileProviderImpl(null, null, null, null, null, profiles, settings, null, null, null);
        }

        @Bean RecipeRepository recipes() {
            var repository = mock(RecipeRepository.class);
            var ingredient = new Ingredient();
            ingredient.setName("Oil");
            var step = new Step();
            step.setStepNumber(1);
            step.setTitle("Fry garlic");
            step.setDescription("Thinly sliced garlic in oil on medium heat until golden and crispy. Remove half for topping.");
            when(repository.findById("fixture-recipe")).thenReturn(Optional.of(Recipe.builder()
                    .title("Garlic Fried Rice").status(RecipeStatus.PUBLISHED)
                    .recipeVisibility(RecipeVisibility.PUBLIC).dietaryTags(List.of("vegetarian"))
                    .fullIngredientList(List.of(ingredient)).steps(List.of(step)).build()));
            return repository;
        }
    }
}
