package com.chefkix.culinary.features.recipe.entity;

import lombok.Data;
import lombok.NoArgsConstructor;
import lombok.AllArgsConstructor;

@Data
@NoArgsConstructor
@AllArgsConstructor
public class Ingredient {
    private String name;
    private String quantity;
    private String unit;
    private IngredientIdentity identity;

    /** Backward-compatible constructor for existing recipe/test callers. */
    public Ingredient(String name, String quantity, String unit) {
        this.name = name;
        this.quantity = quantity;
        this.unit = unit;
    }
}
