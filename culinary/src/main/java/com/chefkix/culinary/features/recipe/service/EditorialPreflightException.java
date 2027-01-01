package com.chefkix.culinary.features.recipe.service;

import com.chefkix.shared.exception.AppException;
import com.chefkix.shared.exception.ErrorCode;

/** Bounded operator diagnostics. Never contains recipe text, IDs of users or service errors. */
public final class EditorialPreflightException extends AppException {
    public enum Gate { CATALOG, CONTENT_CONFLICT, TITLE_COLLISION, SOURCE_COLLISION, STATUS_CONFLICT, VALIDATION }

    private final Gate gate;
    private final String sourceKey;
    private final ErrorCode code;

    EditorialPreflightException(Gate gate, String sourceKey, ErrorCode code) {
        super(code);
        this.gate = gate;
        this.sourceKey = sourceKey != null && sourceKey.matches("[a-z0-9-]{1,64}") ? sourceKey : "catalog";
        this.code = code;
    }

    public String diagnostic() { return gate + "/" + sourceKey + "/" + code.name(); }
}
