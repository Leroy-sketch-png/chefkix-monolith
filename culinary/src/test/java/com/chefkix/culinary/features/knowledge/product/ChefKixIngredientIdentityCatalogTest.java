package com.chefkix.culinary.features.knowledge.product;

import org.junit.jupiter.api.Test;

import static org.assertj.core.api.Assertions.assertThat;

class ChefKixIngredientIdentityCatalogTest {
    @Test
    void catalogHasStableUniqueIdsAndOnlyTheBoundedSeedEndpointScope() {
        var identities = ChefKixIngredientIdentityCatalog.identities();

        assertThat(ChefKixIngredientIdentityCatalog.CATALOG_ID)
                .isEqualTo("chefkix-seed-ingredient-identities");
        assertThat(ChefKixIngredientIdentityCatalog.VERSION).isEqualTo("1.0.1");
        assertThat(ChefKixIngredientIdentityCatalog.identifierPolicy()).contains("never recycle retired IDs");
        assertThat(identities).hasSize(79);
        assertThat(identities).extracting(ChefKixIngredientIdentityCatalog.Identity::id)
                .doesNotHaveDuplicates()
                .contains("CKI-0001", "CKI-0079");
        assertThat(identities).extracting(ChefKixIngredientIdentityCatalog.Identity::canonicalName)
                .doesNotHaveDuplicates();
        assertThat(identities).filteredOn(identity -> identity.endpointRole()
                != ChefKixIngredientIdentityCatalog.EndpointRole.CANDIDATE).hasSize(25);
        assertThat(identities).filteredOn(identity -> identity.foodb() != null).hasSize(25);
        assertThat(ChefKixIngredientIdentityCatalog.ambiguousNames()).isEmpty();
        assertThat(ChefKixIngredientIdentityCatalog.scope())
                .contains("not a reconstruction of the historical 92-row Mongo observation");
    }

    @Test
    void resolvesCanonicalNamesButKeepsGraphAliasesAndFormsOutOfSourceIdentityLookup() {
        var butter = ChefKixIngredientIdentityCatalog.resolveCanonicalName("  BUTTER ").orElseThrow();

        assertThat(butter.id()).isEqualTo("CKI-0008");
        assertThat(butter.displayName()).isEqualTo("Butter");
        assertThat(ChefKixIngredientIdentityCatalog.resolveCanonicalName("salted butter")).isEmpty();
        assertThat(FoodbIngredientIdentityCatalog.resolve("salted butter")).isEmpty();

        var graphAlias = ChefKixIngredientIdentityCatalog.resolveGraphName("salted butter");
        assertThat(graphAlias.kind()).isEqualTo(ChefKixIngredientIdentityCatalog.ResolutionKind.GRAPH_ALIAS_ONLY);
        assertThat(graphAlias.identity().id()).isEqualTo("CKI-0008");

        var lemonJuice = ChefKixIngredientIdentityCatalog.resolveGraphName("lemon juice");
        assertThat(lemonJuice.kind()).isEqualTo(ChefKixIngredientIdentityCatalog.ResolutionKind.FORM_VARIANT);
        assertThat(lemonJuice.form().id()).isEqualTo("CKF-0001");
        assertThat(lemonJuice.form().parentIngredientId()).isEqualTo("CKI-0039");
        assertThat(lemonJuice.form().foodbMappingAllowed()).isFalse();
        assertThat(FoodbIngredientIdentityCatalog.resolve("lemon juice")).isEmpty();
        var lemonZest = ChefKixIngredientIdentityCatalog.resolveGraphName("lemon zest");
        assertThat(lemonZest.kind()).isEqualTo(ChefKixIngredientIdentityCatalog.ResolutionKind.FORM_VARIANT);
        assertThat(lemonZest.form().id()).isEqualTo("CKF-0002");
        assertThat(lemonZest.form().foodbMappingAllowed()).isFalse();
    }

    @Test
    void resolvesReviewedVietnameseGraphAliasesWithoutFooDbInheritanceOrCookedFormGuessing() {
        var meat = ChefKixIngredientIdentityCatalog.resolveGraphName("thịt gà");
        assertThat(meat.kind()).isEqualTo(ChefKixIngredientIdentityCatalog.ResolutionKind.GRAPH_ALIAS_ONLY);
        assertThat(meat.identity().id()).isEqualTo("CKI-0014");
        assertThat(ChefKixIngredientIdentityCatalog.resolveCanonicalName("thịt gà")).isEmpty();
        assertThat(FoodbIngredientIdentityCatalog.resolve("thịt gà")).isEmpty();

        var grain = ChefKixIngredientIdentityCatalog.resolveGraphName("gạo");
        assertThat(grain.kind()).isEqualTo(ChefKixIngredientIdentityCatalog.ResolutionKind.GRAPH_ALIAS_ONLY);
        assertThat(grain.identity().id()).isEqualTo("CKI-0058");
        assertThat(ChefKixIngredientIdentityCatalog.resolveCanonicalName("gạo")).isEmpty();
        assertThat(FoodbIngredientIdentityCatalog.resolve("gạo")).isEmpty();

        assertThat(ChefKixIngredientIdentityCatalog.resolveGraphName("gà").kind())
                .isEqualTo(ChefKixIngredientIdentityCatalog.ResolutionKind.UNKNOWN);
        assertThat(ChefKixIngredientIdentityCatalog.resolveGraphName("cơm").kind())
                .isEqualTo(ChefKixIngredientIdentityCatalog.ResolutionKind.UNKNOWN);
    }

    @Test
    void preservesSeedAndFooDbProvenanceAndLeavesCompositesUnmapped() {
        var provenance = ChefKixIngredientIdentityCatalog.provenance();

        assertThat(provenance.seedSources()).hasSize(2);
        assertThat(provenance.seedSources()).extracting(ChefKixIngredientIdentityCatalog.SeedSource::sha256)
                .containsExactly(
                        "D3FCE9A02464DD2350B2970D4DF82EC83C5936843D36FF512EE764B2C188FF17",
                        "635C2E6728680646FF8B8A84CED7BA13ECCAC5487DFA26FF62F36197EDD3FEDF");
        assertThat(provenance.foodbRelease()).isEqualTo(FoodbIngredientIdentityCatalog.RELEASE);
        assertThat(provenance.foodJsonSha256()).isEqualTo(FoodbIngredientIdentityCatalog.FOOD_JSON_SHA256);

        var composite = ChefKixIngredientIdentityCatalog.resolveCanonicalName("milk + lemon juice").orElseThrow();
        assertThat(composite.id()).isEqualTo("CKI-0044");
        assertThat(composite.endpointRole()).isEqualTo(ChefKixIngredientIdentityCatalog.EndpointRole.CANDIDATE);
        assertThat(FoodbIngredientIdentityCatalog.resolve("milk + lemon juice")).isEmpty();
        assertThat(ChefKixIngredientIdentityCatalog.resolveCanonicalName("not in this catalog")).isEmpty();
    }
}
