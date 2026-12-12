package com.chefkix.culinary.features.knowledge.pantry;

import com.chefkix.culinary.common.enums.RecipeStatus;
import com.chefkix.culinary.common.enums.RecipeVisibility;
import com.chefkix.culinary.features.recipe.entity.Step;
import com.chefkix.culinary.features.recipe.repository.RecipeRepository;
import com.chefkix.identity.api.ProfileProvider;
import com.fasterxml.jackson.annotation.JsonInclude;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.io.IOException;
import java.util.List;
import java.util.Locale;
import java.util.Set;
import java.util.regex.Pattern;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.dao.DataAccessException;
import org.springframework.stereotype.Service;

@Service
public class PantrySubstitutionService {
    private static final Set<String> DIETS = Set.of("pork_allowed", "vegetarian", "vegan", "no_pork");
    private final RecipeRepository recipes;
    private final ProfileProvider profiles;
    private final List<Edge> edges;

    record Edge(String ingredient, String candidate, Pattern titleScope, Pattern instructionScope,
                String context, String sourceUrl, boolean makesNonVegetarian, Set<String> supportedDiets) {
        boolean appliesTo(Step step) {
            return titleScope.matcher(exact(step.getTitle())).matches()
                    && instructionScope.matcher(exact(step.getDescription())).matches();
        }
    }

    @JsonInclude(JsonInclude.Include.NON_NULL)
    public record Result(String status, String candidate, String context, String sourceUrl,
                         Boolean changesVegetarian) {
        static Result status(String status) {
            return new Result(status, null, null, null, null);
        }
    }

    @Autowired
    public PantrySubstitutionService(RecipeRepository recipes, ProfileProvider profiles, ObjectMapper mapper)
            throws IOException {
        this(recipes, profiles, readCatalog(mapper));
    }

    PantrySubstitutionService(RecipeRepository recipes, ProfileProvider profiles, List<Edge> edges) {
        this.recipes = recipes;
        this.profiles = profiles;
        this.edges = List.copyOf(edges);
    }

    private static List<Edge> readCatalog(ObjectMapper mapper) throws IOException {
        try (var input = PantrySubstitutionService.class.getResourceAsStream("/knowledge/pantry-edges-v1.json")) {
            if (input == null) throw new IOException("Missing pantry evidence catalog");
            return List.of(mapper.readValue(input, Edge[].class));
        }
    }

    Result lookup(String userId, PantrySubstitutionController.Request request) {
        if (!"unfinished".equals(request.actionState())) return Result.status("no_match");
        if (!DIETS.contains(request.diet())) return Result.status("withheld");

        try {
            var recipe = recipes.findById(request.recipeId()).orElse(null);
            if (recipe == null || recipe.getStatus() != RecipeStatus.PUBLISHED
                    || recipe.getRecipeVisibility() != RecipeVisibility.PUBLIC
                    || recipe.getSteps() == null || recipe.getFullIngredientList() == null) {
                return Result.status("no_match");
            }
            var steps = recipe.getSteps().stream()
                    .filter(s -> s != null && s.getStepNumber() == request.stepNumber()).toList();
            var ingredient = exact(request.ingredient());
            if (steps.size() != 1 || recipe.getFullIngredientList().stream()
                    .noneMatch(i -> i != null && exact(i.getName()).equals(ingredient))) {
                return Result.status("no_match");
            }
            var pantry = request.available().stream().map(PantrySubstitutionService::exact).toList();
            var choices = edges.stream().filter(edge -> exact(edge.ingredient()).equals(ingredient)
                    && edge.appliesTo(steps.getFirst())
                    && pantry.contains(exact(edge.candidate()))).toList();
            if (choices.isEmpty()) return Result.status("no_match");
            var restrictions = profiles.findPantryRestrictions(userId).orElse(null);
            if (restrictions == null) return Result.status("unavailable");
            // This catalog does not establish absence of allergens or cross-contact.
            if (!restrictions.allergies().isEmpty() || !restrictions.allergenFlags().isEmpty()) {
                return Result.status("withheld");
            }
            return choices.stream().filter(edge -> edge.supportedDiets().contains(request.diet())
                            && (!edge.makesNonVegetarian() || "pork_allowed".equals(request.diet()))
                            && restrictions.diets().stream().map(PantrySubstitutionService::dietKey)
                                    .allMatch(edge.supportedDiets()::contains))
                    .findFirst().map(edge -> new Result("matched", edge.candidate(), edge.context(),
                            edge.sourceUrl(), edge.makesNonVegetarian() && recipe.getDietaryTags() != null
                                    && recipe.getDietaryTags().stream().map(PantrySubstitutionService::exact)
                                            .anyMatch("vegetarian"::equals)))
                    .orElseGet(() -> Result.status("withheld"));
        } catch (DataAccessException ex) {
            return Result.status("unavailable");
        }
    }

    private static String exact(String text) {
        return text == null ? "" : text.strip().toLowerCase(Locale.ROOT);
    }

    private static String dietKey(String text) {
        return exact(text).replace(' ', '_').replace('-', '_');
    }
}
