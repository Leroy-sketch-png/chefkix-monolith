package com.chefkix.culinary.features.knowledge.service;

import com.chefkix.culinary.features.knowledge.entity.KnowledgeIngredient;

import java.util.List;
import java.util.Objects;
import java.util.Optional;

/** Shared authored definitions for new seeds and safe read-only legacy projection. */
public final class KnowledgeIngredientSeedCatalog {
    private KnowledgeIngredientSeedCatalog() {}

    public static KnowledgeIngredient butter() {
        return KnowledgeIngredient.builder()
                .canonicalName("butter")
                .name("Butter")
                .aliases(List.of("unsalted butter", "salted butter", "sweet cream butter"))
                .category("dairy")
                .commonUnits(List.of("tbsp", "cup", "stick", "g", "oz"))
                .allergenFlags(List.of("dairy"))
                .substitutions(List.of(
                        KnowledgeIngredient.Substitution.builder()
                                .alternative("olive oil")
                                .context("in saute and roasting")
                                .ratio(0.75)
                                .culinaryUses(List.of(
                                        KnowledgeIngredient.CulinaryUse.SAUTEING,
                                        KnowledgeIngredient.CulinaryUse.ROASTING))
                                .build(),
                        KnowledgeIngredient.Substitution.builder()
                                .alternative("coconut oil")
                                .context("in baking")
                                .ratio(1.0)
                                .culinaryUses(List.of(KnowledgeIngredient.CulinaryUse.BAKING))
                                .build(),
                        KnowledgeIngredient.Substitution.builder()
                                .alternative("ghee")
                                .context("general, lactose-free alternative")
                                .ratio(1.0)
                                .techniqueEvidence(KnowledgeIngredient.TechniqueEvidence.builder()
                                        .sourceIngredientCanonicalName("butter")
                                        .alternativeCanonicalName("ghee")
                                        .job(KnowledgeIngredient.TechniqueJob.AROMATICS_BEFORE_TOMATO)
                                        .kind(KnowledgeIngredient.EvidenceKind.SOURCE_EXAMPLE)
                                        .sourceTitle("Indian Cooking at Home — Sur La Table")
                                        .sourceUrl("https://www.surlatable.com/on/demandware.static/-/Sites/default/dw88a917fc/images/slt_at_home/Indian_Cooking_at_Home_FEB_2021.pdf#page=6")
                                        .sourceLocation("Classic Butter Chicken, PDF page 6, step 2")
                                        .sourceExample("A separate Butter Chicken recipe lists ghee or coconut oil for its sauce fat. Its step 2 heats ghee, cooks onion, then garlic and ginger before tomato paste.")
                                        .sourceExampleVi("Một công thức Butter Chicken khác liệt kê ghee hoặc dầu dừa làm chất béo cho sốt. Ở bước 2, công thức làm nóng ghee, nấu hành, rồi thêm tỏi và gừng trước khi cho tương cà chua.")
                                        .limitations("This is a source example in another recipe, not a direct butter-to-ghee test, conversion ratio, proof for this recipe's finishing step, or safety assessment.")
                                        .limitationsVi("Đây là ví dụ từ một công thức khác, không phải phép thử thay bơ bằng ghee, tỉ lệ quy đổi, bằng chứng cho bước hoàn thiện của công thức này hay đánh giá an toàn.")
                                        .build())
                                .build()))
                .build();
    }

    /**
     * Projects tags only when the complete logical legacy butter seed record is unchanged.
     * Database id and audit timestamps are excluded because they are generated metadata.
     */
    public static Optional<List<KnowledgeIngredient.Substitution>> projectExactLegacyButter(
            KnowledgeIngredient stored) {
        KnowledgeIngredient authored = butter();
        if (!sameIngredientFields(stored, authored) || stored.getSubstitutions() == null) {
            return Optional.empty();
        }

        List<KnowledgeIngredient.Substitution> storedEntries = stored.getSubstitutions();
        List<KnowledgeIngredient.Substitution> authoredEntries = authored.getSubstitutions();
        if (storedEntries.size() != authoredEntries.size()) return Optional.empty();

        for (int i = 0; i < storedEntries.size(); i++) {
            KnowledgeIngredient.Substitution actual = storedEntries.get(i);
            KnowledgeIngredient.Substitution expected = authoredEntries.get(i);
            if (!sameSubstitutionContent(actual, expected)
                    || (actual.getCulinaryUses() != null && !actual.getCulinaryUses().isEmpty())
                    || actual.getTechniqueEvidence() != null) {
                return Optional.empty();
            }
        }

        return Optional.of(List.copyOf(authoredEntries));
    }

    private static boolean sameIngredientFields(KnowledgeIngredient actual, KnowledgeIngredient expected) {
        return actual != null
                && Objects.equals(actual.getCanonicalName(), expected.getCanonicalName())
                && Objects.equals(actual.getName(), expected.getName())
                && Objects.equals(actual.getAliases(), expected.getAliases())
                && Objects.equals(actual.getCategory(), expected.getCategory())
                && Objects.equals(actual.getCommonUnits(), expected.getCommonUnits())
                && Objects.equals(actual.getAllergenFlags(), expected.getAllergenFlags())
                && Objects.equals(actual.getIsCommon(), expected.getIsCommon());
    }

    private static boolean sameSubstitutionContent(
            KnowledgeIngredient.Substitution actual,
            KnowledgeIngredient.Substitution expected) {
        return actual != null
                && Objects.equals(actual.getAlternative(), expected.getAlternative())
                && Objects.equals(actual.getContext(), expected.getContext())
                && Objects.equals(actual.getRatio(), expected.getRatio());
    }
}
