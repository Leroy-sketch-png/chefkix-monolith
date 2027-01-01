package com.chefkix.culinary.features.recipe.service;

import com.chefkix.culinary.features.knowledge.product.ChefKixIngredientIdentityCatalog;
import com.chefkix.culinary.features.knowledge.product.FoodbIngredientIdentityCatalog;
import com.chefkix.culinary.features.knowledge.product.NativeIngredientIdentityCatalog;
import com.chefkix.culinary.features.knowledge.product.LocalCulinaryVocabulary;
import com.chefkix.culinary.features.recipe.entity.IngredientIdentity;

import java.util.Locale;

/**
 * Converts an authored ingredient label into the existing reviewed catalog without
 * inventing IDs or promoting graph aliases/forms to source identities.
 */
public final class RecipeIngredientIdentityResolver {
    private RecipeIngredientIdentityResolver() {}

    public static IngredientIdentity resolve(String name) {
        var resolution = ChefKixIngredientIdentityCatalog.resolveGraphName(name);
        var identity = resolution.identity();
        var form = resolution.form();
        var source = switch (resolution.kind()) {
            case CANONICAL -> FoodbIngredientIdentityCatalog.resolve(name).orElse(null);
            case UNKNOWN -> FoodbIngredientIdentityCatalog.resolve(name)
                    .filter(record -> record.chefkixIdentityId() == null).orElse(null);
            default -> null;
        };
        var nativeIdentity = NativeIngredientIdentityCatalog.resolve(name).orElse(null);
        var localIdentity = LocalCulinaryVocabulary.resolve(name).orElse(null);
        return IngredientIdentity.builder()
                .catalogId(ChefKixIngredientIdentityCatalog.CATALOG_ID)
                .catalogVersion(ChefKixIngredientIdentityCatalog.VERSION)
                .resolution(resolution.kind() == ChefKixIngredientIdentityCatalog.ResolutionKind.UNKNOWN
                        && nativeIdentity != null ? "native_exact"
                        : resolution.kind() == ChefKixIngredientIdentityCatalog.ResolutionKind.UNKNOWN
                        && localIdentity != null ? "local_exact_literal"
                        : resolution.kind().name().toLowerCase(Locale.ROOT))
                .nativeGraphNodeId(nativeIdentity == null ? null : nativeIdentity.canonicalId())
                .chefkixIdentityId(identity != null ? identity.id()
                        : form != null ? form.parentIngredientId() : null)
                .foodbFoodId(source != null ? source.foodId() : null)
                .foodbOfficialName(source != null ? source.officialName() : null)
                .foodbPublicId(source != null ? source.publicId() : null)
                .build();
    }
}
