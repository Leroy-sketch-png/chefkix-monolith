package com.chefkix.culinary.features.knowledge.product;

import org.junit.jupiter.api.Test;

import static org.assertj.core.api.Assertions.assertThat;

class LocalCulinaryVocabularyTest {
    @Test
    void loadsEveryLiteralEntryWithoutMergingForms() {
        assertThat(LocalCulinaryVocabulary.size()).isEqualTo(60);
        var thighs = LocalCulinaryVocabulary.resolve("Chicken thighs").orElseThrow();
        var wings = LocalCulinaryVocabulary.resolve("Chicken wings").orElseThrow();
        assertThat(thighs.canonicalFood()).isNotEqualTo(wings.canonicalFood());
        assertThat(thighs.form()).isEqualTo("thighs");
        assertThat(wings.form()).isEqualTo("wings");
        assertThat(LocalCulinaryVocabulary.resolve("chicken thighs ")).isPresent();
        assertThat(LocalCulinaryVocabulary.resolve("Chicken breast")).isEmpty();
    }
}
