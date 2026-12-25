package com.chefkix.culinary.features.session.dto.request;

import lombok.Data;

@Data
public class RecoveryUndoRequest {
    private String operationId;
    private Long expectedDecisionRevision;
}
