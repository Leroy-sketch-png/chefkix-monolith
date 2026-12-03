package com.chefkix.culinary.features.recipe.dto.request;

import jakarta.validation.constraints.Size;
import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class StepVariationRequest {
    @Size(max = 64)
    private String id;

    @Size(max = 160)
    private String originalForm;

    @Size(max = 160)
    private String alternativeForm;

    @Size(max = 3000)
    private String instruction;
}
