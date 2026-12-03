package com.chefkix.culinary.features.recipe.mapper;

import static org.assertj.core.api.Assertions.assertThat;

import com.chefkix.culinary.features.recipe.dto.request.StepRequest;
import com.chefkix.culinary.features.recipe.dto.request.StepVariationRequest;
import com.chefkix.culinary.features.recipe.dto.response.StepResponse;
import com.chefkix.culinary.features.recipe.entity.Step;
import org.junit.jupiter.api.Test;
import org.springframework.test.util.ReflectionTestUtils;

class StepVariationMappingTest {

    @Test
    void mapsCreatorVariationThroughRecipeStepRequestAndResponse() {
        StepMapperImpl mapper = new StepMapperImpl();
        ReflectionTestUtils.setField(mapper, "stepVariationMapper", new StepVariationMapperImpl());
        StepVariationRequest variation = StepVariationRequest.builder()
                .id("shiitake-form-1")
                .originalForm("nấm hương tươi")
                .alternativeForm("nấm hương khô")
                .instruction("Ngâm theo hướng dẫn trên bao bì, để ráo rồi thái lát.")
                .build();
        StepRequest request = StepRequest.builder()
                .stepNumber(1)
                .description("Thái lát nấm hương tươi.")
                .variations(java.util.List.of(variation))
                .build();

        Step persistedShape = mapper.toStep(request);
        StepResponse response = mapper.toStepResponse(persistedShape);

        assertThat(response.getDescription()).isEqualTo("Thái lát nấm hương tươi.");
        assertThat(response.getVariations())
                .singleElement()
                .satisfies(mapped -> {
                    assertThat(mapped.getId()).isEqualTo("shiitake-form-1");
                    assertThat(mapped.getOriginalForm()).isEqualTo("nấm hương tươi");
                    assertThat(mapped.getAlternativeForm()).isEqualTo("nấm hương khô");
                    assertThat(mapped.getInstruction())
                            .isEqualTo("Ngâm theo hướng dẫn trên bao bì, để ráo rồi thái lát.");
                });
    }
}
