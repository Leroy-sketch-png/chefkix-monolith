package com.chefkix.config;

import com.chefkix.culinary.api.ContentModerationProvider;
import com.chefkix.culinary.api.SessionProvider;
import com.chefkix.culinary.common.enums.RecipeStatus;
import com.chefkix.culinary.common.enums.SessionStatus;
import com.chefkix.culinary.common.helper.RecipeHelper;
import com.chefkix.culinary.features.recipe.entity.Recipe;
import com.chefkix.culinary.features.recipe.repository.RecipeRepository;
import com.chefkix.culinary.features.recipe.repository.custom.RecipeRepositoryImpl;
import com.chefkix.culinary.features.session.controller.CookingSessionController;
import com.chefkix.culinary.features.session.entity.CookingSession;
import com.chefkix.culinary.features.session.repository.CookingSessionRepository;
import com.chefkix.culinary.features.session.repository.custom.CookingSessionRepositoryImpl;
import com.chefkix.culinary.features.session.service.CookingSessionService;
import com.chefkix.culinary.provider.SessionProviderImpl;
import com.chefkix.identity.api.ProfileProvider;
import com.chefkix.identity.api.dto.BasicProfileInfo;
import com.chefkix.shared.event.XpRewardEvent;
import com.chefkix.shared.event.CookingXpKey;
import com.chefkix.social.api.PostProvider;
import com.chefkix.social.api.dto.RecentCookRequest;
import com.chefkix.social.post.controller.PostController;
import com.chefkix.social.post.entity.Post;
import com.chefkix.social.post.mapper.PostMapper;
import com.chefkix.social.post.repository.PostRepository;
import com.chefkix.social.post.service.PostService;
import com.chefkix.social.provider.PostProviderImpl;
import com.chefkix.support.CookingLinkXpProbe;
import com.chefkix.support.LoopbackMvcBridge;
import com.mongodb.client.MongoClients;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.time.LocalDateTime;
import java.time.ZoneOffset;
import java.util.Arrays;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.ConcurrentLinkedQueue;
import java.util.concurrent.CyclicBarrier;
import java.util.concurrent.Executor;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfSystemProperty;
import org.mapstruct.factory.Mappers;
import org.springframework.context.ApplicationEventPublisher;
import org.springframework.context.support.GenericApplicationContext;
import org.springframework.data.mongodb.core.MongoTemplate;
import org.springframework.data.mongodb.repository.support.MongoRepositoryFactory;
import org.springframework.data.repository.core.support.RepositoryComposition.RepositoryFragments;
import org.springframework.kafka.core.KafkaTemplate;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.test.util.ReflectionTestUtils;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.multipart;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;

/**
 * Opt-in, loopback-only integration. Every business document is stored in a fresh
 * synthetic database. Only moderation, profile presentation and Kafka transport
 * are controlled; repositories and reward processing use the real code.
 */
@EnabledIfSystemProperty(named = "cookReplayMongoPort", matches = "[0-9]{4,5}")
class CookingReplayMongoIntegrationTest {
    private static final String COOK = "cook-230";
    private static final String CREATOR = "creator-230";
    private static final String SESSION = "230000000000000000000001";
    private static final String RECIPE = "230000000000000000000002";

