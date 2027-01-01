package com.chefkix.culinary.features.knowledge.service;

import com.chefkix.culinary.features.knowledge.entity.KnowledgeIngredient;
import com.chefkix.culinary.features.knowledge.entity.KnowledgeIngredient.CulinaryUse;
import org.junit.jupiter.api.Test;

import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;

class MemberPhotoGraphCatalogTest {
    @Test
    void referencesRequireTheExactVersionedRelation() {
        for (var entry : MemberPhotoGraphCatalog.ENTRIES) {
            var edge = entry.edge();
            var source = KnowledgeIngredient.builder().canonicalName(entry.source())
                    .substitutions(List.of(edge)).build();
            assertThat(PhotoSubstitutionContextSources.forRelation(source, edge))
                    .singleElement().satisfies(reference -> {
                        assertThat(reference.url()).isEqualTo(entry.url());
                        assertThat(reference.kind()).isEqualTo("RECIPE_EXAMPLE");
                    });
            assertThat(edge.getRatio()).isNull();
            edge.setMemberCatalogVersion(null);
            assertThat(PhotoSubstitutionContextSources.forRelation(source, edge)).isEmpty();
            edge.setMemberCatalogVersion(MemberPhotoGraphCatalog.VERSION);
            edge.setContext("unreviewed");
            assertThat(PhotoSubstitutionContextSources.forRelation(source, edge)).isEmpty();
        }
    }

    @Test
    void duplicateRelationsDoNotReceiveSourceAttribution() {
        var entry = MemberPhotoGraphCatalog.ENTRIES.getFirst();
        var edge = entry.edge();
        var source = KnowledgeIngredient.builder().canonicalName(entry.source())
                .substitutions(List.of(edge, entry.edge())).build();
        assertThat(PhotoSubstitutionContextSources.forRelation(source, edge)).isEmpty();
    }

    @Test
    void updatedExtensionLinksPointToReviewedPublications() {
        assertThat(MemberPhotoGraphCatalog.ENTRIES).filteredOn(entry -> entry.source().equals("carrot"))
                .singleElement().satisfies(entry -> assertThat(entry.url()).isEqualTo(
                        "https://allen.ca.uky.edu/sites/allen.ca.uky.edu/files/2025%20Fair%20Showcase%20book%20FINAL.pdf#page=67"));
        assertThat(MemberPhotoGraphCatalog.ENTRIES).filteredOn(entry -> entry.source().equals("potato"))
                .singleElement().satisfies(entry -> assertThat(entry.url()).isEqualTo(
                        "https://ext.vt.edu/content/pubs_ext_vt_edu/en/HNFE/HNFE-320/HNFE-320-6/HNFE-320-6.html"));
    }

    @Test
    void bakingProjectionRequiresTheExactProvisionedRecipeRelation() {
        for (var entry : MemberPhotoGraphCatalog.ENTRIES) {
            var edge = entry.edge();
            var source = KnowledgeIngredient.builder().id(MemberPhotoGraphCatalog.VERSION + ":" + entry.source())
                    .canonicalName(entry.source())
                    .name(entry.source().substring(0, 1).toUpperCase(java.util.Locale.ROOT) + entry.source().substring(1))
                    .category("produce").aliases(List.of()).commonUnits(List.of()).allergenFlags(null)
                    .substitutions(List.of(edge)).build();
            var expected = List.of("carrot", "apple").contains(entry.source())
                    ? List.of(CulinaryUse.BAKING) : null;
            assertThat(MemberPhotoGraphCatalog.culinaryUses(source, edge)).isEqualTo(expected);
            source.setId("unreviewed");
            assertThat(MemberPhotoGraphCatalog.culinaryUses(source, edge)).isNull();
            source.setId(MemberPhotoGraphCatalog.VERSION + ":" + entry.source());
            source.setAllergenFlags(List.of());
            assertThat(MemberPhotoGraphCatalog.culinaryUses(source, edge)).isNull();
            source.setAllergenFlags(null);
            edge.setContext("unreviewed");
            assertThat(MemberPhotoGraphCatalog.culinaryUses(source, edge)).isNull();
        }
    }
}
