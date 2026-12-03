package com.chefkix.culinary.features.recipe.mapper;

import com.chefkix.culinary.features.recipe.dto.request.StepVariationRequest;
import com.chefkix.culinary.features.recipe.dto.response.StepVariationResponse;
import com.chefkix.culinary.features.recipe.entity.StepVariation;
import org.mapstruct.Mapper;

@Mapper(componentModel = "spring")
public interface StepVariationMapper {
    StepVariation toStepVariation(StepVariationRequest request);
    StepVariationResponse toStepVariationResponse(StepVariation variation);
}
