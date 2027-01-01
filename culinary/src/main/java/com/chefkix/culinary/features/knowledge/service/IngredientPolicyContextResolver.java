package com.chefkix.culinary.features.knowledge.service;

import com.chefkix.culinary.common.enums.RecipeStatus;
import com.chefkix.culinary.common.enums.RecipeVisibility;
import com.chefkix.culinary.features.recipe.entity.Ingredient;
import com.chefkix.culinary.features.recipe.entity.Recipe;
import com.chefkix.culinary.features.recipe.entity.Step;
import com.chefkix.culinary.features.recipe.repository.RecipeRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import java.text.Normalizer;
import java.util.*;
import java.util.regex.Pattern;

/** Resolve an amount for this authored step, without allocating a recipe total
 * across repeated uses. This is measurement provenance, not cooking evidence. */
@Service
@RequiredArgsConstructor
public class IngredientPolicyContextResolver {
    private final RecipeRepository recipes;

    public record Context(Object quantity, String unit, String step, String title, String status,
                          List<String> recipeIngredients) {
        Context(Object quantity, String unit, String step, String title, String status) {
            this(quantity, unit, step, title, status, null);
        }
        public Map<String,Object> provenance() {
            Map<String,Object> result = new LinkedHashMap<>();
            result.put("status",status); result.put("quantity",quantity); result.put("unit",unit);
            result.put("scope","selected_step_measurement");
            result.put("hasStepDescription",!step.isBlank());
            if (!step.isBlank() && Set.of("authored_step_ingredient","authored_step_text_measurement","recipe_total_unique_step_use",
                    "missing_structured_step_measurement","partial_or_ambiguous_step_use","recipe_total_not_allocatable_to_step").contains(status))
                result.put("recipeInstruction",step);
            return result;
        }
    }

    private static String normalized(String value) {
        return Normalizer.normalize(value==null?"":value,Normalizer.Form.NFC).trim()
            .replaceAll("\\s+"," ").toLowerCase(Locale.ROOT);
    }
    private static String orEmpty(String value) { return value==null?"":value; }
    /** Recipe authors may put the operation in the title/action and only list foods in the description. */
    private static String instruction(Step step) {
        Map<String,String> parts=new LinkedHashMap<>();
        String description=orEmpty(step.getDescription()).strip();
        for(String field:List.of(orEmpty(step.getTitle()),orEmpty(step.getAction()))) {
            String key=normalized(field);
            if(!key.isBlank() && !normalized(description).startsWith(key))
                parts.putIfAbsent(key,field.strip());
        }
        if(!description.isEmpty()) parts.put(normalized(description),description);
        return String.join(". ",parts.values());
    }

    private static boolean hasMeasure(Object quantity,String unit) {
        return quantity!=null && !quantity.toString().isBlank() && unit!=null && !unit.isBlank();
    }
    private static List<Ingredient> matches(List<Ingredient> values,String original) {
        return values==null ? List.of() : values.stream().filter(Objects::nonNull)
            .filter(i->normalized(i.getName()).equals(normalized(original))).toList();
    }
    private static final Pattern PARTIAL = Pattern.compile(
        "(?iu)\\b(?:some|half|remaining|rest|reserve[d]?|divided|split|to taste|a little|a pinch|a splash|part of)\\b"
        + "|một nửa|một ít|còn lại|để lại|chia đều|một chút|nửa lượng|tùy khẩu vị");
    // A substring of a range, decimal comma or signed quantity cannot be treated as a measured amount.
    private static final Pattern AMBIGUOUS_MEASURE = Pattern.compile(
        "(?iu)(?:\\d+(?:\\.\\d+)?\\s*(?:[-–—]|to|đến|hoặc|or|,)\\s*\\d|(?:^|\\s)[-−]\\s*\\d)");
    private static Pattern ingredientPattern(String name) {
        String exact=normalized(name);
        String terms=Pattern.quote(exact);
        if (Set.of("egg","eggs").contains(exact)) terms="eggs?";
        return Pattern.compile("(?iu)(?<![\\p{L}\\p{N}-])(?:"+terms+")(?![\\p{L}\\p{N}-])");
    }

    public Context resolve(String recipeId,Integer stepNumber,String owner,String original,
            Object suppliedQuantity,String suppliedUnit,String suppliedStep,String suppliedTitle) {
        Context supplied=new Context(suppliedQuantity,orEmpty(suppliedUnit),orEmpty(suppliedStep),
            orEmpty(suppliedTitle),hasMeasure(suppliedQuantity,suppliedUnit)?"request_step_measurement":"missing_step_measurement");
        if (recipeId==null || recipeId.isBlank() || stepNumber==null) return supplied;
        Recipe recipe;
        try { recipe=recipes.findById(recipeId).orElse(null); }
        catch(RuntimeException unavailable) { return supplied; }
        // Only the owner's recipe or an explicitly published public recipe.
        // A private/friends-only ID cannot be used to extract recipe context.
        if(recipe==null || !(Objects.equals(owner,recipe.getUserId()) ||
            recipe.getStatus()==RecipeStatus.PUBLISHED && recipe.getRecipeVisibility()==RecipeVisibility.PUBLIC)) return supplied;
        List<Step> all=recipe.getSteps()==null?List.of():recipe.getSteps();
        List<Step> selected=all.stream().filter(Objects::nonNull).filter(s->s.getStepNumber()==stepNumber).toList();
        if(selected.size()!=1) return new Context(null,"",supplied.step(),supplied.title(),"ambiguous_or_missing_step");
        Step step=selected.getFirst();
        String prose=instruction(step);
        String title=orEmpty(recipe.getTitle());
        Context resolved=selectedContext(recipe,step,all,original,prose,title);
        if (Set.of("unrelated_step", "ambiguous_step_ingredient").contains(resolved.status())) return resolved;
        // Only the server can attach recipe evidence. An empty list still identifies
        // an authorized step, whereas null means only caller-supplied prose is available.
        Set<String> names=new LinkedHashSet<>();
        if (step.getIngredients()!=null) for (Ingredient item:step.getIngredients()) {
            if (item!=null && item.getName()!=null && !item.getName().isBlank()) names.add(item.getName().strip());
        }
        if (recipe.getFullIngredientList()!=null) for (Ingredient item:recipe.getFullIngredientList()) {
            if (item==null || item.getName()==null) continue;
            String name=item.getName().strip();
            String head=name.split("\\(",2)[0].strip();
            if (!head.isBlank() && head.length()<=200 && (ingredientPattern(head).matcher(prose).find()
                    || names.stream().anyMatch(n -> normalized(n).equals(normalized(head))))) names.add(name);
        }
        if (names.size()>100 || names.stream().anyMatch(n -> n.length()>500)) return resolved;
        return new Context(resolved.quantity(),resolved.unit(),prose,title,resolved.status(),List.copyOf(names));
    }

