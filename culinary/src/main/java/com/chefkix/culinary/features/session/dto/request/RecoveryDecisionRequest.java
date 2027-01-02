package com.chefkix.culinary.features.session.dto.request;

import lombok.Data;
import java.util.List;

@Data
public class RecoveryDecisionRequest {
    private String operationId;
    private String recipeRevision;
    private String profileRevision;
    private Integer currentStep;
    private String intent;
    private List<Integer> supplyIndexes;
    private List<String> supplyQualifiers;
    private Long expectedDecisionRevision;
}
