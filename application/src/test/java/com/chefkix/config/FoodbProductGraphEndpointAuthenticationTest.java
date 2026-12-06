package com.chefkix.config;

import com.chefkix.culinary.features.knowledge.product.FoodbProductGraphConfiguration;
import com.chefkix.culinary.features.knowledge.product.FoodbProductGraphController;
import com.chefkix.culinary.features.knowledge.product.FoodbProductGraphService;
import org.junit.jupiter.api.Test;
import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Import;
import org.springframework.http.ResponseEntity;
import org.springframework.mock.web.MockServletContext;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.security.oauth2.jwt.JwtDecoder;
import org.springframework.security.web.FilterChainProxy;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;
import org.springframework.web.context.support.AnnotationConfigWebApplicationContext;
import org.springframework.web.servlet.config.annotation.EnableWebMvc;

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

class FoodbProductGraphEndpointAuthenticationTest {

    @Test
    void productFoodSearchAndCompositionRequireAuthenticationAndFailClosedWhenDisabled() throws Exception {
        try (AnnotationConfigWebApplicationContext context = new AnnotationConfigWebApplicationContext()) {
            context.setServletContext(new MockServletContext());
            context.register(SecurityTestApplication.class);
            context.refresh();

            MockMvc mvc = MockMvcBuilders.webAppContextSetup(context)
                    .addFilters(context.getBean("springSecurityFilterChain", FilterChainProxy.class))
                    .build();

            mvc.perform(get("/api/v1/knowledge/product/foods").contextPath("/api/v1").param("q", "Apple"))
                    .andExpect(status().isUnauthorized());
            mvc.perform(get("/api/v1/knowledge/product/foods/105/compounds").contextPath("/api/v1"))
                    .andExpect(status().isUnauthorized());

            mvc.perform(get("/api/v1/knowledge/product/foods").contextPath("/api/v1").param("q", "Apple")
                            .header("Authorization", "Bearer synthetic-token"))
                    .andExpect(status().isServiceUnavailable())
                    .andExpect(jsonPath("$.message").value(
                            "Product graph unavailable; no other graph was substituted"));
            mvc.perform(get("/api/v1/knowledge/product/foods/105/compounds").contextPath("/api/v1")
                            .header("Authorization", "Bearer synthetic-token"))
                    .andExpect(status().isServiceUnavailable())
                    .andExpect(jsonPath("$.message").value(
                            "Product graph unavailable; no other graph was substituted"));
        }
    }

    @TestConfiguration(proxyBeanMethods = false)
    @EnableWebMvc
    @Import({
        SecurityConfig.class,
        FoodbProductGraphConfiguration.class,
        FoodbProductGraphController.class,
        FoodbProductGraphService.class
    })
    static class SecurityTestApplication {
        @Bean
        JwtDecoder jwtDecoder() {
            return token -> Jwt.withTokenValue(token)
                    .header("alg", "none")
                    .subject("synthetic-authenticated-test-principal")
                    .build();
        }
    }
}