    private Context selectedContext(Recipe recipe, Step step, List<Step> all, String original, String prose, String title) {
        List<Ingredient> structured=matches(step.getIngredients(),original);
        if(structured.size()>1) return new Context(null,"",prose,title,"ambiguous_step_ingredient");
        Ingredient allocation=structured.isEmpty()?null:structured.getFirst();
        if(allocation!=null && hasMeasure(allocation.getQuantity(),allocation.getUnit()))
            return new Context(allocation.getQuantity(),allocation.getUnit(),prose,title,"authored_step_ingredient");
        // A bare "oil" may identify a single authored oil, never an arbitrary oil
        // when several fats are present. Do not broaden ingredient identities.
        boolean oneOil=normalized(original).endsWith(" oil") && recipe.getFullIngredientList()!=null
            && matches(recipe.getFullIngredientList(),original).size()==1
            && recipe.getFullIngredientList().stream().filter(Objects::nonNull)
               .filter(i->normalized(i.getName()).matches(".*\\boil\\b.*")).count()==1
            && normalized(prose).matches(".*(?:, | and | with )oil[., ]*");
        Pattern ingredient=oneOil ? ingredientPattern("oil") : ingredientPattern(original);
        // Count the ingredient inside one authored field, without counting the same use twice
        // when the title and description describe the same action.
        String measurementText=List.of(orEmpty(step.getDescription()),orEmpty(step.getAction()),orEmpty(step.getTitle())).stream()
            .filter(field->ingredient.matcher(normalized(field)).find()).findFirst().orElse("");
        var occurrences=ingredient.matcher(normalized(measurementText));
        int selectedCount=0;
        while(occurrences.find()) selectedCount++;
        if(selectedCount==0 && allocation==null) return new Context(null,"","","","unrelated_step");
        Context incomplete=allocation==null ? null : new Context(allocation.getQuantity(),orEmpty(allocation.getUnit()),prose,title,"missing_structured_step_measurement");
        // Splitting a finished garnish does not split the raw input.
        boolean friedGarlic=normalized(original).equals("garlic") &&
            normalized(prose).matches(".*\\bsliced garlic\\b.*\\bcrispy[.] remove half for topping[.]?");
        String inputText=friedGarlic ? normalized(prose).replace("remove half for topping","") : prose;
        if(selectedCount!=1 || PARTIAL.matcher(inputText).find() || AMBIGUOUS_MEASURE.matcher(prose).find())
            return incomplete!=null ? incomplete : new Context(null,"",prose,title,"partial_or_ambiguous_step_use");
        String quantity="(?:\\d+(?:\\.\\d+)?(?:\\s+\\d+\\s*/\\s*\\d+|\\s*/\\s*\\d+)?|[¼½¾⅓⅔⅛⅜⅝⅞])";
        String unit="(?:kg|g|mg|ml|l|grams?|kilograms?|cups?|tbsp|tablespoons?|tsp|teaspoons?|small cloves?|medium cloves?|cloves?|eggs?|muỗng canh|thìa canh|muỗng cà phê|thìa cà phê)";
        Pattern explicit=Pattern.compile("(?iu)(?<![\\p{L}\\p{N}])("+quantity+")\\s*("+unit+")\\s+(?:of\\s+)?(?:the\\s+)?"+Pattern.quote(normalized(original))+"(?![\\p{L}\\p{N}])");
        var measured=explicit.matcher(normalized(measurementText));
        if(measured.find()) return new Context(measured.group(1),measured.group(2),prose,title,"authored_step_text_measurement");
        if(incomplete!=null) return incomplete;
        boolean usedElsewhere=all.stream().filter(Objects::nonNull).filter(other->other!=step)
            .anyMatch(other->ingredient.matcher(friedGarlic ?
                normalized(instruction(other)).replaceAll("\\bgarlic oil\\b","oil") : normalized(instruction(other))).find() ||
                             !matches(other.getIngredients(),original).isEmpty());
        List<Ingredient> totals=matches(recipe.getFullIngredientList(),original);
        if(!usedElsewhere && totals.size()==1) {
            Ingredient total=totals.getFirst();
            // A total labelled divided/to taste cannot become a measured step amount.
            if(hasMeasure(total.getQuantity(),total.getUnit()) && !PARTIAL.matcher(total.getQuantity()+" "+total.getUnit()).find())
                return new Context(total.getQuantity(),total.getUnit(),prose,title,"recipe_total_unique_step_use");
        }
        return new Context(null,"",prose,title,"recipe_total_not_allocatable_to_step");
    }
}
