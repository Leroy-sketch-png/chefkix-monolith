package com.chefkix.culinary.features.knowledge.entity;

import lombok.*;
import lombok.experimental.FieldDefaults;
import org.springframework.data.annotation.CreatedDate;
import org.springframework.data.annotation.Id;
import org.springframework.data.annotation.LastModifiedDate;
import org.springframework.data.mongodb.core.index.Indexed;
import org.springframework.data.mongodb.core.index.TextIndexed;
import org.springframework.data.mongodb.core.mapping.Document;

import java.time.Instant;
import java.util.List;

/**
 */
@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
@FieldDefaults(level = AccessLevel.PRIVATE)
@Document(collection = "kg_ingredients")
public class KnowledgeIngredient {
    @Id
    String id;

    // Stable catalog binding. The status distinguishes provisional allocations
    // from reviewed identities; neither field asserts a source-food mapping.
    String ckiId;
    String ckiStatus;
    String identityKind;
    String baseIngredientCkiId;
    String ingredientForm;

    @Indexed(unique = true)
    String canonicalName;

    @TextIndexed(weight = 10)
    String name;

    List<String> aliases;

    @Indexed
String category;

List<String> commonUnits;

List<String> allergenFlags;

    List<Substitution> substitutions;

    @Builder.Default
    Boolean isCommon = true;

    @CreatedDate
    Instant createdAt;

    @LastModifiedDate
    Instant updatedAt;

    @Data
    @Builder(toBuilder = true)
    @NoArgsConstructor
    @AllArgsConstructor
    public static class Substitution {
        String alternative;
        String alternativeCkiId;
        String alternativeCkiStatus;
String context;
Double ratio;
        List<CulinaryUse> culinaryUses;
        TechniqueEvidence techniqueEvidence;
        String memberCatalogVersion;
    }

    /** A source example tied to one exact saved substitution relation and cooking job. */
    @Data
    @Builder
    @NoArgsConstructor
    @AllArgsConstructor
    @FieldDefaults(level = AccessLevel.PRIVATE)
    public static class TechniqueEvidence {
        String sourceIngredientCanonicalName;
        String alternativeCanonicalName;
        TechniqueJob job;
        EvidenceKind kind;
        String sourceTitle;
        String sourceUrl;
        String sourceLocation;
        String sourceExample;
        String sourceExampleVi;
        String limitations;
        String limitationsVi;
    }

    public enum TechniqueJob {
        AROMATICS_BEFORE_TOMATO
    }

    public enum EvidenceKind {
        SOURCE_EXAMPLE
    }

    /** Explicitly tagged contexts only; missing tags remain unclassified. */
    public enum CulinaryUse {
        BAKING,
        SAUTEING,
        ROASTING
    }
}