    @Test
    void lostCreateAndConcurrentLinkDeliverActualRewardOnce() throws Exception {
        int port = Integer.parseInt(System.getProperty("cookReplayMongoPort"));
        if (port <= 1024 || port == 27017 || port > 65535) {
            throw new IllegalArgumentException("Use a disposable non-default loopback Mongo port");
        }
        String database = "mission230_cook_replay_" + UUID.randomUUID().toString().replace("-", "");
        String bridgeFile = System.getProperty("mission230BridgeFile");
        boolean bridgeMode = bridgeFile != null && !bridgeFile.isBlank();
        try (var client = MongoClients.create("mongodb://127.0.0.1:" + port + "/?serverSelectionTimeoutMS=3000");
             var spring = new GenericApplicationContext()) {
            var mongo = new MongoTemplate(client, database);
            var factory = new MongoRepositoryFactory(mongo);
            var posts = factory.getRepository(PostRepository.class);
            var recipes = factory.getRepository(RecipeRepository.class,
                    RepositoryFragments.just(new RecipeRepositoryImpl(mongo)));
            var sessions = factory.getRepository(CookingSessionRepository.class,
                    RepositoryFragments.just(new CookingSessionRepositoryImpl(mongo)));
            var xp = new CookingLinkXpProbe(mongo);
            xp.seedProfile(COOK, 100.0);
            xp.seedProfile(CREATOR, 10.0);
            recipes.save(Recipe.builder().id(RECIPE).userId(CREATOR).title("Local test soup")
                    .status(RecipeStatus.PUBLISHED).xpReward(100).build());
            sessions.save(CookingSession.builder().id(SESSION).userId(COOK).recipeId(RECIPE)
                    .recipeTitle("Local test soup").status(SessionStatus.COMPLETED)
                    .completedAt(LocalDateTime.now(ZoneOffset.UTC)).baseXpAwarded(30.0)
                    .pendingXp(70.0).build());

            var moderation = mock(ContentModerationProvider.class);
            var createBarrier = new CyclicBarrier(2);
            when(moderation.moderate(anyString(), eq("post"))).thenAnswer(call -> {
                if (!bridgeMode) createBarrier.await(10, TimeUnit.SECONDS);
                return ContentModerationProvider.ModerationResult.approved();
            });
            var profiles = mock(ProfileProvider.class);
            when(profiles.getBasicProfile(COOK)).thenReturn(BasicProfileInfo.builder()
                    .userId(COOK).displayName("Local cook").build());
            @SuppressWarnings("unchecked")
            KafkaTemplate<String, Object> kafka = mock(KafkaTemplate.class);
            var events = new ConcurrentLinkedQueue<XpRewardEvent>();
            var linkBarrier = new CyclicBarrier(2);
            when(kafka.send(eq("xp-delivery"), any())).thenAnswer(call -> {
                XpRewardEvent event = call.getArgument(1);
                events.add(event);
                if (!bridgeMode && "LINKING_POST".equals(event.getSource())) {
                    linkBarrier.await(10, TimeUnit.SECONDS);
                }
                return CompletableFuture.completedFuture(null);
            });

            Map<Class<?>, Object> deps = new ConcurrentHashMap<>();
            deps.put(MongoTemplate.class, mongo);
            deps.put(PostRepository.class, posts);
            deps.put(RecipeRepository.class, recipes);
            deps.put(CookingSessionRepository.class, sessions);
            deps.put(PostMapper.class, Mappers.getMapper(PostMapper.class));
            deps.put(ProfileProvider.class, profiles);
            deps.put(ContentModerationProvider.class, moderation);
            deps.put(KafkaTemplate.class, kafka);
            deps.put(Executor.class, (Executor) Runnable::run);
            deps.put(ApplicationEventPublisher.class, (ApplicationEventPublisher) event -> {});
            var postService = wire(PostService.class, deps);
            deps.put(PostService.class, postService);
            var postProvider = wire(PostProviderImpl.class, deps);
            deps.put(PostProvider.class, postProvider);
            var helper = wire(RecipeHelper.class, deps);
            deps.put(RecipeHelper.class, helper);
            var cookingService = wire(CookingSessionService.class, deps);
            deps.put(CookingSessionService.class, cookingService);
            var sessionProvider = wire(SessionProviderImpl.class, deps);
            ReflectionTestUtils.setField(postService, "sessionProvider", sessionProvider);

            spring.getBeanFactory().registerSingleton("postService", postService);
            spring.getBeanFactory().registerSingleton("cookingSessionService", cookingService);
            spring.refresh();
            MockMvc mvc = MockMvcBuilders.standaloneSetup(
                    new PostController(spring.getBean(PostService.class)),
                    new CookingSessionController(spring.getBean(CookingSessionService.class)))
                    .setControllerAdvice(new com.chefkix.shared.exception.GlobalExceptionHandler()).build();

            if (bridgeMode) {
                Path ready = Path.of(bridgeFile);
                Path done = Path.of(bridgeFile + ".done");
                if (!ready.isAbsolute() || Files.exists(ready) || Files.exists(done)) {
                    throw new IllegalArgumentException("Use a new absolute bridge readiness path");
                }
                try (var bridge = new LoopbackMvcBridge(mvc, COOK)) {
                    String info = new com.fasterxml.jackson.databind.ObjectMapper().writeValueAsString(Map.of(
                            "baseUrl", bridge.baseUrl(), "userId", COOK, "sessionId", SESSION, "recipeId", RECIPE));
                    Files.writeString(ready, info, StandardOpenOption.CREATE_NEW);
                    long deadline = System.nanoTime() + TimeUnit.SECONDS.toNanos(180);
                    while (!Files.exists(done) && System.nanoTime() < deadline) Thread.sleep(100);
                    if (!Files.exists(done)) throw new IllegalStateException("Browser bridge timed out");
                    assertThat(bridge.createRequests()).isEqualTo(1);
                    assertThat(posts.count()).isEqualTo(1);
                    int linkEvents = (int) events.stream().filter(e -> "LINKING_POST".equals(e.getSource())).count();
                    assertThat(linkEvents).isBetween(1, 2);
                    verifyStored(posts, sessions, xp, events, posts.findAll().getFirst().getId(), linkEvents);
                }
                return;
            }

            postService.createRecentCookPost(RecentCookRequest.builder().userId(COOK).sessionId(SESSION)
                    .recipeId(RECIPE).recipeTitle("Local test soup").displayName("Local cook").build());
            String automaticId = posts.findAll().getFirst().getId();
            assertThat(postService.getCookingPostIdentity(COOK, SESSION).postId()).isNull();
            assertThat(link(mvc, automaticId)).isEqualTo(404);

            try (var workers = Executors.newFixedThreadPool(2)) {
                var first = workers.submit(() -> create(mvc, "first draft"));
                var second = workers.submit(() -> create(mvc, "second draft"));
                // Discard the successful response body, as if the connection were lost
                // after the controller committed the insert.
                assertThat(List.of(first.get(20, TimeUnit.SECONDS), second.get(20, TimeUnit.SECONDS)))
                        .containsExactlyInAnyOrder(201, 409);
                assertThat(posts.count()).isEqualTo(1);
                Post original = posts.findAll().getFirst();
                String postId = original.getId();
                assertThat(postId).isEqualTo(automaticId);
                assertThat(original.getManualCookingPost()).isTrue();
                assertThat(original.getContent()).isIn("first draft", "second draft");
                String savedContent = original.getContent();

                var identity = asUser(COOK, () -> mvc.perform(get("/posts/cooking-session/{id}", SESSION)
                        .principal(principal(COOK)))
                        .andReturn().getResponse());
                assertThat(identity.getStatus()).isEqualTo(200);
                assertThat(identity.getContentAsString()).contains(postId, SESSION, COOK);
                assertThat(asUser("other", () -> mvc.perform(get("/posts/cooking-session/{id}", SESSION)
                        .principal(principal("other")))
                        .andReturn().getResponse().getStatus())).isEqualTo(404);
                assertThat(create(mvc, "conflicting draft")).isEqualTo(409);
                assertThat(posts.findById(postId).orElseThrow().getContent()).isEqualTo(savedContent);

                var link1 = workers.submit(() -> link(mvc, postId));
                var link2 = workers.submit(() -> link(mvc, postId));
                assertThat(List.of(link1.get(20, TimeUnit.SECONDS), link2.get(20, TimeUnit.SECONDS)))
                        .containsOnly(200);
                assertThat(link(mvc, postId)).isEqualTo(200);
                verifyStored(posts, sessions, xp, events, postId, 2);
                verifyCreditReadback(mvc, profiles, xp, postId);
            }
        }
    }

