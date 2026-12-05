package com.chefkix.culinary.features.knowledge.service;

import com.chefkix.culinary.features.knowledge.entity.KnowledgeIngredient;

import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.ArrayList;
import java.util.HexFormat;
import java.util.List;

/**
 * Versioned, read-only provenance projection for one reviewed public relation.
 * It never writes the stored ingredient or substitution record.
 */
final class KnowledgeIngredientTechniqueEvidenceOverlay {

    private static final String OVERLAY_VERSION = "technique-evidence-overlay:v1";
    private static final String SOURCE_CANONICAL_NAME = "butter";
    private static final String EXPECTED_RELATION_FINGERPRINT =
            "sha256:cf5d63491ca60a875ed12a491431fd0c64d45a1aadaf20b08dea28dfbd974540";

    private KnowledgeIngredientTechniqueEvidenceOverlay() {}

    static List<KnowledgeIngredient.Substitution> projectReviewedButterGheeExample(
            KnowledgeIngredient source,
            List<KnowledgeIngredient.Substitution> relations) {
        if (source == null
                || !SOURCE_CANONICAL_NAME.equals(source.getCanonicalName())
                || relations == null) {
            return relations;
        }

        int matchingNames = 0;
        int exactIndex = -1;
        for (int i = 0; i < relations.size(); i++) {
            KnowledgeIngredient.Substitution relation = relations.get(i);
            if (relation != null
                    && relation.getAlternative() != null
                    && "ghee".equalsIgnoreCase(relation.getAlternative().trim())) {
                matchingNames++;
                if ("Ghee".equals(relation.getAlternative())) exactIndex = i;
            }
        }
        if (matchingNames != 1 || exactIndex < 0) return relations;

        KnowledgeIngredient.Substitution exactRelation = relations.get(exactIndex);
        if (exactRelation.getTechniqueEvidence() != null
                || !EXPECTED_RELATION_FINGERPRINT.equals(fingerprint(source, exactRelation))) {
            return relations;
        }

        List<KnowledgeIngredient.Substitution> projected = new ArrayList<>(relations);
        projected.set(exactIndex, exactRelation.toBuilder()
                .techniqueEvidence(KnowledgeIngredientSeedCatalog.butterGheeAromaticsSourceExample())
                .build());
        return projected;
    }

    private static String fingerprint(
            KnowledgeIngredient source,
            KnowledgeIngredient.Substitution relation) {
        try {
            MessageDigest digest = MessageDigest.getInstance("SHA-256");
            updatePart(digest, OVERLAY_VERSION);
            updatePart(digest, source.getCanonicalName());
            updatePart(digest, relation.getAlternative());
            updatePart(digest, relation.getContext());
            updatePart(digest, relation.getRatio() == null ? null : Double.toString(relation.getRatio()));
            List<KnowledgeIngredient.CulinaryUse> uses = relation.getCulinaryUses();
            updatePart(digest, uses == null ? null : Integer.toString(uses.size()));
            if (uses != null) {
                for (KnowledgeIngredient.CulinaryUse use : uses) {
                    updatePart(digest, use == null ? null : use.name());
                }
            }
            updatePart(digest, relation.getTechniqueEvidence() == null ? null : "present");
            return "sha256:" + HexFormat.of().formatHex(digest.digest());
        } catch (NoSuchAlgorithmException impossible) {
            return "";
        }
    }

    private static void updatePart(MessageDigest digest, String value) {
        if (value == null) {
            digest.update(ByteBuffer.allocate(Integer.BYTES).putInt(-1).array());
            return;
        }
        byte[] bytes = value.getBytes(StandardCharsets.UTF_8);
        digest.update(ByteBuffer.allocate(Integer.BYTES).putInt(bytes.length).array());
        digest.update(bytes);
    }
}
