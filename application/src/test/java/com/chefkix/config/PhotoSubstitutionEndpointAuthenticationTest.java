package com.chefkix.config;

import org.junit.jupiter.api.Test;
import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Import;
import org.springframework.mock.web.MockServletContext;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.security.oauth2.jwt.JwtDecoder;
import org.springframework.security.web.FilterChainProxy;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.context.support.AnnotationConfigWebApplicationContext;
import org.springframework.web.servlet.config.annotation.EnableWebMvc;

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

class PhotoSubstitutionEndpointAuthenticationTest {
    @Test
    void photoSubstitutionRequiresAuthenticationWhilePublicKnowledgeRemainsAvailable() throws Exception {
        try (var context = new AnnotationConfigWebApplicationContext()) {
            context.setServletContext(new MockServletContext());
            context.register(SecurityTestApplication.class);
            context.refresh();
            var mvc = MockMvcBuilders.webAppContextSetup(context)
                    .addFilters(context.getBean("springSecurityFilterChain", FilterChainProxy.class)).build();
            mvc.perform(post("/api/v1/knowledge/substitutions/from-photo").contextPath("/api/v1"))
                    .andExpect(status().isUnauthorized());
            mvc.perform(post("/api/v1/knowledge/substitutions/from-photo").contextPath("/api/v1")
                            .header("Authorization", "Bearer synthetic-token"))
                    .andExpect(status().isOk());
            mvc.perform(get("/api/v1/knowledge/ingredients/lemon").contextPath("/api/v1"))
                    .andExpect(status().isOk());
        }
    }

    @TestConfiguration(proxyBeanMethods = false)
    @EnableWebMvc
    @Import({SecurityConfig.class, FixtureController.class})
    static class SecurityTestApplication {
        @Bean JwtDecoder jwtDecoder() {
            return token -> Jwt.withTokenValue(token).header("alg", "none").subject("fixture").build();
        }
    }

    @RestController
    static class FixtureController {
        @PostMapping("/knowledge/substitutions/from-photo") String photo() { return "ok"; }
        @GetMapping("/knowledge/ingredients/lemon") String ingredient() { return "ok"; }
    }
}
