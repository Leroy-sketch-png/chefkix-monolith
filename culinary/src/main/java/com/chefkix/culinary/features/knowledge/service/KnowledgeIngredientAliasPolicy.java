package com.chefkix.culinary.features.knowledge.service;

import com.chefkix.culinary.features.knowledge.entity.KnowledgeIngredient;

/** Read-only correction: lamb/mutton do not establish goat-meat identity.
 * USDA FSIS, Lamb from Farm to Table:
 * https://www.govinfo.gov/content/pkg/GOVPUB-A110-PURL-gpo19083/pdf/GOVPUB-A110-PURL-gpo19083.pdf
 * This does not establish a culinary substitution ratio or mutate stored data.
 */
final class KnowledgeIngredientAliasPolicy {
    private KnowledgeIngredientAliasPolicy() {}
    static boolean accepts(KnowledgeIngredient owner, String alias) {
        return !("goat meat".equals(KnowledgeIngredientIdentityIndex.normalize(owner.getCanonicalName()))
                && java.util.Set.of("lamb","mutton").contains(KnowledgeIngredientIdentityIndex.normalize(alias)));
    }
}
