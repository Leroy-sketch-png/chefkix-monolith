package com.chefkix.culinary.features.knowledge.pantry;

import static org.mockito.Mockito.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

import com.chefkix.culinary.common.enums.RecipeStatus;
import com.chefkix.culinary.common.enums.RecipeVisibility;
import com.chefkix.culinary.features.recipe.entity.Ingredient;
import com.chefkix.culinary.features.recipe.entity.Recipe;
import com.chefkix.culinary.features.recipe.entity.Step;
import com.chefkix.culinary.features.recipe.repository.RecipeRepository;
import com.chefkix.identity.api.ProfileProvider;
import com.chefkix.identity.api.ProfileProvider.PantryRestrictions;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import java.util.regex.Pattern;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.dao.DataAccessResourceFailureException;
import org.springframework.http.MediaType;
import org.springframework.security.authentication.TestingAuthenticationToken;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.ResultActions;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;

class PantrySubstitutionControllerTest {
    private final RecipeRepository recipes = mock(RecipeRepository.class);
    private final ProfileProvider profiles = mock(ProfileProvider.class);
    private final ObjectMapper mapper = new ObjectMapper();
    private MockMvc mvc;

    @BeforeEach
    void setUp() throws Exception {
        mvc = http(new PantrySubstitutionService(recipes, profiles, mapper));
        recipe("Oil", "Thinly sliced garlic in oil on medium heat until golden and crispy. Remove half for topping.");
        saved(List.of(), List.of(), List.of());
    }

    @Test
    void exactPantryAndUnfinishedStepGetAttributedEvidence() throws Exception {
        request(true, "Oil", "Lard", "pork_allowed", "unfinished", 1)
                .andExpect(status().isOk()).andExpect(jsonPath("$.data.status").value("matched"))
                .andExpect(jsonPath("$.data.candidate").value("Lard"))
                .andExpect(jsonPath("$.data.changesVegetarian").value(true))
                .andExpect(jsonPath("$.data.sourceUrl").value("https://findmerecipe.com/recipe/sinangag/"));
    }

    @Test
    void noContextTransplantOrRawFatAlias() throws Exception {
        denied("Oil", "pig fat", "pork_allowed", "unfinished", 1, "no_match");
        denied("Oil", "raw pork fat", "pork_allowed", "unfinished", 1, "no_match");
        denied("Oil", "Lard", "pork_allowed", "unfinished", 2, "no_match");
        denied("Oil", "Lard", "pork_allowed", "fully_added", 1, "no_match");
        denied("Lard", "Oil", "pork_allowed", "unfinished", 1, "no_match");
        recipe("Oil", "Thinly sliced garlic in oil on low heat.");
        denied("Oil", "Lard", "pork_allowed", "unfinished", 1, "no_match");
        recipe("Oil", "Do not fry garlic in oil over medium heat until golden.");
        denied("Oil", "Lard", "pork_allowed", "unfinished", 1, "no_match");
        recipe("Oil", "Fry garlic in oil over medium heat until golden. Instead serve the garlic raw.");
        denied("Oil", "Lard", "pork_allowed", "unfinished", 1, "no_match");
        recipe("Oil", "Use golden fried garlic for topping.");
        denied("Oil", "Lard", "pork_allowed", "unfinished", 1, "no_match");
        verifyNoInteractions(profiles);
    }

    @Test
    void differentDishWithSameTechniqueGetsEvidenceWithoutVegetarianHistoryClaim() throws Exception {
        recipe("Oil", "Toast minced garlic in oil over medium heat until golden.",
                "another dish", "Toast the garlic", List.of());
        request(true, "Oil", "Lard", "pork_allowed", "unfinished", 1)
                .andExpect(status().isOk()).andExpect(jsonPath("$.data.candidate").value("Lard"))
                .andExpect(jsonPath("$.data.changesVegetarian").value(false));
    }

    @Test
    void savedConstraintsOverrideExplicitRequest() throws Exception {
        for (String diet : List.of("vegetarian", "vegan", "no_pork", "unknown")) {
            denied("Oil", "Lard", diet, "unfinished", 1, "withheld");
        }
        for (String diet : List.of("vegetarian", "vegan", "No Pork", "unknown")) {
            saved(List.of(diet), List.of(), List.of());
            denied("Oil", "Lard", "pork_allowed", "unfinished", 1, "withheld");
        }
        saved(List.of(), List.of("milk"), List.of());
        denied("Oil", "Lard", "pork_allowed", "unfinished", 1, "withheld");
        saved(List.of(), List.of(), List.of("milk"));
        denied("Oil", "Lard", "pork_allowed", "unfinished", 1, "withheld");
    }

