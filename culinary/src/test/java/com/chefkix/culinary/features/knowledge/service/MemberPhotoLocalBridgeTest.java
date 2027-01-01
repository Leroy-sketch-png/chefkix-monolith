package com.chefkix.culinary.features.knowledge.service;

import com.chefkix.culinary.features.knowledge.controller.KnowledgeGraphController;
import com.chefkix.culinary.features.knowledge.entity.KnowledgeIngredient;
import com.chefkix.culinary.features.knowledge.repository.KnowledgeIngredientRepository;
import com.chefkix.culinary.features.knowledge.repository.KnowledgeTechniqueRepository;
import com.chefkix.identity.api.ProfileProvider;
import com.mongodb.client.MongoClients;
import com.sun.net.httpserver.HttpServer;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfSystemProperty;
import org.springframework.data.mongodb.core.MongoTemplate;
import org.springframework.data.mongodb.repository.support.MongoRepositoryFactory;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.security.oauth2.server.resource.authentication.JwtAuthenticationToken;
import org.springframework.security.web.method.annotation.AuthenticationPrincipalArgumentResolver;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;

import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.Optional;
import java.util.UUID;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;

import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;

/**
 * Opt-in, disposable browser-test bridge. Never part of the application runtime.
 * Run only in an isolated container with a disposable loopback Mongo instance
 * and publish the bridge port to host loopback only. The bearer is a random
 * test-only value, and the profile and graph records are synthetic.
 */
@EnabledIfSystemProperty(named = "memberPhotoBridge", matches = "true")
class MemberPhotoLocalBridgeTest {
    @Test
    void serveDisposableBrowserFixture() throws Exception {
        String token = System.getProperty("memberPhotoTestToken", "");
        if (token.length() < 32) throw new IllegalArgumentException("A random test token is required");
        int port = Integer.parseInt(System.getProperty("memberPhotoTestMongoPort", "0"));
        if (port != 27129) throw new IllegalArgumentException("Use the isolated Mongo test port");
        String database = "ck_member_bridge_" + UUID.randomUUID().toString().replace("-", "");
        try (var mongo = MongoClients.create("mongodb://127.0.0.1:" + port + "/?serverSelectionTimeoutMS=5000")) {
            try {
                var factory = new MongoRepositoryFactory(new MongoTemplate(mongo, database));
                var ingredients = factory.getRepository(KnowledgeIngredientRepository.class);
                var techniques = factory.getRepository(KnowledgeTechniqueRepository.class);
                new KnowledgeGraphSeeder(ingredients, techniques).seed();
                var garlic = ingredients.findByCanonicalName("garlic").orElseThrow();
                garlic.setAliases(List.of("ail", "ajo", "toi"));
                garlic.setCommonUnits(List.of("cloves", "heads", "tsp minced"));
                garlic.setSubstitutions(List.of(
                        KnowledgeIngredient.Substitution.builder().alternative("Garlic powder").context("general").ratio(0.25).build(),
                        KnowledgeIngredient.Substitution.builder().alternative("Shallot").context("in sauteing").ratio(1.5).build()));
                ingredients.save(garlic);
                var tomato = ingredients.findByCanonicalName("tomato").orElseThrow();
                tomato.setAliases(List.of("tomate"));
                tomato.setCommonUnits(List.of("whole", "cups diced", "can (400g)"));
                tomato.setSubstitutions(List.of(KnowledgeIngredient.Substitution.builder()
                        .alternative("Canned tomatoes").context("in cooking").ratio(1.0).build()));
                ingredients.save(tomato);
                var lemon = ingredients.findByCanonicalName("lemon").orElseThrow();
                lemon.setAliases(List.of());
                lemon.setCommonUnits(List.of("whole", "tbsp juice", "tsp zest"));
                lemon.setSubstitutions(List.of(
                        KnowledgeIngredient.Substitution.builder().alternative("Lime").context("general").ratio(1.0).build(),
                        KnowledgeIngredient.Substitution.builder().alternative("Rice vinegar").context("for acidity").ratio(0.5).build()));
                ingredients.save(lemon);

                var profiles = mock(ProfileProvider.class);
                String scenario = System.getProperty("memberPhotoAllergenScenario", "None");
                Optional<List<String>> flags = switch (scenario) {
                    case "None" -> Optional.of(List.of());
                    case "Peanuts" -> Optional.of(List.of("Peanuts"));
                    case "ProfileUnavailable" -> Optional.empty();
                    default -> throw new IllegalArgumentException("Unknown synthetic allergen scenario");
                };
                when(profiles.findAllergenFlags("member-fixture")).thenReturn(flags);
                var mvc = MockMvcBuilders.standaloneSetup(new KnowledgeGraphController(
                                new KnowledgeGraphService(ingredients, techniques), profiles))
                        .setCustomArgumentResolvers(new AuthenticationPrincipalArgumentResolver()).build();
                var jwt = Jwt.withTokenValue("fixture").header("alg", "none").subject("member-fixture").build();
                var executor = Executors.newFixedThreadPool(2);
                var server = HttpServer.create(new InetSocketAddress(28129), 0);
                server.setExecutor(executor);
                server.createContext("/", exchange -> {
                    int status = 404;
                    String body = "{}";
                    try {
                        String path = exchange.getRequestURI().getPath();
                        boolean authenticated = ("Bearer " + token).equals(exchange.getRequestHeaders().getFirst("Authorization"));
                        if (path.equals("/health") && exchange.getRequestMethod().equals("GET")) {
                            status = 200;
                            body = "{\"ready\":true}";
                        } else if (!authenticated) {
                            status = 401;
                        } else if (path.equals("/api/v1/auth/me") && exchange.getRequestMethod().equals("GET")) {
                            status = 200;
                            body = "{\"success\":true,\"data\":{\"userId\":\"member-fixture\",\"allergenFlags\":"
                                    + (scenario.equals("Peanuts") ? "[\"Peanuts\"]" : "[]") + "}}";
                        } else if (path.equals("/api/v1/knowledge/substitutions/from-photo") && exchange.getRequestMethod().equals("POST")) {
                            byte[] bytes = exchange.getRequestBody().readNBytes(8193);
                            if (bytes.length > 8192) {
                                status = 413;
                            } else {
                                SecurityContextHolder.getContext().setAuthentication(new JwtAuthenticationToken(jwt));
                                var response = mvc.perform(post("/knowledge/substitutions/from-photo")
                                        .contentType("application/json").content(bytes)).andReturn().getResponse();
                                status = response.getStatus();
                                body = response.getContentAsString(StandardCharsets.UTF_8);
                            }
                        }
                    } catch (Exception failure) {
                        status = 500;
                    } finally {
                        SecurityContextHolder.clearContext();
                    }
                    byte[] output = body.getBytes(StandardCharsets.UTF_8);
                    exchange.getResponseHeaders().set("Content-Type", "application/json; charset=utf-8");
                    exchange.sendResponseHeaders(status, output.length);
                    try (var stream = exchange.getResponseBody()) { stream.write(output); }
                    exchange.close();
                });
                try {
                    server.start();
                    // A hard limit prevents an abandoned test process from running indefinitely.
                    new CountDownLatch(1).await(8, TimeUnit.MINUTES);
                } finally {
                    server.stop(0);
                    executor.shutdownNow();
                }
            } finally {
                mongo.getDatabase(database).drop();
            }
        }
    }
}
