package com.chefkix.culinary.features.recipe.entity;

import lombok.Data;
import lombok.NoArgsConstructor;

/** A recipe creator-authored, step-scoped alternate form and instruction. */
@Data
@NoArgsConstructor
public class StepVariation {
    private String id;
    private String originalForm;
    private String alternativeForm;
    private String instruction;
}