    @Test
    void missingAndFailedProfilesFailClosed() throws Exception {
        when(profiles.findPantryRestrictions("cook")).thenReturn(Optional.empty());
        denied("Oil", "Lard", "pork_allowed", "unfinished", 1, "unavailable");
        when(profiles.findPantryRestrictions("cook")).thenThrow(new DataAccessResourceFailureException("test"));
        denied("Oil", "Lard", "pork_allowed", "unfinished", 1, "unavailable");
    }

    @Test
    void guestGetsNoMatchDataAndTriggersNoLookup() throws Exception {
        request(false, "Oil", "Lard", "pork_allowed", "unfinished", 1)
                .andExpect(status().isUnauthorized()).andExpect(jsonPath("$.data").doesNotExist());
        verifyNoInteractions(recipes, profiles);
    }

    @Test
    void secondDirectionAndTechniqueAreDataDriven() throws Exception {
        // Independent synthetic catalog control, never shipped.
        mvc = http(new PantrySubstitutionService(recipes, profiles, List.of(new PantrySubstitutionService.Edge(
                "Honey", "Maple syrup", Pattern.compile("sweeten oats"), Pattern.compile("sweeten the oats to taste\\."),
                "Test recipe fixture",
                "https://example.test/oats", false, Set.of("vegetarian")))));
        recipe("Honey", "Sweeten the oats to taste.", "Oats", "Sweeten oats", List.of("vegetarian"));
        saved(List.of("vegetarian"), List.of(), List.of());
        request(true, "Honey", "Maple syrup", "vegetarian", "unfinished", 1)
                .andExpect(status().isOk()).andExpect(jsonPath("$.data.status").value("matched"))
                .andExpect(jsonPath("$.data.candidate").value("Maple syrup"));
    }

    private MockMvc http(PantrySubstitutionService service) {
        return MockMvcBuilders.standaloneSetup(new PantrySubstitutionController(service)).build();
    }

    private void saved(List<String> diets, List<String> allergies, List<String> flags) {
        when(profiles.findPantryRestrictions("cook"))
                .thenReturn(Optional.of(new PantryRestrictions(diets, allergies, flags)));
    }

    private void recipe(String ingredient, String description) {
        recipe(ingredient, description, "Garlic Fried Rice", "Fry garlic", List.of("vegetarian"));
    }

    private void recipe(String ingredient, String description, String title, String stepTitle, List<String> diets) {
        var item = new Ingredient();
        item.setName(ingredient);
        var active = new Step();
        active.setStepNumber(1);
        active.setTitle(stepTitle);
        active.setDescription(description);
        var later = new Step();
        later.setStepNumber(2);
        later.setDescription("Serve.");
        when(recipes.findById("dish")).thenReturn(Optional.of(Recipe.builder()
                .title(title).dietaryTags(diets).status(RecipeStatus.PUBLISHED).recipeVisibility(RecipeVisibility.PUBLIC)
                .fullIngredientList(List.of(item)).steps(List.of(active, later)).build()));
    }

    private ResultActions request(boolean auth, String ingredient, String candidate, String diet, String action, int step)
            throws Exception {
        var request = post("/knowledge/substitutions/pantry").contentType(MediaType.APPLICATION_JSON)
                .content(mapper.writeValueAsBytes(Map.of("recipeId", "dish", "stepNumber", step, "ingredient",
                        ingredient, "available", List.of(candidate), "diet", diet, "actionState", action)));
        if (auth) request.principal(new TestingAuthenticationToken("cook", null, "ROLE_USER"));
        return mvc.perform(request);
    }

    private void denied(String ingredient, String candidate, String diet, String action, int step, String reason)
            throws Exception {
        request(true, ingredient, candidate, diet, action, step).andExpect(status().isOk())
                .andExpect(jsonPath("$.data.status").value(reason))
                .andExpect(jsonPath("$.data.candidate").doesNotExist())
                .andExpect(jsonPath("$.data.sourceUrl").doesNotExist());
    }
}
