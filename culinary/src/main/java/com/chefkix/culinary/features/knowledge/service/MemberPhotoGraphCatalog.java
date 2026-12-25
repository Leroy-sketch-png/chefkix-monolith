package com.chefkix.culinary.features.knowledge.service;

import com.chefkix.culinary.features.knowledge.dto.PhotoSubstitutionResponse.ContextSource;
import com.chefkix.culinary.features.knowledge.entity.KnowledgeIngredient;
import com.chefkix.culinary.features.knowledge.entity.KnowledgeIngredient.CulinaryUse;

import java.util.List;
import java.util.Objects;

/** Small, versioned set of recipe-specific examples for missing graph identities. */
final class MemberPhotoGraphCatalog {
    static final String VERSION = "member-photo-v1";

    record Entry(String source, String target, String context, String title, String url,
                 String description, String descriptionVi) {
        KnowledgeIngredient.Substitution edge() {
            return KnowledgeIngredient.Substitution.builder().alternative(target).context(context)
                    .memberCatalogVersion(VERSION).build();
        }

        ContextSource reference() {
            return new ContextSource("RECIPE_EXAMPLE", title, url, description, descriptionVi);
        }
    }

    static final List<Entry> ENTRIES = List.of(
            new Entry("carrot", "zucchini", "Carrot cake variation using shredded zucchini and nutmeg.",
                    "University of Kentucky Cooperative Extension — Carrot or Zucchini Cake",
                    "https://allen.ca.uky.edu/sites/allen.ca.uky.edu/files/2025%20Fair%20Showcase%20book%20FINAL.pdf#page=67",
                    "The cake variation uses shredded zucchini and adds nutmeg. Check the full recipe.",
                    "Biến thể bánh dùng bí ngòi bào và thêm nhục đậu khấu. Xem công thức đầy đủ."),
            new Entry("potato", "sweet potato", "Sweet potato in potato salad.",
                    "Virginia Cooperative Extension — Sweet Potatoes",
                    "https://ext.vt.edu/content/pubs_ext_vt_edu/en/HNFE/HNFE-320/HNFE-320-6/HNFE-320-6.html",
                    "The guide suggests sweet potato in potato salad. Preparation may differ.",
                    "Tài liệu gợi ý khoai lang cho salad khoai tây. Cách chế biến có thể khác."),
            new Entry("apple", "pear", "Sliced pear in apple crisp.",
                    "Massachusetts Good Food Project — Apple Crisp",
                    "https://www.mass.gov/doc/apple-crisp-0/download#page=2",
                    "The crisp recipe permits sliced pear for some or all of the apples.",
                    "Công thức crisp cho phép dùng lê lát thay một phần hoặc toàn bộ táo."),
            new Entry("banana", "apple", "Apple in banana oat pancakes.",
                    "University of Minnesota — Banana Pancakes",
                    "https://reallifegoodfood.umn.edu/print/pdf/node/1246#page=2",
                    "The pancake recipe suggests apples as a fruit variation. Adjust to the recipe.",
                    "Công thức bánh kếp gợi ý dùng táo để đổi loại trái cây. Điều chỉnh theo công thức.")
    );

    static List<ContextSource> references(KnowledgeIngredient source, KnowledgeIngredient.Substitution edge) {
        if (source == null || edge == null
                || edge.getRatio() != null || edge.getTechniqueEvidence() != null
                || (edge.getCulinaryUses() != null && !edge.getCulinaryUses().isEmpty())) return List.of();
        List<Entry> entries;
        if (VERSION.equals(edge.getMemberCatalogVersion())) entries = ENTRIES;
        else if (DetectorGraphCatalog.VERSION.equals(edge.getMemberCatalogVersion())) entries = DetectorGraphCatalog.EXAMPLES;
        else return List.of();
        return entries.stream().filter(entry -> entry.source().equals(source.getCanonicalName())
                        && entry.target().equals(edge.getAlternative())
                        && Objects.equals(entry.context(), edge.getContext()))
                .map(Entry::reference).toList();
    }

    /** Project only the cooking use explicitly shown by the catalog's recipe example. */
    static List<CulinaryUse> culinaryUses(KnowledgeIngredient source, KnowledgeIngredient.Substitution edge) {
        if (edge.getCulinaryUses() != null && !edge.getCulinaryUses().isEmpty()) return edge.getCulinaryUses();
        if (source == null || source.getCanonicalName() == null || source.getSubstitutions() == null
                || !Objects.equals(source.getId(), VERSION + ":" + source.getCanonicalName())
                || !Objects.equals(source.getCategory(), "produce")
                || !List.of().equals(source.getAliases()) || !List.of().equals(source.getCommonUnits())
                || source.getAllergenFlags() != null || !Boolean.TRUE.equals(source.getIsCommon())
                || source.getSubstitutions().stream().filter(item -> item == edge).count() != 1
                || source.getSubstitutions().size() != 1 || references(source, edge).isEmpty()) return edge.getCulinaryUses();
        String expectedName = source.getCanonicalName().substring(0, 1).toUpperCase(java.util.Locale.ROOT)
                + source.getCanonicalName().substring(1);
        if (!Objects.equals(source.getName(), expectedName)) return edge.getCulinaryUses();
        if (("carrot".equals(source.getCanonicalName()) && "zucchini".equals(edge.getAlternative()))
                || ("apple".equals(source.getCanonicalName()) && "pear".equals(edge.getAlternative()))) {
            return List.of(CulinaryUse.BAKING);
        }
        return edge.getCulinaryUses();
    }

    private MemberPhotoGraphCatalog() {}
}
