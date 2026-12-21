package com.chefkix.social.post.service;

import com.chefkix.culinary.api.ContentModerationProvider;
import com.chefkix.culinary.api.SessionProvider;
import com.chefkix.culinary.api.dto.SessionInfo;
import com.chefkix.identity.api.ProfileProvider;
import com.chefkix.identity.api.dto.BasicProfileInfo;
import com.chefkix.shared.exception.AppException;
import com.chefkix.shared.exception.ErrorCode;
import com.chefkix.social.post.controller.PostController;
import com.chefkix.social.group.repository.GroupMemberRepository;
import com.chefkix.social.post.dto.request.PostCreationRequest;
import com.chefkix.social.post.dto.response.PostResponse;
import com.chefkix.social.post.entity.Post;
import com.chefkix.social.post.enums.PostType;
import com.chefkix.social.post.mapper.PostMapper;
import com.chefkix.social.post.repository.PostRepository;
import com.mongodb.client.MongoClients;
import java.util.List;
import java.util.Optional;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.CyclicBarrier;
import java.util.concurrent.Executor;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicInteger;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfSystemProperty;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.context.ApplicationEventPublisher;
import org.springframework.dao.DuplicateKeyException;
import org.springframework.data.mongodb.core.MongoTemplate;
import org.springframework.data.mongodb.repository.support.MongoRepositoryFactory;
import org.springframework.kafka.core.KafkaTemplate;
import org.springframework.security.authentication.AnonymousAuthenticationToken;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.core.authority.SimpleGrantedAuthority;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;
import org.springframework.test.util.ReflectionTestUtils;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.doAnswer;
import static org.mockito.Mockito.doReturn;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@ExtendWith(MockitoExtension.class)
class CookingPostIdempotencyTest {
    private static final String OWNER = "cook-1";
    private static final String SESSION = "session-1";

    @Mock PostRepository posts;
    @Mock MongoTemplate mongoTemplate;
    @Mock PostMapper mapper;
    @Mock ProfileProvider profiles;
    @Mock SessionProvider sessions;
    @Mock ContentModerationProvider moderation;
    @Mock KafkaTemplate<String, Object> kafka;
    @Mock ApplicationEventPublisher events;
    @Mock Executor executor;
    @Mock GroupMemberRepository groupMembers;
    @InjectMocks PostService service;

    private void prepareSession() {
        when(sessions.getSession(SESSION)).thenReturn(SessionInfo.builder()
                .id(SESSION).userId(OWNER).recipeId("recipe-1").build());
    }

    private void prepareCreation() {
        prepareSession();
        when(profiles.getBasicProfile(OWNER)).thenReturn(BasicProfileInfo.builder().userId(OWNER).build());
        when(moderation.moderate("my meal", "post")).thenReturn(ContentModerationProvider.ModerationResult.approved());
        doAnswer(call -> { call.<Runnable>getArgument(0).run(); return null; }).when(executor).execute(any());
        when(mapper.toPost(any())).thenAnswer(call -> Post.builder()
                .content(call.<PostCreationRequest>getArgument(0).getContent()).build());
        when(mapper.toPostResponse(any())).thenAnswer(call -> {
            Post post = call.getArgument(0);
            return PostResponse.builder().id(post.getId()).sessionId(post.getSessionId()).build();
        });
    }

    private PostCreationRequest request(PostType type) {
        return PostCreationRequest.builder().content("my meal").sessionId(SESSION).postType(type)
                .reviewRating(type == PostType.RECIPE_REVIEW ? 4 : null).build();
    }

    private void assertError(ErrorCode code, org.assertj.core.api.ThrowableAssert.ThrowingCallable call) {
        assertThatThrownBy(call).isInstanceOfSatisfying(AppException.class,
                error -> assertThat(error.getErrorCode()).isEqualTo(code));
    }