    private static void verifyCreditReadback(MockMvc mvc, ProfileProvider profiles, CookingLinkXpProbe xp,
            String postId) throws Exception {
        when(profiles.readCookingCredits(COOK, SESSION)).thenAnswer(call -> xp.readCredits(COOK, SESSION));
        var completion = XpRewardEvent.builder().userId(COOK).sessionId(SESSION).recipeId(RECIPE)
                .source("COOKING_SESSION").amount(30).build();
        completion.setEventId(CookingXpKey.of("COOKING_SESSION", COOK, SESSION));
        xp.deliver(completion);
        xp.deliver(completion);
        assertThat(xp.storedXp(COOK)).isEqualTo(165);
        var response = asUser(COOK, () -> mvc.perform(get("/cooking-sessions/{id}/xp-credit", SESSION)
                .param("postId", postId).principal(principal(COOK))).andReturn().getResponse());
        assertThat(response.getStatus()).isEqualTo(200);
        assertThat(response.getHeader("Cache-Control")).contains("no-store");
        var data = new com.fasterxml.jackson.databind.ObjectMapper().readTree(response.getContentAsString()).path("data");
        assertThat(data.path("sessionId").asText()).isEqualTo(SESSION);
        assertThat(data.path("postId").asText()).isEqualTo(postId);
        assertThat(data.path("cook").path("completion").path("state").asText()).isEqualTo("RECORDED");
        assertThat(data.path("cook").path("completion").path("creditedXp").asDouble()).isEqualTo(30);
        assertThat(data.path("cook").path("link").path("state").asText()).isEqualTo("RECORDED");
        assertThat(data.path("cook").path("link").path("creditedXp").asDouble()).isEqualTo(35);
        assertThat(response.getContentAsString()).doesNotContain("cookingXpReceipts", "cookingCreditAmounts", "CREATOR_BONUS");
        assertThat(asUser("other", () -> mvc.perform(get("/cooking-sessions/{id}/xp-credit", SESSION)
                .param("postId", postId).principal(principal("other"))).andReturn().getResponse().getStatus())).isEqualTo(403);
    }

