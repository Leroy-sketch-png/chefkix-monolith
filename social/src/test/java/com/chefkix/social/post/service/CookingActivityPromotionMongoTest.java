package com.chefkix.social.post.service;

import com.chefkix.culinary.api.ContentModerationProvider;
import com.chefkix.culinary.api.SessionProvider;
import com.chefkix.culinary.api.dto.SessionInfo;
import com.chefkix.identity.api.ProfileProvider;
import com.chefkix.identity.api.dto.BasicProfileInfo;
import com.chefkix.shared.exception.AppException;
import com.chefkix.shared.exception.ErrorCode;
import com.chefkix.social.api.dto.RecentCookRequest;
import com.chefkix.social.policy.BlockedContentPolicy;
import com.chefkix.social.post.dto.request.PostCreationRequest;
import com.chefkix.social.post.entity.Post;
import com.chefkix.social.post.enums.PostStatus;
import com.chefkix.social.post.enums.PostType;
import com.chefkix.social.post.mapper.PostMapper;
import com.chefkix.social.post.repository.PostRepository;
import com.mongodb.client.MongoClient;
import com.mongodb.client.MongoClients;
import java.time.Instant;
import java.util.Arrays;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.CyclicBarrier;
import java.util.concurrent.Executor;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfSystemProperty;
import org.mapstruct.factory.Mappers;
import org.springframework.context.ApplicationEventPublisher;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.mongodb.core.MongoTemplate;
import org.springframework.data.mongodb.core.query.Criteria;
import org.springframework.data.mongodb.core.query.Query;
import org.springframework.data.mongodb.core.query.Update;
import org.springframework.data.mongodb.repository.support.MongoRepositoryFactory;
import org.springframework.kafka.core.KafkaTemplate;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.times;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

/** Opt-in integration against a disposable loopback MongoDB, never a deployed service. */
@EnabledIfSystemProperty(named = "cookReplayMongoPort", matches = "[0-9]{4,5}")
class CookingActivityPromotionMongoTest {
    private static final String OWNER = "local-cook";
    private static final String RECIPE = "local-recipe";
    private MongoClient client;
    private MongoTemplate mongo;
    private PostRepository posts;
    private PostService service;
    private KafkaTemplate<String, Object> kafka;

    @BeforeEach
    @SuppressWarnings("unchecked")
    void setUp() throws Exception {
        int port = Integer.parseInt(System.getProperty("cookReplayMongoPort"));
        if (port <= 1024 || port == 27017 || port > 65535) throw new IllegalArgumentException("Use a disposable port");
        client = MongoClients.create("mongodb://127.0.0.1:" + port + "/?serverSelectionTimeoutMS=3000");
        mongo = new MongoTemplate(client, "mission235_" + UUID.randomUUID().toString().replace("-", ""));
        posts = new MongoRepositoryFactory(mongo).getRepository(PostRepository.class);
        var sessions = mock(SessionProvider.class);
        when(sessions.getSession(anyString())).thenAnswer(call -> SessionInfo.builder()
                .id(call.getArgument(0)).userId(OWNER).recipeId(RECIPE).recipeTitle("Local soup").build());
        var profiles = mock(ProfileProvider.class);
        when(profiles.getBasicProfile(OWNER)).thenReturn(BasicProfileInfo.builder().userId(OWNER).build());
        var moderation = mock(ContentModerationProvider.class);
        when(moderation.moderate(anyString(), eq("post"))).thenReturn(ContentModerationProvider.ModerationResult.approved());
        kafka = mock(KafkaTemplate.class);
        Map<Class<?>, Object> deps = new HashMap<>();
        deps.put(MongoTemplate.class, mongo);
        deps.put(PostRepository.class, posts);
        deps.put(PostMapper.class, Mappers.getMapper(PostMapper.class));
        deps.put(SessionProvider.class, sessions);
        deps.put(ProfileProvider.class, profiles);
        deps.put(ContentModerationProvider.class, moderation);
        deps.put(KafkaTemplate.class, kafka);
        deps.put(ApplicationEventPublisher.class, (ApplicationEventPublisher) event -> {});
        deps.put(BlockedContentPolicy.class, mock(BlockedContentPolicy.class));
        deps.put(Executor.class, (Executor) Runnable::run);
        var constructor = PostService.class.getConstructors()[0];
        service = (PostService) constructor.newInstance(Arrays.stream(constructor.getParameterTypes())
                .map(deps::get).toArray());
    }

    @AfterEach
    void close() {
        if (client != null) client.close();
    }

    private RecentCookRequest automatic(String session) {
        return RecentCookRequest.builder().userId(OWNER).sessionId(session).recipeId(RECIPE)
                .recipeTitle("Local soup").displayName("Local cook").build();
    }

    private void manual(String session, String content) {
        service.createPersonalPost(PostCreationRequest.builder().sessionId(session).content(content)
                .postType(PostType.RECIPE_REVIEW).reviewRating(4).build(), OWNER);
    }

    private void error(ErrorCode code, org.assertj.core.api.ThrowableAssert.ThrowingCallable action) {
        assertThatThrownBy(action).isInstanceOfSatisfying(AppException.class,
                e -> assertThat(e.getErrorCode()).isEqualTo(code));
    }

