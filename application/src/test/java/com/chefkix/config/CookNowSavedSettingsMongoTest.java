package com.chefkix.config;

import com.chefkix.identity.controller.SettingsController;
import com.chefkix.identity.entity.UserProfile;
import com.chefkix.identity.entity.UserSettings;
import com.chefkix.identity.repository.UserProfileRepository;
import com.chefkix.identity.repository.UserSettingsRepository;
import com.chefkix.identity.service.SettingsService;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.mongodb.client.MongoClients;
import java.nio.file.Files;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfSystemProperty;
import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Import;
import org.springframework.data.mongodb.core.MongoTemplate;
import org.springframework.data.mongodb.repository.support.MongoRepositoryFactory;
import org.springframework.http.MediaType;
import org.springframework.mock.web.MockServletContext;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.security.oauth2.jwt.JwtDecoder;
import org.springframework.security.web.FilterChainProxy;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;
import org.springframework.web.context.support.AnnotationConfigWebApplicationContext;
import org.springframework.web.servlet.config.annotation.EnableWebMvc;

import static org.assertj.core.api.Assertions.assertThat;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.put;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@EnabledIfSystemProperty(named = "cookNowTestMongoPort", matches = "[0-9]{4,5}")
class CookNowSavedSettingsMongoTest {
    private static final String ROUTE = "/api/v1/auth/settings/cooking";

