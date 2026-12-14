package com.chefkix.config;

import com.chefkix.culinary.api.RecipeProvider;
import com.chefkix.culinary.common.enums.RecipeStatus;
import com.chefkix.culinary.common.enums.RecipeVisibility;
import com.chefkix.culinary.features.recipe.controller.PublicRecipeSummaryController;
import com.chefkix.culinary.features.recipe.entity.Recipe;
import com.chefkix.culinary.features.recipe.repository.RecipeRepository;
import com.chefkix.culinary.features.recipe.repository.custom.RecipeRepositoryImpl;
import com.chefkix.culinary.provider.RecipeProviderImpl;
import com.chefkix.shared.exception.GlobalExceptionHandler;
import com.mongodb.client.MongoClients;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfSystemProperty;
import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.context.annotation.Import;
import org.springframework.data.mongodb.core.MongoTemplate;
import org.springframework.data.repository.core.support.RepositoryComposition.RepositoryFragments;
import org.springframework.data.mongodb.repository.support.MongoRepositoryFactory;
import org.springframework.mock.web.MockServletContext;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.security.oauth2.jwt.JwtDecoder;
import org.springframework.security.web.FilterChainProxy;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;
import org.springframework.web.context.support.AnnotationConfigWebApplicationContext;
import org.springframework.web.servlet.config.annotation.EnableWebMvc;

import java.util.UUID;

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

/** Opt-in integration test against an explicitly supplied disposable loopback MongoDB. */
@EnabledIfSystemProperty(named = "publicRecipeSummaryTestMongoPort", matches = "[0-9]{4,5}")
class RecipePublicSummaryMongoHttpTest {
    private static final String ROUTE = "/api/v1/recipes/public-summary/{id}";

    @Test
    void mongoRepositoryAndSpringHttpExposeOnlyCurrentPublishedPublicSummaries() throws Exception {
        int port = Integer.parseInt(System.getProperty("publicRecipeSummaryTestMongoPort"));
        if (port <= 1024 || port == 27017 || port > 65535) {
            throw new IllegalArgumentException("Use a nondefault disposable loopback Mongo port");
        }

        String database = "ck_public_summary_" + UUID.randomUUID().toString().replace("-", "");
        try (var mongo = MongoClients.create(
                     "mongodb://127.0.0.1:" + port + "/?serverSelectionTimeoutMS=3000");
             var context = new AnnotationConfigWebApplicationContext()) {
            try {
                var template = new MongoTemplate(mongo, database);
                RecipeRepository recipes = new MongoRepositoryFactory(template)
                        .getRepository(RecipeRepository.class,
                                RepositoryFragments.just(new RecipeRepositoryImpl(template)));
                RecipeProvider provider = new RecipeProviderImpl(
                        null, recipes, null, null, null, null, null, null, null, null, null, null, null);

                context.setServletContext(new MockServletContext());
                context.register(WebConfiguration.class);
                context.addBeanFactoryPostProcessor(factory -> factory.registerSingleton("recipeProvider", provider));
                context.refresh();
                var mvc = MockMvcBuilders.webAppContextSetup(context)
                        .addFilters(context.getBean("springSecurityFilterChain", FilterChainProxy.class))
                        .build();

                String publishedPublicId = "000000000000000000000001";
                Recipe publishedPublic = recipes.save(
                        recipe(publishedPublicId, RecipeStatus.PUBLISHED, RecipeVisibility.PUBLIC));
                mvc.perform(get(ROUTE, publishedPublicId).contextPath("/api/v1"))
                        .andExpect(status().isOk())
                        .andExpect(jsonPath("$.success").value(true))
                        .andExpect(jsonPath("$.data.id").value(publishedPublicId))
                        .andExpect(jsonPath("$.data.title").value("Public fixture"))
                        .andExpect(jsonPath("$.data.recipeStatus").value("PUBLISHED"))
                        .andExpect(jsonPath("$.data.recipeVisibility").value("PUBLIC"))
                        .andExpect(jsonPath("$.data.authorId").doesNotExist())
                        .andExpect(jsonPath("$.data.coverImageUrl").doesNotExist())
                        .andExpect(jsonPath("$.data.description").doesNotExist())
                        .andExpect(jsonPath("$.data.steps").doesNotExist());

                assertNotFound(mvc, recipes, recipe(
                        "000000000000000000000002", RecipeStatus.PUBLISHED, RecipeVisibility.PRIVATE));
                assertNotFound(mvc, recipes, recipe(
                        "000000000000000000000003", RecipeStatus.DRAFT, RecipeVisibility.PUBLIC));
                assertNotFound(mvc, recipes, recipe(
                        "000000000000000000000004", null, RecipeVisibility.PUBLIC));
                assertNotFound(mvc, recipes, recipe(
                        "000000000000000000000005", RecipeStatus.PUBLISHED, null));

                publishedPublic.setRecipeVisibility(RecipeVisibility.PRIVATE);
                recipes.save(publishedPublic);
                mvc.perform(get(ROUTE, publishedPublicId).contextPath("/api/v1"))
                        .andExpect(status().isNotFound())
                        .andExpect(jsonPath("$.success").value(false))
                        .andExpect(jsonPath("$.data").doesNotExist());
            } finally {
                mongo.getDatabase(database).drop();
            }
        }
    }

    private static void assertNotFound(
            org.springframework.test.web.servlet.MockMvc mvc,
            RecipeRepository recipes,
            Recipe recipe) throws Exception {
        recipes.save(recipe);
        mvc.perform(get(ROUTE, recipe.getId()).contextPath("/api/v1"))
                .andExpect(status().isNotFound())
                .andExpect(jsonPath("$.success").value(false))
                .andExpect(jsonPath("$.data").doesNotExist());
    }

    private static Recipe recipe(String id, RecipeStatus status, RecipeVisibility visibility) {
        return Recipe.builder()
                .id(id)
                .userId("fixture-owner")
                .title("Public fixture")
                .description("This field must not be returned")
                .status(status)
                .recipeVisibility(visibility)
                .build();
    }

    @TestConfiguration(proxyBeanMethods = false)
    @EnableWebMvc
    @Import({SecurityConfig.class, PublicRecipeSummaryController.class, GlobalExceptionHandler.class})
    static class WebConfiguration {
        @org.springframework.context.annotation.Bean
        JwtDecoder jwtDecoder() {
            return token -> Jwt.withTokenValue(token)
                    .header("alg", "none")
                    .subject("synthetic-test-principal")
                    .build();
        }
    }
}
