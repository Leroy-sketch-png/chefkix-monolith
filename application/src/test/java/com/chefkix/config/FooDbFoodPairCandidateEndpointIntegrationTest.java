package com.chefkix.config;

import com.chefkix.culinary.features.knowledge.evidence.FooDbGraphEvidenceJoinController;
import com.chefkix.culinary.features.knowledge.evidence.GraphEvidenceConfiguration;
import com.chefkix.culinary.features.knowledge.evidence.GraphEvidenceController;
import org.junit.jupiter.api.Assumptions;
import org.junit.jupiter.api.Test;
import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Import;
import org.springframework.mock.web.MockServletContext;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.security.oauth2.jwt.JwtDecoder;
import org.springframework.security.web.FilterChainProxy;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;
import org.springframework.web.context.support.AnnotationConfigWebApplicationContext;
import org.springframework.test.context.support.TestPropertySourceUtils;
import org.springframework.web.servlet.config.annotation.EnableWebMvc;

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

/** Exercises the actual handoff candidate against the API, while proving it remains non-resolved. */
class FooDbFoodPairCandidateEndpointIntegrationTest {
    private static final String GRAPH_PIN =
            "ade85c3312b8d72c851c525d34869e70d759aec144b0d1c2d6d2be6f114c1ef1";

    @Test
    void suppliedCandidateCrosswalkIsServedAsReviewOnlyAndNeverReturnsGraphEvidence() throws Exception {
        String bundle = System.getenv("M03_T395_BUNDLE");
        String crosswalk = System.getenv("M03_CROSSWALK_PATH");
        String crosswalkHash = System.getenv("M03_CROSSWALK_SHA256");
        Assumptions.assumeTrue(nonblank(bundle) && nonblank(crosswalk) && nonblank(crosswalkHash),
                "Set M03_T395_BUNDLE and M03_CROSSWALK_PATH / M03_CROSSWALK_SHA256 for the local artifact endpoint check");

        try (AnnotationConfigWebApplicationContext context = new AnnotationConfigWebApplicationContext()) {
            context.setServletContext(new MockServletContext());
            context.register(EndpointTestApplication.class);
            TestPropertySourceUtils.addInlinedPropertiesToEnvironment(context.getEnvironment(),
                    "chefkix.knowledge.graph-evidence.enabled=true",
                    "chefkix.knowledge.graph-evidence.bundle-path=" + bundle.replace('\\', '/'),
                    "chefkix.knowledge.graph-evidence.expected-manifest-sha256=" + GRAPH_PIN,
                    "chefkix.knowledge.graph-evidence.crosswalk-path=" + crosswalk.replace('\\', '/'),
                    "chefkix.knowledge.graph-evidence.expected-crosswalk-sha256=" + crosswalkHash);
            context.refresh();
            MockMvc mvc = MockMvcBuilders.webAppContextSetup(context)
                    .addFilters(context.getBean("springSecurityFilterChain", FilterChainProxy.class))
                    .build();

            mvc.perform(get("/api/v1/graph/evidence/foodb-pair").contextPath("/api/v1")
                            .param("sourceFoodId", "667")
                            .param("candidateFoodId", "973")
                            .header("Authorization", "Bearer synthetic-token"))
                    .andExpect(status().isServiceUnavailable())
                    .andExpect(jsonPath("$.contractVersion").value("graph-evidence.foodb-t395-join.v1"))
                    .andExpect(jsonPath("$.reason").value("CROSSWALK_REVIEW_REQUIRED"))
                    .andExpect(jsonPath("$.source.status").value("PENDING_REVIEW"))
                    .andExpect(jsonPath("$.source.candidateT395CanonicalId").value("726"))
                    .andExpect(jsonPath("$.source.resolvedT395CanonicalId").doesNotExist())
                    .andExpect(jsonPath("$.candidate.candidateT395CanonicalId").value("1351"))
                    .andExpect(jsonPath("$.candidate.resolvedT395CanonicalId").doesNotExist())
                    .andExpect(jsonPath("$.crosswalkProvenance.sourceRows").value(992))
                    .andExpect(jsonPath("$.crosswalkProvenance.t395ManifestSha256").value(GRAPH_PIN))
                    .andExpect(jsonPath("$.graphEvidence").doesNotExist());

            mvc.perform(get("/api/v1/graph/evidence/foodb-pair").contextPath("/api/v1")
                            .param("sourceFoodId", "999999")
                            .param("candidateFoodId", "973")
                            .header("Authorization", "Bearer synthetic-token"))
                    .andExpect(status().isServiceUnavailable())
                    .andExpect(jsonPath("$.reason").value("FOOD_ID_NOT_IN_CROSSWALK"))
                    .andExpect(jsonPath("$.graphEvidence").doesNotExist());
        }
    }

    private static boolean nonblank(String value) {
        return value != null && !value.isBlank();
    }

    @TestConfiguration(proxyBeanMethods = false)
    @EnableWebMvc
    @Import({SecurityConfig.class, GraphEvidenceConfiguration.class,
            GraphEvidenceController.class, FooDbGraphEvidenceJoinController.class})
    static class EndpointTestApplication {
        @Bean
        JwtDecoder jwtDecoder() {
            return token -> Jwt.withTokenValue(token).header("alg", "none")
                    .subject("m03-crosswalk-integration-test").build();
        }
    }
}