    @Test
    void savesAndReloadsIndependentDietAndMapleAllergySettings() throws Exception {
        int port = Integer.parseInt(System.getProperty("cookNowTestMongoPort"));
        if (port <= 1024 || port == 27017 || port > 65535) {
            throw new IllegalArgumentException("Use a nondefault disposable loopback Mongo port");
        }
        String db = "ck_diet_" + UUID.randomUUID().toString().replace("-", "");
        try (var mongo = MongoClients.create("mongodb://127.0.0.1:" + port + "/?serverSelectionTimeoutMS=3000");
             var context = new AnnotationConfigWebApplicationContext()) {
            try {
                var template = new MongoTemplate(mongo, db);
                var factory = new MongoRepositoryFactory(template);
                var profiles = factory.getRepository(UserProfileRepository.class);
                var settings = factory.getRepository(UserSettingsRepository.class);
                profiles.save(UserProfile.builder().userId("fixture-cook").build());
                context.setServletContext(new MockServletContext());
                context.register(Endpoint.class);
                context.addBeanFactoryPostProcessor(beanFactory -> beanFactory.registerSingleton(
                        "settingsService", new SettingsService(settings, template, null)));
                context.refresh();
                var mvc = MockMvcBuilders.webAppContextSetup(context)
                        .addFilters(context.getBean(FilterChainProxy.class)).build();
                var mapper = new ObjectMapper();
                var outputs = new LinkedHashMap<String, Object>();
                profiles.save(UserProfile.builder().userId("profile-only").allergenFlags(List.of("custom:maple")).build());
                assertThat(settings.findByUserId("profile-only")).isEmpty();
                var profileOnly = mvc.perform(get(ROUTE).contextPath("/api/v1")
                                .header("Authorization", "Bearer profile-only"))
                        .andExpect(status().isOk())
                        .andExpect(jsonPath("$.data.allergies[0]").value("custom:maple"))
                        .andReturn().getResponse().getContentAsByteArray();
                outputs.put("profile-only", mapper.readTree(profileOnly));
                for (var item : List.of("vegetarian", "no_pork", "custom:maple", "custom:maple syrup")) {
                    var allergies = item.startsWith("custom:") ? List.of(item) : List.<String>of();
                    var diets = item.startsWith("custom:") ? List.<String>of() : List.of(item);
                    var payload = mapper.createObjectNode();
                    payload.set("dietaryRestrictions", mapper.valueToTree(diets));
                    payload.set("allergies", mapper.valueToTree(allergies));
                    mvc.perform(put(ROUTE).contextPath("/api/v1")
                                    .header("Authorization", "Bearer fixture-cook")
                                    .contentType(MediaType.APPLICATION_JSON).content(payload.toString()))
                            .andExpect(status().isOk());
                    var response = mvc.perform(get(ROUTE).contextPath("/api/v1")
                                    .header("Authorization", "Bearer fixture-cook"))
                            .andExpect(status().isOk()).andExpect(jsonPath("$.success").value(true))
                            .andReturn().getResponse().getContentAsByteArray();
                    var envelope = mapper.readTree(response);
                    assertThat(envelope.path("data").path("dietaryRestrictions")).isEqualTo(mapper.valueToTree(diets));
                    assertThat(envelope.path("data").path("allergies")).isEqualTo(mapper.valueToTree(allergies));
                    assertThat(settings.findByUserId("fixture-cook").orElseThrow().getCooking().getAllergies())
                            .containsExactlyElementsOf(allergies);
                    assertThat(profiles.findByUserId("fixture-cook").orElseThrow().getAllergenFlags())
                            .containsExactlyElementsOf(allergies);
                    outputs.put(item, envelope);
                }
                mvc.perform(put(ROUTE).contextPath("/api/v1")
                                .header("Authorization", "Bearer fixture-cook")
                                .contentType(MediaType.APPLICATION_JSON).content("{\"defaultServings\":4}"))
                        .andExpect(status().isOk());
                mvc.perform(get(ROUTE).contextPath("/api/v1")
                                .header("Authorization", "Bearer fixture-cook"))
                        .andExpect(status().isOk())
                        .andExpect(jsonPath("$.data.defaultServings").value(4))
                        .andExpect(jsonPath("$.data.allergies[0]").value("custom:maple syrup"));
                assertThat(profiles.findByUserId("fixture-cook").orElseThrow().getAllergenFlags())
                        .containsExactly("custom:maple syrup");
                mvc.perform(put(ROUTE).contextPath("/api/v1")
                                .header("Authorization", "Bearer fixture-cook")
                                .contentType(MediaType.APPLICATION_JSON).content("{\"allergies\":[]}"))
                        .andExpect(status().isOk());
                var removed = mvc.perform(get(ROUTE).contextPath("/api/v1")
                                .header("Authorization", "Bearer fixture-cook"))
                        .andExpect(status().isOk())
                        .andExpect(jsonPath("$.data.allergies").isEmpty())
                        .andExpect(jsonPath("$.data.defaultServings").value(4))
                        .andReturn().getResponse().getContentAsByteArray();
                assertThat(profiles.findByUserId("fixture-cook").orElseThrow().getAllergenFlags()).isEmpty();
                outputs.put("removed", mapper.readTree(removed));
                var unknown = mvc.perform(get(ROUTE).contextPath("/api/v1").header("Authorization", "Bearer no-profile"))
                        .andExpect(status().isOk()).andExpect(jsonPath("$.data.allergies").doesNotExist())
                        .andReturn().getResponse().getContentAsByteArray();
                // Create both divergence directions using only this disposable database.
                for (var id : List.of("settings-only", "profile-only")) {
                    String user = "proxy-" + id;
                    var profileFlags = id.equals("profile-only") ? List.of("custom:maple syrup") : List.<String>of();
                    var settingsFlags = id.equals("settings-only") ? List.of("custom:maple") : List.<String>of();
                    profiles.save(UserProfile.builder().userId(user).allergenFlags(profileFlags).build());
                    var savedSettings = UserSettings.builder().userId(user).build();
                    savedSettings.getCooking().setAllergies(settingsFlags);
                    settings.save(savedSettings);
                    var envelope = mvc.perform(get(ROUTE).contextPath("/api/v1")
                                    .header("Authorization", "Bearer " + user))
                            .andExpect(status().isOk())
                            .andExpect(jsonPath("$.data.allergies[0]").value(id.equals("settings-only") ? "custom:maple" : "custom:maple syrup"))
                            .andReturn().getResponse().getContentAsByteArray();
                    outputs.put("proxy-" + id, Map.of("settings", mapper.readTree(envelope),
                            "profileFlags", profiles.findByUserId(user).orElseThrow().getAllergenFlags()));
                }
                outputs.put("proxy-removed", Map.of("settings", mapper.readTree(removed),
                        "profileFlags", profiles.findByUserId("fixture-cook").orElseThrow().getAllergenFlags()));
                outputs.put("proxy-unknown", Map.of("settings", mapper.readTree(unknown), "profileFlags", List.of()));
                var output = Files.createTempFile("chefkix-cook-now-settings-", ".json");
                mapper.writeValue(output.toFile(), outputs);
                System.out.println("COOK_NOW_PERSISTED_PREFERENCES=" + output);
            } finally {
                mongo.getDatabase(db).drop();
            }
        }
    }

    @TestConfiguration(proxyBeanMethods = false)
    @EnableWebMvc
    @Import({SecurityConfig.class, SettingsController.class})
    static class Endpoint {
        @Bean JwtDecoder jwtDecoder() {
            return token -> Jwt.withTokenValue(token).header("alg", "none").subject(token).build();
        }
    }
}
