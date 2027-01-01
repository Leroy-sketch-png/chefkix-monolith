package com.chefkix.culinary.features.knowledge.service;

import com.chefkix.culinary.common.enums.RecipeStatus;
import com.chefkix.culinary.common.enums.RecipeVisibility;
import com.chefkix.culinary.features.recipe.entity.*;
import com.chefkix.culinary.features.recipe.repository.RecipeRepository;
import org.junit.jupiter.api.Test;
import java.util.*;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

class IngredientPolicyContextResolverTest {
    @Test void onlyAccessibleSelectedStepMaySupplyPreparationEvidence() {
        Step selected = step(1, "Mix butter with hummus");
        selected.setIngredients(List.of(new Ingredient("butter", "2","g")));
        Recipe r = recipe(List.of(selected,step(2,"Finish with tahini")));
        r.setFullIngredientList(List.of(new Ingredient("hummus (chickpeas, lemon juice)",null,null),
                                       new Ingredient("tahini",null,null)));
        assertEquals(List.of("butter","hummus (chickpeas, lemon juice)"),resolve(r,1).recipeIngredients());
        assertNull(resolve(r,2).recipeIngredients());
        assertNull(resolve(r,3).recipeIngredients());
        r.setRecipeVisibility(RecipeVisibility.PRIVATE);
        assertNull(resolve(r,1).recipeIngredients());
    }
    private Step step(int n,String text) { Step s=new Step();s.setStepNumber(n);s.setDescription(text);return s; }
    private Recipe recipe(List<Step> steps) {
        return Recipe.builder().id("recipe").userId("author").title("Sauce")
            .status(RecipeStatus.PUBLISHED).recipeVisibility(RecipeVisibility.PUBLIC)
            .fullIngredientList(List.of(new Ingredient("butter","115","g"))).steps(steps).build();
    }
    private IngredientPolicyContextResolver resolver(Recipe recipe) {
        var repo=mock(RecipeRepository.class);when(repo.findById("recipe")).thenReturn(Optional.of(recipe));
        return new IngredientPolicyContextResolver(repo);
    }
    private IngredientPolicyContextResolver.Context resolve(Recipe recipe,int number) {
        return resolver(recipe).resolve("recipe",number,"viewer","butter",null,"","client prose","client title");
    }
    @Test void uniqueAuthoredUseCanReceiveTheRecipeTotal() {
        var r=recipe(List.of(step(1,"Chop garlic"),step(2,"Melt butter into the sauce")));
        var c=resolve(r,2);assertEquals("115",c.quantity());assertEquals("g",c.unit());
        assertEquals("recipe_total_unique_step_use",c.status());assertEquals("Melt butter into the sauce",c.step());
    }
    @Test void repeatedIngredientDoesNotGetTheEntireRecipeAmountInEachStep() {
        var c=resolve(recipe(List.of(step(1,"Melt butter"),step(2,"Add butter to the sauce"))),2);
        assertNull(c.quantity());assertEquals("recipe_total_not_allocatable_to_step",c.status());
    }
    @Test void structuredAmountHasAlreadyBeenAllocatedToTheSelectedStep() {
        Step selected=step(2,"Finish the sauce");selected.setIngredients(List.of(new Ingredient("butter","20","g")));
        var c=resolve(recipe(List.of(step(1,"Melt butter"),selected)),2);
        assertEquals("20",c.quantity());assertEquals("authored_step_ingredient",c.status());
    }
    @Test void anEmptyStructuredAmountCannotBeReplacedByTheFullRecipeTotal() {
        Step selected=step(1,"Melt butter");selected.setIngredients(List.of(new Ingredient("butter",null,null)));
        var c=resolve(recipe(List.of(selected)),1);assertNull(c.quantity());
        assertEquals("missing_structured_step_measurement",c.status());
    }
    @Test void textMeasurementCanResolveOneStepOfARepeatedIngredient() {
        var c=resolve(recipe(List.of(step(1,"Melt butter"),step(2,"Add 20 g butter to the sauce"))),2);
        assertEquals("20",c.quantity());assertEquals("g",c.unit());assertEquals("authored_step_text_measurement",c.status());
    }
    @Test void partialOrDividedUseCannotAcquireTheFullTotal() {
        for(String prose:List.of("Add half the butter","Use remaining butter","Thêm một ít butter")) {
            assertNull(resolve(recipe(List.of(step(1,prose))),1).quantity());
        }
    }
    @Test void authoredRecipeMeasurementTakesPriorityOverTheCallerDefault() {
        var c=resolver(recipe(List.of(step(1,"Melt butter")))).resolve("recipe",1,"viewer","butter",30,"g","ignored","ignored");
        assertEquals("115",c.quantity());assertEquals("recipe_total_unique_step_use",c.status());
    }
    @Test void rangeOrSignedMeasureCannotBecomeTheLastNumberOrRecipeTotal() {
        for (String step : List.of("Melt 10–20 g butter", "Add -2 g butter", "Add 1,5 g butter")) {
            assertNull(resolve(recipe(List.of(step(1,step))),1).quantity(),step);
        }
    }
    @Test void missingStructuredFieldsCanUseAnExplicitMeasurementInTheSameStep() {
        Step selected=step(1,"Stir 20 g butter into sauce");selected.setIngredients(List.of(new Ingredient("butter",null,null)));
        var c=resolve(recipe(List.of(selected)),1);
        assertEquals("20",c.quantity());assertEquals("authored_step_text_measurement",c.status());
    }
    @Test void authoredActionCanExplainTheOperationWhenTheDescriptionIsEmpty() {
        Step selected=step(1,"");selected.setAction("Simmer butter in sauce");
        selected.setIngredients(List.of(new Ingredient("butter","20","g")));
        var c=resolve(recipe(List.of(selected)),1);
        assertEquals("Simmer butter in sauce",c.provenance().get("recipeInstruction"));
    }
    @Test void titleAndDescriptionDescribeOneUseAndOtherTitlesPreventAllocatingTheTotal() {
        Step mixing=step(1,"Melted butter, sugar and banana.");
        mixing.setTitle("Mix wet");mixing.setAction("mix wet");
        var c=resolve(recipe(List.of(mixing)),1);
        assertEquals("Mix wet. Melted butter, sugar and banana.",c.step());
        assertEquals("115",c.quantity());
        mixing.setTitle("Mix butter");mixing.setAction("mix butter");
        assertEquals("115",resolve(recipe(List.of(mixing)),1).quantity());
        Step later=step(2,"Set aside.");later.setTitle("Reserve butter");
        assertNull(resolve(recipe(List.of(mixing,later)),1).quantity());
    }
    @Test void unrelatedStepDoesNotSupplyACookingOperation() {
        var c=resolve(recipe(List.of(step(1,"Boil pasta"),step(2,"Melt butter"))),1);
        assertEquals("",c.step());assertNull(c.quantity());assertEquals("unrelated_step",c.status());
    }
    @Test void privateRecipeContextCannotBeReadByAnotherViewer() {
        var r=recipe(List.of(step(1,"SECRET butter step")));r.setRecipeVisibility(RecipeVisibility.PRIVATE);
        var c=resolve(r,1);assertNull(c.quantity());assertEquals("client prose",c.step());assertEquals("client title",c.title());
    }
    @Test void ownerCanReadTheirPrivateRecipeContext() {
        var r=recipe(List.of(step(1,"Melt butter")));r.setRecipeVisibility(RecipeVisibility.PRIVATE);
        var c=resolver(r).resolve("recipe",1,"author","butter",null,"","","");
        assertEquals("115",c.quantity());
    }
    @Test void missingOrDuplicateStepNumbersDoNotInheritAnActiveStep() {
        var r=recipe(List.of(step(1,"Melt butter"),step(1,"Add butter")));
        assertNull(resolve(r,1).quantity());assertNull(resolve(r,2).quantity());
    }
    @Test void aStructuredUseInAnotherStepPreventsTotalAllocation() {
        Step other=step(1,"Prepare the base");other.setIngredients(List.of(new Ingredient("butter","20","g")));
        var c=resolve(recipe(List.of(other,step(2,"Melt butter"))),2);
        assertNull(c.quantity());
    }
    @Test void oilAliasRequiresOneAuthoredOilAndOnlyOneUse() {
        var r=recipe(List.of(step(1,"Blend chilies, oregano, oil.")));
        var olive=new Ingredient("Olive oil","100","ml");
        r.setFullIngredientList(List.of(olive));
        var service=resolver(r);
        assertEquals("100",service.resolve("recipe",1,"viewer","Olive oil",null,"","","").quantity());
        r.setFullIngredientList(List.of(olive,new Ingredient("Sesame oil","1","tbsp")));
        assertNull(service.resolve("recipe",1,"viewer","Olive oil",null,"","","").quantity());
        r.setFullIngredientList(List.of(olive));
        r.setSteps(List.of(step(1,"Blend chilies, oregano, oil."),step(2,"Brush with oil.")));
        assertNull(service.resolve("recipe",1,"viewer","Olive oil",null,"","","").quantity());
    }
    @Test void onlyTheFriedGarnishIsSplit() {
        var r=recipe(List.of(step(1,"Thinly sliced garlic in oil until crispy. Remove half for topping."),
            step(2,"Toss in garlic oil.")));
        r.setFullIngredientList(List.of(new Ingredient("Garlic","8","cloves")));
        var service=resolver(r);
        assertEquals("8",service.resolve("recipe",1,"viewer","Garlic",null,"","","").quantity());
        r.setSteps(List.of(step(1,"Fry half the garlic until crispy. Remove half for topping.")));
        assertNull(service.resolve("recipe",1,"viewer","Garlic",null,"","","").quantity());
    }
}
