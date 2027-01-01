package com.chefkix.culinary.features.knowledge.service;

import com.chefkix.culinary.features.knowledge.entity.KnowledgeIngredient;
import org.junit.jupiter.api.Test;
import java.text.Normalizer;
import java.util.List;
import static org.assertj.core.api.Assertions.assertThat;

class KnowledgeIngredientIdentityIndexTest {
    private KnowledgeIngredient node(String id,String canonical,String... aliases) {
        return KnowledgeIngredient.builder().id(id).canonicalName(canonical).name(canonical).aliases(List.of(aliases)).build();
    }
    @Test void unicodeWhitespaceAndCaseNormalizeWithoutRemovingAccentsOrFoodForm() {
        var chicken=node("a","chicken","thịt gà");
        var rice=node("b","rice","gạo");
        var index=new KnowledgeIngredientIdentityIndex(List.of(chicken,rice));
        assertThat(index.resolve(Normalizer.normalize("\u00a0THỊT\u00a0\tGÀ\n",Normalizer.Form.NFD)).ingredient()).isSameAs(chicken);
        assertThat(index.resolve("GẠO").ingredient()).isSameAs(rice);
        for(String unknown:List.of("thit ga","cooked rice","rice flour","rice noodles","rice.*","chicken broth"))
            assertThat(index.resolve(unknown).ingredient()).as(unknown).isNull();
    }
    @Test void canonicalAliasAndDisplayNameCollisionsFailClosedInBothOrders() {
        var parent=node("a","chicken","chicken breast");
        var cut=node("b","chicken breast");
        for(var nodes:List.of(List.of(parent,cut),List.of(cut,parent))) {
            var index=new KnowledgeIngredientIdentityIndex(nodes);
            assertThat(index.resolve("chicken breast").ambiguous()).isTrue();
            assertThat(index.resolve("chicken breast").ingredient()).isNull();
            assertThat(index.resolve("chicken").ingredient()).isSameAs(parent);
        }
    }
    @Test void duplicateCanonicalRecordsAreNotSilentlyDeduplicated() {
        var first=node("a","rice"); var second=node("b","RICE");
        assertThat(new KnowledgeIngredientIdentityIndex(List.of(first,second)).resolve("rice").ambiguous()).isTrue();
        assertThat(new KnowledgeIngredientIdentityIndex(List.of(first)).resolve("rice").ambiguous()).isFalse();
    }
    @Test void differentAccentSequencesCanExposeAnOtherwiseHiddenCollision() {
        var a=node("a","chicken","thịt gà");
        var b=node("b","other",Normalizer.normalize("thịt gà",Normalizer.Form.NFD));
        assertThat(new KnowledgeIngredientIdentityIndex(List.of(a,b)).resolve("thịt gà").ambiguous()).isTrue();
    }
}