    @Test
    void concurrentCreatesInsertOnceAndLostResponseReadsTheOriginalIdentity() throws Exception {
        prepareCreation();
        var stored = new ConcurrentHashMap<String, Post>();
        var barrier = new CyclicBarrier(2);
        var reads = new AtomicInteger();
        when(posts.findAllByUserIdAndSessionIdAndGroupIdIsNullAndPostTypeIn(eq(OWNER), eq(SESSION), any()))
                .thenAnswer(call -> {
                    List<Post> snapshot = List.copyOf(stored.values());
                    if (reads.incrementAndGet() <= 2) barrier.await(5, TimeUnit.SECONDS);
                    return snapshot;
                });
        when(posts.insert(any(Post.class))).thenAnswer(call -> {
            Post post = call.getArgument(0);
            if (stored.putIfAbsent(post.getId(), post) != null) throw new DuplicateKeyException("duplicate");
            return post;
        });

        try (var workers = Executors.newFixedThreadPool(2)) {
            var first = workers.submit(() -> createOrConflict(PostType.RECENT_COOK));
            var second = workers.submit(() -> createOrConflict(PostType.RECIPE_REVIEW));
            assertThat(List.of(first.get(10, TimeUnit.SECONDS), second.get(10, TimeUnit.SECONDS)))
                    .containsExactlyInAnyOrder(true, false);
        }
        assertThat(stored).hasSize(1);
        Post original = stored.values().iterator().next();
        assertThat(original.getManualCookingPost()).isTrue();
        assertThat(original.getId()).isEqualTo(CookingPostKey.forOwnerAndSession(OWNER, SESSION));
        var identity = service.getCookingPostIdentity(OWNER, SESSION);
        assertThat(identity.postId()).isEqualTo(original.getId());
        assertThat(identity.sessionId()).isEqualTo(SESSION);
        assertThat(identity.userId()).isEqualTo(OWNER);
        assertError(ErrorCode.SESSION_ALREADY_LINKED, () -> service.createPersonalPost(
                PostCreationRequest.builder().content("different draft").sessionId(SESSION)
                        .postType(PostType.RECENT_COOK).build(), OWNER));
        verify(kafka).send(eq("post-delivery"), any());
    }

    private boolean createOrConflict(PostType type) {
        try {
            service.createPersonalPost(request(type), OWNER);
            return true;
        } catch (AppException error) {
            assertThat(error.getErrorCode()).isEqualTo(ErrorCode.SESSION_ALREADY_LINKED);
            return false;
        }
    }

    @Test
    void readbackExcludesAutoAndRejectsUnknownOrDuplicateLegacyRecords() {
        prepareSession();
        var auto = post("auto", PostType.RECENT_COOK, false);
        var review = post("review", PostType.RECIPE_REVIEW, null);
        var unknown = post("unknown", PostType.RECENT_COOK, null);
        var manual = post("manual", PostType.RECENT_COOK, true);
        var malformed = post(null, PostType.RECENT_COOK, true);
        when(posts.findAllByUserIdAndSessionIdAndGroupIdIsNullAndPostTypeIn(eq(OWNER), eq(SESSION), any()))
                .thenReturn(List.of(auto, review), List.of(auto, unknown), List.of(review, manual),
                        List.of(auto), List.of(malformed));
        assertThat(service.getCookingPostIdentity(OWNER, SESSION).postId()).isEqualTo("review");
        assertError(ErrorCode.SESSION_ALREADY_LINKED, () -> service.getCookingPostIdentity(OWNER, SESSION));
        assertError(ErrorCode.SESSION_ALREADY_LINKED, () -> service.getCookingPostIdentity(OWNER, SESSION));
        var empty = service.getCookingPostIdentity(OWNER, SESSION);
        assertThat(empty.postId()).isNull();
        assertThat(empty.sessionId()).isEqualTo(SESSION);
        assertThat(empty.userId()).isEqualTo(OWNER);
        assertError(ErrorCode.SESSION_ALREADY_LINKED, () -> service.getCookingPostIdentity(OWNER, SESSION));
    }