    private static void verifyStored(PostRepository posts, CookingSessionRepository sessions,
            CookingLinkXpProbe xp, ConcurrentLinkedQueue<XpRewardEvent> events, String postId, int deliveries) {
        assertThat(events).hasSize(deliveries * 2);
        assertThat(events.stream().filter(e -> "LINKING_POST".equals(e.getSource())).count()).isEqualTo(deliveries);
        assertThat(events.stream().filter(e -> "CREATOR_BONUS".equals(e.getSource())).count()).isEqualTo(deliveries);
        // Replay the actual producer objects, not reconstructed events.
        for (XpRewardEvent event : events) {
            boolean cookAward = "LINKING_POST".equals(event.getSource());
            assertThat(event.getUserId()).isEqualTo(cookAward ? COOK : CREATOR);
            assertThat(event.getSessionId()).isEqualTo(SESSION);
            assertThat(event.getEventId()).isEqualTo(CookingXpKey.of(event.getSource(), event.getUserId(), SESSION));
            assertThat(event.getAmount()).isEqualTo(cookAward ? 35.0 : 4.0);
            xp.deliver(event);
            xp.deliver(event);
        }
        assertThat(xp.storedXp(COOK)).isEqualTo(135.0);
        assertThat(xp.storedXp(CREATOR)).isEqualTo(14.0);
        assertThat(xp.storedReceipts(COOK)).containsExactly(CookingXpKey.of("LINKING_POST", COOK, SESSION));
        assertThat(xp.storedReceipts(CREATOR)).containsExactly(CookingXpKey.of("CREATOR_BONUS", CREATOR, SESSION));
        var storedSession = sessions.findById(SESSION).orElseThrow();
        assertThat(storedSession.getStatus()).isEqualTo(SessionStatus.POSTED);
        assertThat(storedSession.getPostId()).isEqualTo(postId);
        assertThat(storedSession.getPendingXp()).isZero();
        assertThat(storedSession.getRemainingXpAwarded()).isEqualTo(35.0);
        assertThat(posts.findById(postId).orElseThrow().getXpEarned()).isEqualTo(35.0);
        assertThat(posts.count()).isEqualTo(1);
    }

    private static int create(MockMvc mvc, String content) throws Exception {
        return asUser(COOK, () -> mvc.perform(multipart("/posts").param("content", content)
                .param("sessionId", SESSION).param("postType", "RECENT_COOK"))
                .andReturn().getResponse().getStatus());
    }

    private static int link(MockMvc mvc, String postId) throws Exception {
        return asUser(COOK, () -> mvc.perform(post("/cooking-sessions/{id}/link-post", SESSION)
                .contentType("application/json").content("{\"postId\":\"" + postId + "\"}"))
                .andReturn().getResponse().getStatus());
    }

    private static <T> T asUser(String user, java.util.concurrent.Callable<T> action) throws Exception {
        SecurityContextHolder.getContext().setAuthentication(principal(user));
        try {
            return action.call();
        } finally {
            SecurityContextHolder.clearContext();
        }
    }

    private static UsernamePasswordAuthenticationToken principal(String user) {
        return new UsernamePasswordAuthenticationToken(user, null, List.of());
    }

    // Unused constructor dependencies stay null so an unexpected external path fails.
    private static <T> T wire(Class<T> type, Map<Class<?>, Object> dependencies) throws Exception {
        var constructors = type.getConstructors();
        if (constructors.length != 1) throw new IllegalStateException("Unexpected constructor: " + type);
        var constructor = constructors[0];
        Object[] args = Arrays.stream(constructor.getParameterTypes()).map(dependencies::get).toArray();
        return type.cast(constructor.newInstance(args));
    }
}