    @Test
    void promotesOnlyAfterManualShareAndPreservesEngagement() {
        String session = "auto-first";
        service.createRecentCookPost(automatic(session));
        Post auto = posts.findAll().getFirst();
        error(ErrorCode.POST_NOT_FOUND, () -> service.linkingResponse(auto.getId()));
        error(ErrorCode.POST_NOT_FOUND, () -> service.updatePostXpEarned(auto.getId(), 12));
        assertThat(service.getCookingPostIdentity(OWNER, session).postId()).isNull();
        mongo.updateFirst(Query.query(Criteria.where("id").is(auto.getId())), new Update().set("likes", 4), Post.class);
        manual(session, "My actual review");
        Post shared = posts.findById(auto.getId()).orElseThrow();
        assertThat(posts.count()).isEqualTo(1);
        assertThat(shared.getManualCookingPost()).isTrue();
        assertThat(shared.getPostType()).isEqualTo(PostType.RECIPE_REVIEW);
        assertThat(shared.getReviewRating()).isEqualTo(4);
        assertThat(shared.getContent()).isEqualTo("My actual review");
        assertThat(shared.getLikes()).isEqualTo(4);
        assertThat(service.linkingResponse(shared.getId()).getSessionId()).isEqualTo(session);
        error(ErrorCode.SESSION_ALREADY_LINKED, () -> manual(session, "Do not overwrite"));
        assertThat(posts.findById(shared.getId()).orElseThrow().getContent()).isEqualTo("My actual review");
        service.createRecentCookPost(automatic(session));
        verify(kafka, times(1)).send(eq("post-delivery"), any());
    }

    @Test
    void concurrentAutomaticAndManualWritesConverge() throws Exception {
        try (var workers = Executors.newFixedThreadPool(2)) {
            for (int i = 0; i < 12; i++) {
                String session = "race-" + i;
                var start = new CyclicBarrier(2);
                var auto = workers.submit(() -> { start.await(5, TimeUnit.SECONDS); service.createRecentCookPost(automatic(session)); return null; });
                var share = workers.submit(() -> { start.await(5, TimeUnit.SECONDS); manual(session, "Authored " + session); return null; });
                auto.get(15, TimeUnit.SECONDS);
                share.get(15, TimeUnit.SECONDS);
                var stored = posts.findAllByUserIdAndSessionIdAndGroupIdIsNullAndPostTypeIn(
                        OWNER, session, List.of(PostType.RECENT_COOK, PostType.RECIPE_REVIEW));
                assertThat(stored).hasSize(1);
                assertThat(stored.getFirst().getManualCookingPost()).isTrue();
                assertThat(stored.getFirst().getContent()).isEqualTo("Authored " + session);
            }
        }
        verify(kafka, times(12)).send(eq("post-delivery"), any());
    }

    @Test
    void xpUpdateCannotOverwriteEditsOrRecreateDeletedPosts() {
        manual("xp", "Original");
        Post post = posts.findAll().getFirst();
        Query byId = Query.query(Criteria.where("id").is(post.getId()));
        mongo.updateFirst(byId, new Update().set("content", "Edited").set("likes", 7), Post.class);
        service.updatePostXpEarned(post.getId(), 35);
        Post updated = posts.findById(post.getId()).orElseThrow();
        assertThat(updated.getContent()).isEqualTo("Edited");
        assertThat(updated.getLikes()).isEqualTo(7);
        assertThat(updated.getXpEarned()).isEqualTo(35);
        mongo.updateFirst(byId, new Update().set("status", PostStatus.DELETED), Post.class);
        error(ErrorCode.POST_NOT_FOUND, () -> service.updatePostXpEarned(post.getId(), 99));
        error(ErrorCode.POST_NOT_FOUND, () -> service.linkingResponse(post.getId()));
        posts.deleteById(post.getId());
        error(ErrorCode.POST_NOT_FOUND, () -> service.updatePostXpEarned(post.getId(), 99));
        assertThat(posts.count()).isZero();
    }

    @Test
    void legacyAutomaticActivityIsSuppressedWithoutRewritingHistory() {
        Instant now = Instant.now();
        posts.insert(Post.builder().id("legacy-auto").userId(OWNER).sessionId("legacy").recipeId(RECIPE)
                .postType(PostType.RECENT_COOK).manualCookingPost(false).createdAt(now).content("Automatic").build());
        posts.insert(Post.builder().id("legacy-review").userId(OWNER).sessionId("legacy").recipeId(RECIPE)
                .postType(PostType.RECIPE_REVIEW).manualCookingPost(null).hidden(true)
                .createdAt(now).content("Private review").build());
        assertThat(service.getAllPosts(0, PageRequest.of(0, 20), null).getContent()).isEmpty();
        assertThat(posts.findById("legacy-auto").orElseThrow().getContent()).isEqualTo("Automatic");
        assertThat(posts.findById("legacy-review").orElseThrow().getContent()).isEqualTo("Private review");
        assertThat(posts.count()).isEqualTo(2);
    }
}