    @Test
    void rejectsNonCookingTypesAndUnownedSessionsBeforeModerationOrInsert() {
        for (PostType type : List.of(PostType.PERSONAL, PostType.GROUP, PostType.QUICK, PostType.POLL,
                PostType.QUICK_TIP, PostType.RECIPE_BATTLE)) {
            assertError(ErrorCode.INVALID_INPUT, () -> service.createPersonalPost(request(type), OWNER));
        }
        assertError(ErrorCode.INVALID_INPUT, () -> service.createPersonalPost(
                PostCreationRequest.builder().postType(PostType.RECENT_COOK).build(), OWNER));
        when(sessions.getSession(SESSION)).thenReturn(SessionInfo.builder().id(SESSION).userId("other").build());
        assertError(ErrorCode.DO_NOT_HAVE_PERMISSION, () -> service.createPersonalPost(request(PostType.RECENT_COOK), OWNER));
        verify(moderation, never()).moderate(any(), any());
        verify(posts, never()).insert(any(Post.class));
    }

    @Test
    void routeRequiresAuthenticationAndRejectsOtherOwners() throws Exception {
        prepareSession();
        when(posts.findAllByUserIdAndSessionIdAndGroupIdIsNullAndPostTypeIn(eq(OWNER), eq(SESSION), any()))
                .thenReturn(List.of(post("post-1", PostType.RECENT_COOK, true)));
        var mvc = MockMvcBuilders.standaloneSetup(new PostController(service))
                .setControllerAdvice(new com.chefkix.shared.exception.GlobalExceptionHandler()).build();
        var owner = new UsernamePasswordAuthenticationToken(OWNER, "unused", List.of());
        var other = new UsernamePasswordAuthenticationToken("other", "unused", List.of());
        var anonymous = new AnonymousAuthenticationToken("key", "anonymous", List.of(new SimpleGrantedAuthority("ROLE_ANONYMOUS")));
        mvc.perform(get("/posts/cooking-session/{id}", SESSION).principal(owner))
                .andExpect(status().isOk()).andExpect(jsonPath("$.success").value(true))
                .andExpect(jsonPath("$.data.postId").value("post-1"))
                .andExpect(jsonPath("$.data.sessionId").value(SESSION))
                .andExpect(jsonPath("$.data.userId").value(OWNER));
        mvc.perform(get("/posts/cooking-session/{id}", SESSION).principal(other)).andExpect(status().isNotFound());
        mvc.perform(get("/posts/cooking-session/{id}", SESSION).principal(anonymous)).andExpect(status().isUnauthorized());
        mvc.perform(get("/posts/cooking-session/{id}", SESSION)).andExpect(status().isUnauthorized());
        verify(posts, never()).findAllByUserIdAndSessionIdAndGroupIdIsNullAndPostTypeIn(eq("other"), any(), any());
    }

    private Post post(String id, PostType type, Boolean manual) {
        return Post.builder().id(id).userId(OWNER).sessionId(SESSION).postType(type).manualCookingPost(manual).build();
    }

    @Test
    void keyIsStableScopedAndUnambiguous() {
        assertThat(CookingPostKey.forOwnerAndSession(OWNER, SESSION)).hasSize(24)
                .isEqualTo(CookingPostKey.forOwnerAndSession(OWNER, SESSION))
                .isNotEqualTo(CookingPostKey.forOwnerAndSession("other", SESSION));
        assertThat(CookingPostKey.forOwnerAndSession("ab", "c"))
                .isNotEqualTo(CookingPostKey.forOwnerAndSession("a", "bc"));
    }

    @Test
    void linkingRejectsAutomaticAmbiguousAndNonCookingPosts() {
        var manual = post("manual", PostType.RECENT_COOK, true);
        var review = post("review", PostType.RECIPE_REVIEW, null);
        var automatic = post("auto", PostType.RECENT_COOK, false);
        var ambiguous = post("legacy", PostType.RECENT_COOK, null);
        var personal = post("personal", PostType.PERSONAL, true);
        var group = post("group", PostType.RECENT_COOK, true);
        group.setGroupId("group-1");
        var noSession = post("no-session", PostType.RECENT_COOK, true);
        noSession.setSessionId(null);
        for (Post allowed : List.of(manual, review)) {
            when(posts.findById(allowed.getId())).thenReturn(Optional.of(allowed));
            var link = service.linkingResponse(allowed.getId());
            assertThat(link.getPostId()).isEqualTo(allowed.getId());
            assertThat(link.getSessionId()).isEqualTo(allowed.getSessionId());
            assertThat(link.getManualCookingPost()).isEqualTo(allowed.getManualCookingPost());
            assertThat(link.getPostType()).isEqualTo(allowed.getPostType().name());
        }
        for (Post denied : List.of(automatic, ambiguous, personal, group, noSession)) {
            when(posts.findById(denied.getId())).thenReturn(Optional.of(denied));
            assertError(ErrorCode.POST_NOT_FOUND, () -> service.linkingResponse(denied.getId()));
        }
    }

