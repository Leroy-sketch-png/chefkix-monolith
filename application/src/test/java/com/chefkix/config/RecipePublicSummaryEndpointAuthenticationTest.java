package com.chefkix.config;

import com.chefkix.culinary.common.enums.RecipeStatus;
import com.chefkix.culinary.common.enums.RecipeVisibility;
import com.chefkix.culinary.api.RecipeProvider;
import com.chefkix.culinary.api.dto.RecipeSummaryInfo;
import com.chefkix.culinary.features.recipe.controller.PublicRecipeSummaryController;
import org.junit.jupiter.api.Test;
import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Import;
import org.springframework.mock.web.MockServletContext;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.security.oauth2.jwt.JwtDecoder;
import org.springframework.security.web.FilterChainProxy;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;
import org.springframework.web.context.support.AnnotationConfigWebApplicationContext;
import org.springframework.web.servlet.config.annotation.EnableWebMvc;

import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

class RecipePublicSummaryEndpointAuthenticationTest {

    @Test
    void strictPublicLookupIsGuestReadableAtTheAiConfiguredRoute() throws Exception {
        try (AnnotationConfigWebApplicationContext context = new AnnotationConfigWebApplicationContext()) {
            context.setServletContext(new MockServletContext());
            context.register(SecurityTestApplication.class);
            context.refresh();

            var mvc = MockMvcBuilders.webAppContextSetup(context)
                    .addFilters(context.getBean("springSecurityFilterChain", FilterChainProxy.class))
                    .build();
            String id = "0123456789abcdef01234567";

            mvc.perform(get("/api/v1/recipes/public-summary/{id}", id).contextPath("/api/v1"))
                    .andExpect(status().isOk())
                    .andExpect(jsonPath("$.success").value(true))
                    .andExpect(jsonPath("$.data.id").value(id))
                    .andExpect(jsonPath("$.data.recipeStatus").value("PUBLISHED"))
                    .andExpect(jsonPath("$.data.recipeVisibility").value("PUBLIC"));
        }
    }

    @TestConfiguration(proxyBeanMethods = false)
    @EnableWebMvc
    @Import({SecurityConfig.class, PublicRecipeSummaryController.class})
    static class SecurityTestApplication {
        @Bean
        JwtDecoder jwtDecoder() {
            return token -> Jwt.withTokenValue(token)
                    .header("alg", "none")
                    .subject("synthetic-authenticated-test-principal")
                    .build();
        }

        @Bean
        RecipeProvider recipeProvider() {
            RecipeProvider provider = mock(RecipeProvider.class);
            when(provider.getPublicRecipeSummary("0123456789abcdef01234567"))
                    .thenReturn(RecipeSummaryInfo.builder()
                            .id("0123456789abcdef01234567")
                            .title("Pho")
                            .recipeStatus("PUBLISHED")
                            .recipeVisibility("PUBLIC")
                            .build());
            return provider;
        }
    }
}
