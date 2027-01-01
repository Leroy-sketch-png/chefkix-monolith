package com.chefkix.culinary.features.knowledge.product;

import org.junit.jupiter.api.Test;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.HexFormat;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

class FoodbFormEvidenceServiceTest {
    @Test
    void validatesSourceAndReturnsOnlyVerifiedPositiveFormEvidence() throws Exception {
        byte[] bytes;
        try (var stream = getClass().getResourceAsStream("/knowledge/foodb-form-evidence-v1.json")) {
            bytes = stream.readAllBytes();
        }
        var forms = FoodbFormEvidenceService.validate(bytes, FoodbFormEvidenceService.CATALOG_SHA256);
        assertThat(forms).hasSize(113);
        assertThat(forms.values().stream().filter(f -> f.status().equals("available"))).hasSize(60);
        assertThat(forms.values().stream().mapToInt(f -> f.compounds().size()).sum()).isEqualTo(1967);
        assertThat(forms.values().stream().mapToLong(f -> f.quality().getOrDefault("unknownCompoundIdRows", 0L)).sum())
                .isEqualTo(358);
        assertThat(forms.values().stream().filter(f -> !f.status().equals("available")))
                .allSatisfy(f -> assertThat(f.compounds()).isEmpty());
        bytes[0] = ' ';
        assertThatThrownBy(() -> FoodbFormEvidenceService.validate(bytes, FoodbFormEvidenceService.CATALOG_SHA256))
                .isInstanceOf(IllegalArgumentException.class).hasMessageContaining("checksum");
    }

    @Test
    void rejectsForgedSourceMetadataEvenWhenTheFileChecksumIsRecomputed() throws Exception {
        byte[] bytes;
        try (var stream = getClass().getResourceAsStream("/knowledge/foodb-form-evidence-v1.json")) {
            bytes = new String(stream.readAllBytes(), StandardCharsets.UTF_8)
                    .replace(FoodbFormEvidenceService.CONTENT_SHA256, "0".repeat(64)).getBytes(StandardCharsets.UTF_8);
        }
        String digest = HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(bytes));
        assertThatThrownBy(() -> FoodbFormEvidenceService.validate(bytes, digest))
                .isInstanceOf(IllegalArgumentException.class).hasMessageContaining("metadata");
    }

    @Test
    void servesExactFormsWithAuthenticatedAccessAndNoParentFallback() throws Exception {
        var service = new FoodbFormEvidenceService();
        var mvc = MockMvcBuilders.standaloneSetup(new FoodbFormEvidenceController(service)).build();
        mvc.perform(get("/knowledge/product/food-forms/FDF-0c2cdf4210f7ea03/compounds"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.form.status").value("excluded_by_export_policy"))
                .andExpect(jsonPath("$.data.form.compounds").isEmpty())
                .andExpect(jsonPath("$.data.catalogSha256").value(FoodbFormEvidenceService.CATALOG_SHA256));
        mvc.perform(get("/knowledge/product/food-forms/FDF-0000000000000000/compounds"))
                .andExpect(status().isNotFound());
        mvc.perform(get("/knowledge/product/food-forms/139/compounds"))
                .andExpect(status().isBadRequest());
        assertThat(FoodbFormEvidenceController.class.getAnnotation(PreAuthorize.class).value())
                .isEqualTo("isAuthenticated()");
    }
}