    @Test
    void ordinaryGroupSharingStillWorksWithoutASession() {
        when(groupMembers.existsByGroupIdAndUserId("group-1", OWNER)).thenReturn(true);
        when(moderation.moderate("my meal", "post")).thenReturn(ContentModerationProvider.ModerationResult.approved());
        when(profiles.getBasicProfile(OWNER)).thenReturn(BasicProfileInfo.builder().userId(OWNER).build());
        doAnswer(call -> { call.<Runnable>getArgument(0).run(); return null; }).when(executor).execute(any());
        when(mapper.toPost(any())).thenReturn(Post.builder().content("my meal").build());
        when(posts.save(any(Post.class))).thenAnswer(call -> {
            Post post = call.getArgument(0);
            post.setId("group-post");
            return post;
        });
        when(mapper.toPostResponse(any())).thenAnswer(call -> PostResponse.builder()
                .id(call.<Post>getArgument(0).getId()).build());
        var result = service.createGroupPost("group-1", PostCreationRequest.builder().content("my meal").build(), OWNER);
        assertThat(result.getId()).isEqualTo("group-post");
        verify(posts, never()).insert(any(Post.class));
        verify(sessions, never()).getSession(any());
    }

    @Test
    @EnabledIfSystemProperty(named = "cookPostTestMongoPort", matches = "[0-9]{4,5}")
    void realMongoConcurrentInsertDoesNotOverwrite() throws Exception {
        int port = Integer.parseInt(System.getProperty("cookPostTestMongoPort"));
        if (port <= 1024 || port == 27017 || port > 65535) throw new IllegalArgumentException("Use a disposable loopback port");
        String db = "ck_cook_post_" + UUID.randomUUID().toString().replace("-", "");
        try (var mongo = MongoClients.create("mongodb://127.0.0.1:" + port + "/?serverSelectionTimeoutMS=3000")) {
            try {
                var repository = new MongoRepositoryFactory(new MongoTemplate(mongo, db)).getRepository(PostRepository.class);
                ReflectionTestUtils.setField(service, "postRepository", repository);
                prepareCreation();
                var start = new CyclicBarrier(2);
                try (var workers = Executors.newFixedThreadPool(2)) {
                    var first = workers.submit(() -> { start.await(5, TimeUnit.SECONDS); return createOrConflict(PostType.RECENT_COOK); });
                    var second = workers.submit(() -> { start.await(5, TimeUnit.SECONDS); return createOrConflict(PostType.RECIPE_REVIEW); });
                    assertThat(List.of(first.get(15, TimeUnit.SECONDS), second.get(15, TimeUnit.SECONDS)))
                            .containsExactlyInAnyOrder(true, false);
                }
                assertThat(repository.count()).isEqualTo(1);
                var identity = service.getCookingPostIdentity(OWNER, SESSION);
                assertThat(identity.postId()).isEqualTo(CookingPostKey.forOwnerAndSession(OWNER, SESSION));
                var replacement = Post.builder().id(identity.postId()).content("must not overwrite").build();
                assertThatThrownBy(() -> repository.insert(replacement)).isInstanceOf(DuplicateKeyException.class);
                assertThat(repository.findById(identity.postId()).orElseThrow().getContent()).isEqualTo("my meal");
            } finally {
                mongo.getDatabase(db).drop();
            }
        }
    }
}
