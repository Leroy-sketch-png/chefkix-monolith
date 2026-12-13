package com.chefkix.social.post.service;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.doThrow;
import static org.mockito.Mockito.doAnswer;
import static org.mockito.Mockito.lenient;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.multipart;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import com.chefkix.culinary.api.ContentModerationProvider;
import com.chefkix.culinary.api.RecipeProvider;
import com.chefkix.culinary.api.SessionProvider;
import com.chefkix.culinary.api.dto.SessionInfo;
import com.chefkix.identity.api.ProfileProvider;
import com.chefkix.identity.api.dto.BasicProfileInfo;
import com.chefkix.shared.event.PostDeletedEvent;
import com.chefkix.shared.exception.AppException;
import com.chefkix.shared.exception.ErrorCode;
import com.chefkix.shared.exception.GlobalExceptionHandler;
import com.chefkix.social.post.controller.PostController;
import com.chefkix.social.group.entity.Group;
import com.chefkix.social.group.enums.PrivacyType;
import com.chefkix.social.group.repository.GroupMemberRepository;
import com.chefkix.social.group.repository.GroupRepository;
import com.chefkix.social.post.dto.response.PostResponse;
import com.chefkix.social.post.dto.request.PostCreationRequest;
import com.chefkix.social.post.dto.request.PostUpdateRequest;
import com.chefkix.social.post.entity.Comment;
import com.chefkix.social.post.entity.Reply;
import com.chefkix.social.post.entity.Collection;
import com.chefkix.social.post.entity.Post;
import com.chefkix.social.post.enums.PostStatus;
import com.chefkix.social.post.enums.PostType;
import com.chefkix.social.post.repository.BattleVoteRepository;
import com.chefkix.social.post.repository.CollectionRepository;
import com.chefkix.social.post.repository.CommentLikeRepository;
import com.chefkix.social.post.repository.CommentRepository;
import com.chefkix.social.post.repository.PlateRatingRepository;
import com.chefkix.social.post.repository.PollVoteRepository;
import com.chefkix.social.post.repository.PostLikeRepository;
import com.chefkix.social.post.repository.PostRepository;
import com.chefkix.social.post.repository.PostSaveRepository;
import com.chefkix.social.post.repository.ReplyLikeRepository;
import com.chefkix.social.post.repository.ReplyRepository;
import com.chefkix.social.post.repository.ReportRepository;
import com.chefkix.social.post.repository.TasteProfileRedisRepository;
import com.chefkix.social.post.mapper.PostMapper;
import com.chefkix.social.post.policy.TrendingPolicy;
import com.chefkix.social.policy.BlockedContentPolicy;
import com.chefkix.shared.util.UploadImageFile;
import java.time.Instant;
import java.util.ArrayList;
import java.util.List;
import java.util.Optional;
import java.util.concurrent.Executor;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.ArgumentCaptor;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.context.ApplicationEventPublisher;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.PageImpl;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.mongodb.core.MongoTemplate;
import org.springframework.data.mongodb.core.query.Query;
import org.springframework.kafka.core.KafkaTemplate;
import org.springframework.mock.web.MockMultipartFile;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;

@ExtendWith(MockitoExtension.class)
class PostServiceTest {

    @Mock
    private PostMapper postMapper;
    @Mock
    private PostRepository postRepository;
    @Mock
    private PostLikeRepository postLikeRepository;
    @Mock
    private PostSaveRepository postSaveRepository;
    @Mock
    private PollVoteRepository pollVoteRepository;
    @Mock
    private PlateRatingRepository plateRatingRepository;
    @Mock
    private BattleVoteRepository battleVoteRepository;
    @Mock
    private CommentRepository commentRepository;
    @Mock
    private ReplyRepository replyRepository;
    @Mock
    private CommentLikeRepository commentLikeRepository;
    @Mock
    private ReplyLikeRepository replyLikeRepository;
    @Mock
    private CollectionRepository collectionRepository;
    @Mock
    private ReportRepository reportRepository;
    @Mock
    private MongoTemplate mongoTemplate;
    @Mock
    private GroupRepository groupRepository;
    @Mock
    private GroupMemberRepository groupMemberRepository;
    @Mock
    private KafkaTemplate<String, Object> kafkaTemplate;
    @Mock
    private ApplicationEventPublisher eventPublisher;
    @Mock
    private UploadImageFile uploadImageFile;
    @Mock
    private ProfileProvider profileProvider;
    @Mock
    private SessionProvider sessionProvider;
    @Mock
    private ContentModerationProvider contentModerationProvider;
    @Mock
    private RecipeProvider recipeProvider;
    @Mock
    private Executor taskExecutor;
        @Mock
        private TasteProfileRedisRepository tasteProfileRedisRepository;
    @Mock
    private BlockedContentPolicy blockedContentPolicy;

    @InjectMocks
    private PostService postService;

    @BeforeEach
    void setUp() {
        lenient().when(blockedContentPolicy.invisibleUserIds(any())).thenReturn(List.of());
        SecurityContextHolder.getContext().setAuthentication(
                new UsernamePasswordAuthenticationToken("user-1", "password"));
    }

    @AfterEach
    void tearDown() {
        SecurityContextHolder.clearContext();
    }

    @Test
    void deletePostRemovesCollectionAndReportReferencesBeforePublishingDeleteEvent() {
        String postId = "post-1";
        Post post = Post.builder()
                .id(postId)
                .userId("user-1")
                .build();
        Collection collection = Collection.builder()
                .id("collection-1")
                .userId("user-2")
                .postIds(new ArrayList<>(List.of(postId, "post-2")))
                .recipeIds(new ArrayList<>(List.of("recipe-1", "recipe-2")))
                .itemCount(4)
                .build();

        when(postRepository.findById(postId)).thenReturn(Optional.of(post));
        when(commentRepository.findByPostId(postId)).thenReturn(List.of());
        when(collectionRepository.findAllByPostIdsContaining(postId)).thenReturn(List.of(collection));

        postService.deletePost(SecurityContextHolder.getContext().getAuthentication(), postId);

        verify(postLikeRepository).deleteAllByPostId(postId);
        verify(postSaveRepository).deleteAllByPostId(postId);
        verify(pollVoteRepository).deleteAllByPostId(postId);
        verify(plateRatingRepository).deleteAllByPostId(postId);
        verify(battleVoteRepository).deleteAllByPostId(postId);
        verify(commentRepository).deleteAllByPostId(postId);
        verify(collectionRepository).saveAll(List.of(collection));
        verify(reportRepository).deleteAllByTargetTypeAndTargetId("post", postId);
        verify(postRepository).delete(post);
        verify(eventPublisher).publishEvent(any(Object.class));

        ArgumentCaptor<PostDeletedEvent> eventCaptor = ArgumentCaptor.forClass(PostDeletedEvent.class);
        verify(kafkaTemplate).send(eq("post-deleted-delivery"), eventCaptor.capture());

        PostDeletedEvent emittedEvent = eventCaptor.getValue();
        assertThat(emittedEvent.getPostId()).isEqualTo(postId);
        assertThat(emittedEvent.getUserId()).isEqualTo("user-1");
        assertThat(collection.getPostIds()).containsExactly("post-2");
        assertThat(collection.getItemCount()).isEqualTo(3);
        assertThat(collection.getUpdatedAt()).isNotNull();
    }

    @Test
    void deletePostCascadesCommentsRepliesAndModerationReports() {
        String postId = "post-1";
        Post post = Post.builder()
                .id(postId)
                .userId("user-1")
                .build();
        Comment comment1 = Comment.builder().id("comment-1").postId(postId).build();
        Comment comment2 = Comment.builder().id("comment-2").postId(postId).build();
        Reply reply1 = Reply.builder().id("reply-1").parentCommentId("comment-1").build();

        when(postRepository.findById(postId)).thenReturn(Optional.of(post));
        when(commentRepository.findByPostId(postId)).thenReturn(List.of(comment1, comment2));
        when(replyRepository.findByParentCommentIdIn(List.of("comment-1", "comment-2"))).thenReturn(List.of(reply1));
        when(collectionRepository.findAllByPostIdsContaining(postId)).thenReturn(List.of());

        postService.deletePost(SecurityContextHolder.getContext().getAuthentication(), postId);

        verify(replyLikeRepository).deleteAllByReplyIdIn(List.of("reply-1"));
        verify(replyRepository).deleteAllByParentCommentIdIn(List.of("comment-1", "comment-2"));
        verify(commentLikeRepository).deleteAllByCommentIdIn(List.of("comment-1", "comment-2"));
        verify(reportRepository).deleteAllByTargetTypeAndTargetIdIn("comment", List.of("comment-1", "comment-2"));
        verify(commentRepository).deleteAllByPostId(postId);
        verify(reportRepository).deleteAllByTargetTypeAndTargetId("post", postId);
        verify(postRepository).delete(post);
        verify(kafkaTemplate).send(eq("post-deleted-delivery"), any(PostDeletedEvent.class));
    }

    @Test
    void deletePostRejectsUnauthorizedUser() {
        String postId = "post-1";
        Post post = Post.builder()
                .id(postId)
                .userId("user-other")
                .build();

        when(postRepository.findById(postId)).thenReturn(Optional.of(post));

        assertThatThrownBy(() -> postService.deletePost(SecurityContextHolder.getContext().getAuthentication(), postId))
                .isInstanceOf(AppException.class)
                .hasMessageContaining(ErrorCode.DO_NOT_HAVE_PERMISSION.getMessage());

        verify(postRepository, never()).delete(any(Post.class));
        verify(kafkaTemplate, never()).send(any(), any());
        verify(reportRepository, never()).deleteAllByTargetTypeAndTargetId(any(), any());
    }

    @Test
    void deletePostThrowsWhenPostNotFound() {
        String postId = "non-existent-post";

        when(postRepository.findById(postId)).thenReturn(Optional.empty());

        assertThatThrownBy(() -> postService.deletePost(SecurityContextHolder.getContext().getAuthentication(), postId))
                .isInstanceOf(AppException.class)
                .hasMessageContaining(ErrorCode.POST_NOT_FOUND.getMessage());

        verify(postRepository, never()).delete(any(Post.class));
        verify(kafkaTemplate, never()).send(any(), any());
    }

    @Test
    void deletePostHandlesEmptyCollectionsAndCommentsCleanly() {
        String postId = "post-1";
        Post post = Post.builder()
                .id(postId)
                .userId("user-1")
                .build();

        when(postRepository.findById(postId)).thenReturn(Optional.of(post));
        when(commentRepository.findByPostId(postId)).thenReturn(List.of());
        when(collectionRepository.findAllByPostIdsContaining(postId)).thenReturn(List.of());

        postService.deletePost(SecurityContextHolder.getContext().getAuthentication(), postId);

        verify(commentRepository).deleteAllByPostId(postId);
        verify(replyRepository, never()).deleteAllByParentCommentIdIn(any());
        verify(collectionRepository, never()).saveAll(any());
        verify(postRepository).delete(post);
        verify(kafkaTemplate).send(eq("post-deleted-delivery"), any(PostDeletedEvent.class));
    }

    @Test
    void updatePostRejectsBlockedContentBeforeSaving() {
        String postId = "post-1";
        Post post = Post.builder()
                .id(postId)
                .userId("user-1")
                .content("original content")
                .createdAt(Instant.now().minusSeconds(600))
                .build();
        PostUpdateRequest request = PostUpdateRequest.builder()
                .content("blocked content")
                .build();

        when(postRepository.findById(postId)).thenReturn(Optional.of(post));
        when(contentModerationProvider.moderate("blocked content", "post"))
                .thenReturn(new ContentModerationProvider.ModerationResult(
                        "block", "harmful", "high", 0.99, "blocked by moderation"));

        assertThatThrownBy(() -> postService.updatePost(postId, request))
                .isInstanceOf(AppException.class);

        assertThat(post.getContent()).isEqualTo("original content");
        verify(postRepository, never()).save(any(Post.class));
        verify(eventPublisher, never()).publishEvent(any(Object.class));
    }

    @Test
    void photoOnlyCookPostAcceptsMultipartAndKeepsSessionAndZeroXp() throws Exception {
        var photo = new MockMultipartFile("photoUrls", "dish.png", "image/png",
                java.util.Base64.getDecoder().decode(
                        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMB/6VXqGQAAAAASUVORK5CYII="));
        doAnswer(call -> {
            call.<Runnable>getArgument(0).run();
            return null;
        }).when(taskExecutor).execute(any());
        when(uploadImageFile.uploadImageFile(any())).thenReturn("https://example.test/dish.png");
        when(profileProvider.getBasicProfile("user-1"))
                .thenReturn(BasicProfileInfo.builder().userId("user-1").build());
        when(sessionProvider.getSession("session-1"))
                .thenReturn(SessionInfo.builder().id("session-1").userId("user-1").recipeId("recipe-1").build());
        when(postMapper.toPost(any())).thenAnswer(call ->
                Post.builder().content(call.<PostCreationRequest>getArgument(0).getContent()).build());
        when(postRepository.save(any(Post.class))).thenAnswer(call -> {
            Post post = call.getArgument(0);
            post.setId("post-1");
            return post;
        });
        when(postMapper.toPostResponse(any(Post.class))).thenAnswer(call -> {
            Post post = call.getArgument(0);
            return PostResponse.builder().id(post.getId()).sessionId(post.getSessionId())
                    .photoUrls(post.getPhotoUrls()).xpEarned(post.getXpEarned()).build();
        });

        var mvc = MockMvcBuilders.standaloneSetup(new PostController(postService))
                .setControllerAdvice(new GlobalExceptionHandler()).build();
        mvc.perform(multipart("/posts").file(photo).param("content", "")
                        .param("postType", "RECENT_COOK").param("sessionId", "session-1"))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.data.id").value("post-1"))
                .andExpect(jsonPath("$.data.sessionId").value("session-1"))
                .andExpect(jsonPath("$.data.photoUrls[0]").value("https://example.test/dish.png"))
                .andExpect(jsonPath("$.data.xpEarned").value(0.0));

        verify(contentModerationProvider, never()).moderate(any(), any());
        verify(postRepository).save(any(Post.class));
    }

    @Test
    void blankMultipartPostWithoutNonemptyPhotoIsRejectedBeforeIo() throws Exception {
        var mvc = MockMvcBuilders.standaloneSetup(new PostController(postService))
                .setControllerAdvice(new GlobalExceptionHandler()).build();
        mvc.perform(multipart("/posts").param("content", "   ")).andExpect(status().isBadRequest());
        mvc.perform(multipart("/posts")
                        .file(new MockMultipartFile("photoUrls", "empty.png", "image/png", new byte[0]))
                        .param("content", ""))
                .andExpect(status().isBadRequest());
        mvc.perform(multipart("/posts")
                        .file(new MockMultipartFile("photoUrls", "dish.jpg", "image/jpeg", new byte[] {1}))
                        .param("content", "x".repeat(5001)))
                .andExpect(status().isBadRequest());
        verify(uploadImageFile, never()).uploadImageFile(any());
        verify(postRepository, never()).save(any(Post.class));
    }

    @Test
    void createPersonalPostRejectsFlaggedContentBeforeSaving() {
        String content = "ambiguous cooking caption";
        PostCreationRequest request = PostCreationRequest.builder()
                .content(content)
                .build();

        when(contentModerationProvider.moderate(content, "post"))
                .thenReturn(new ContentModerationProvider.ModerationResult(
                        "flag", "off_topic", "medium", 0.5, "Manual review required"));

        assertThatThrownBy(() -> postService.createPersonalPost(request, "user-1"))
                .isInstanceOf(AppException.class);

        verify(postRepository, never()).save(any(Post.class));
        verify(kafkaTemplate, never()).send(eq("post-delivery"), any());
    }

    @Test
    void createGroupPostRejectsFlaggedContentBeforeUploadingOrPersisting() throws Exception {
        String groupId = "group-1";
        String content = "ambiguous group caption";
        var photo = new MockMultipartFile("photoUrls", "dish.jpg", "image/jpeg", new byte[] {1, 2, 3});
        when(groupMemberRepository.existsByGroupIdAndUserId(groupId, "user-1")).thenReturn(true);
        when(contentModerationProvider.moderate(content, "post"))
                .thenReturn(new ContentModerationProvider.ModerationResult(
                        "flag", "off_topic", "medium", 0.5, "Manual review required"));

        var mvc = MockMvcBuilders.standaloneSetup(new PostController(postService))
                .setControllerAdvice(new GlobalExceptionHandler()).build();
        mvc.perform(multipart("/posts/groups/{groupId}/posts", groupId).file(photo).param("content", content))
                .andExpect(result -> assertThat(result.getResolvedException())
                        .isInstanceOfSatisfying(AppException.class,
                                error -> assertThat(error.getErrorCode()).isEqualTo(ErrorCode.CONTENT_MODERATION_FAILED)));

        verify(uploadImageFile, never()).uploadImageFile(any());
        verify(profileProvider, never()).getBasicProfile(any());
        verify(postRepository, never()).save(any(Post.class));
        verify(kafkaTemplate, never()).send(eq("post-delivery"), any());
        verify(eventPublisher, never()).publishEvent(any(Object.class));
    }

    @Test
    void getGroupPostsReturnsScopedPostsForAuthorizedViewer() {
        String groupId = "group-1";
        String currentUserId = "user-1";
        var pageable = PageRequest.of(0, 10);

        Group group = Group.builder()
                .id(groupId)
                .privacyType(PrivacyType.PUBLIC)
                .build();
        Post post = Post.builder()
                .id("post-1")
                .groupId(groupId)
                .postType(PostType.GROUP)
                .status(PostStatus.ACTIVE)
                .build();
        PostResponse response = new PostResponse();
        response.setId(post.getId());
        response.setPostType(PostType.GROUP);

        when(groupRepository.findById(groupId)).thenReturn(Optional.of(group));
        when(groupMemberRepository.findByGroupIdAndUserId(groupId, currentUserId)).thenReturn(Optional.empty());
        when(blockedContentPolicy.invisibleUserIds(currentUserId)).thenReturn(List.of());
        when(mongoTemplate.find(any(Query.class), eq(Post.class))).thenReturn(List.of(post));
        when(mongoTemplate.count(any(Query.class), eq(Post.class))).thenReturn(1L);
        when(postMapper.toPostResponse(post)).thenReturn(response);
        when(postLikeRepository.findByUserIdAndPostIdIn(currentUserId, List.of(post.getId()))).thenReturn(List.of());
        when(postSaveRepository.findByUserIdAndPostIdIn(currentUserId, List.of(post.getId()))).thenReturn(List.of());

        var result = postService.getGroupPosts(groupId, pageable, currentUserId);

        assertThat(result.getContent()).hasSize(1);
        assertThat(result.getContent().getFirst().getId()).isEqualTo(post.getId());
        verify(mongoTemplate).find(any(Query.class), eq(Post.class));
    }

    @Test
    void getGroupPostsRejectsPrivateGroupVisitorsWithoutActiveMembership() {
        String groupId = "group-1";
        String currentUserId = "user-1";
        var pageable = PageRequest.of(0, 10);

        Group group = Group.builder()
                .id(groupId)
                .privacyType(PrivacyType.PRIVATE)
                .build();

        when(groupRepository.findById(groupId)).thenReturn(Optional.of(group));
        when(groupMemberRepository.findByGroupIdAndUserId(groupId, currentUserId)).thenReturn(Optional.empty());

        assertThatThrownBy(() -> postService.getGroupPosts(groupId, pageable, currentUserId))
                .isInstanceOf(AppException.class);

        verify(mongoTemplate, never()).find(any(Query.class), eq(Post.class));
    }

    @Test
    void globalFeedExcludesInvisibleAuthorsBeforePaginationAndCount() {
        var pageable = PageRequest.of(0, 5);
        when(blockedContentPolicy.invisibleUserIds("viewer"))
                .thenReturn(List.of("blocked-author", "blocking-author"));
        when(mongoTemplate.find(any(Query.class), eq(Post.class))).thenReturn(List.of());
        when(mongoTemplate.count(any(Query.class), eq(Post.class))).thenReturn(0L);

        postService.getAllPosts(0, pageable, "viewer");

        ArgumentCaptor<Query> queries = ArgumentCaptor.forClass(Query.class);
        verify(mongoTemplate, org.mockito.Mockito.times(1)).find(queries.capture(), eq(Post.class));
        var userIdCriteria = queries.getValue().getQueryObject()
                .get("userId", org.bson.Document.class);
        assertThat(userIdCriteria.getList("$nin", String.class))
                .containsExactlyInAnyOrder("blocked-author", "blocking-author");
        ArgumentCaptor<Query> countQuery = ArgumentCaptor.forClass(Query.class);
        verify(mongoTemplate).count(countQuery.capture(), eq(Post.class));
        assertThat(countQuery.getValue().getQueryObject().get("userId", org.bson.Document.class))
                .isEqualTo(userIdCriteria);
    }

    @Test
    void directPostReadDoesNotMapBlockedAuthorsContent() {
        Post post = Post.builder().id("post-1").userId("blocked-author").build();
        when(postRepository.findById("post-1")).thenReturn(Optional.of(post));
        doThrow(new AppException(com.chefkix.shared.exception.ErrorCode.POST_NOT_FOUND))
                .when(blockedContentPolicy).requireVisible("viewer", "blocked-author");

        assertThatThrownBy(() -> postService.getPostById("post-1", "viewer"))
                .isInstanceOf(AppException.class);

        verify(postMapper, never()).toPostResponse(post);
    }

    @Test
    void postShareDetailRejectsInvisibleAuthor() {
        Post post = Post.builder().id("post-1").userId("blocked-author").build();
        when(postRepository.findById("post-1")).thenReturn(Optional.of(post));
        doThrow(new AppException(com.chefkix.shared.exception.ErrorCode.POST_NOT_FOUND))
                .when(blockedContentPolicy).requireVisible("viewer", "blocked-author");

        assertThatThrownBy(() -> postService.getPostDetail("post-1", "viewer"))
                .isInstanceOf(AppException.class);
    }

    @Test
    void blockedPostInteractionsRejectBeforeAnyMutationOrEvent() {
        Post post = Post.builder().id("post-1").userId("blocked-author").build();
        when(postRepository.findById("post-1")).thenReturn(Optional.of(post));
        when(postLikeRepository.existsByPostIdAndUserId("post-1", "user-1"))
                .thenReturn(false, true);
        doThrow(new AppException(ErrorCode.POST_NOT_FOUND))
                .when(blockedContentPolicy).requireVisible("user-1", "blocked-author");

        assertThatThrownBy(() -> postService.toggleLike("post-1"))
                .isInstanceOf(AppException.class);
        assertThatThrownBy(() -> postService.toggleLike("post-1"))
                .isInstanceOf(AppException.class);
        assertThatThrownBy(() -> postService.toggleSave("post-1"))
                .isInstanceOf(AppException.class);
        assertThatThrownBy(() -> postService.votePoll("post-1", "A", "user-1"))
                .isInstanceOf(AppException.class);
        assertThatThrownBy(() -> postService.ratePlate("post-1", "FIRE", "user-1"))
                .isInstanceOf(AppException.class);
        assertThatThrownBy(() -> postService.voteBattle("post-1", "A"))
                .isInstanceOf(AppException.class);

        verify(postLikeRepository, never()).save(any());
        verify(postLikeRepository, never()).delete(any());
        verify(postSaveRepository, never()).save(any());
        verify(postSaveRepository, never()).deleteByPostIdAndUserId(any(), any());
        verify(pollVoteRepository, never()).save(any());
        verify(pollVoteRepository, never()).delete(any());
        verify(plateRatingRepository, never()).save(any());
        verify(plateRatingRepository, never()).delete(any());
        verify(battleVoteRepository, never()).save(any());
        verify(battleVoteRepository, never()).delete(any());
        verify(mongoTemplate, never()).updateFirst(any(), any(), eq(Post.class));
        verify(kafkaTemplate, never()).send(any(), any());
        verify(eventPublisher, never()).publishEvent(any());
        verify(tasteProfileRedisRepository, never()).evict(any());
    }

    @Test
    void getAllPostsForYouBuildsCandidateQueryAgainstStatusFieldOnly() {
        String currentUserId = "user-1";
        var pageable = PageRequest.of(0, 10);
        Post candidate = Post.builder()
                .id("candidate-1")
                .userId("chef-2")
                .postType(PostType.PERSONAL)
                .status(PostStatus.ACTIVE)
                .tags(List.of("ramen"))
                .createdAt(java.time.Instant.now())
                .hotScore(12.0)
                .build();
        PostResponse response = new PostResponse();
        response.setId(candidate.getId());
        response.setPostType(PostType.PERSONAL);

        when(mongoTemplate.find(any(Query.class), eq(com.chefkix.social.post.entity.PostLike.class))).thenReturn(List.of());
        when(mongoTemplate.find(any(Query.class), eq(com.chefkix.social.post.entity.PostSave.class))).thenReturn(List.of());
        when(tasteProfileRedisRepository.find(currentUserId)).thenReturn(Optional.empty());
        when(profileProvider.getUserPreferences(currentUserId)).thenReturn(List.of("ramen"));
        when(profileProvider.getBehavioralPostWeights(currentUserId)).thenReturn(java.util.Collections.emptyMap());
        when(profileProvider.getRecentSearchQueries(currentUserId)).thenReturn(List.of());
        when(mongoTemplate.find(any(Query.class), eq(Post.class))).thenReturn(List.of(candidate));
        when(postMapper.toPostResponse(candidate)).thenReturn(response);
        when(postLikeRepository.findByUserIdAndPostIdIn(currentUserId, List.of(candidate.getId()))).thenReturn(List.of());
        when(postSaveRepository.findByUserIdAndPostIdIn(currentUserId, List.of(candidate.getId()))).thenReturn(List.of());

        Page<PostResponse> result = postService.getAllPosts(2, pageable, currentUserId);

        ArgumentCaptor<Query> queryCaptor = ArgumentCaptor.forClass(Query.class);
        verify(mongoTemplate).find(queryCaptor.capture(), eq(Post.class));

        assertThat(result.getContent()).hasSize(1);
        assertThat(queryCaptor.getValue().getQueryObject().containsKey("status")).isTrue();
        assertThat(queryCaptor.getValue().getQueryObject().containsKey("postStatus")).isFalse();
    }

    @Test
    void getAllPostsTrendingUsesTheMaintainedScoreWindowForResultsAndCount() {
        var pageable = PageRequest.of(0, 10);
        Instant before = Instant.now();

        when(mongoTemplate.find(any(Query.class), eq(Post.class))).thenReturn(List.of());
        when(mongoTemplate.count(any(Query.class), eq(Post.class))).thenReturn(0L);

        postService.getAllPosts(1, pageable, null);
        Instant after = Instant.now();

        ArgumentCaptor<Query> findQuery = ArgumentCaptor.forClass(Query.class);
        ArgumentCaptor<Query> countQuery = ArgumentCaptor.forClass(Query.class);
        verify(mongoTemplate).find(findQuery.capture(), eq(Post.class));
        verify(mongoTemplate).count(countQuery.capture(), eq(Post.class));

        assertTrendingCutoff(findQuery.getValue(), before, after);
        assertTrendingCutoff(countQuery.getValue(), before, after);
    }

    @Test
    void getAllPostsLatestKeepsTheAllTimeContentTail() {
        var pageable = PageRequest.of(0, 10);

        when(mongoTemplate.find(any(Query.class), eq(Post.class))).thenReturn(List.of());
        when(mongoTemplate.count(any(Query.class), eq(Post.class))).thenReturn(0L);

        postService.getAllPosts(0, pageable, null);

        ArgumentCaptor<Query> findQuery = ArgumentCaptor.forClass(Query.class);
        ArgumentCaptor<Query> countQuery = ArgumentCaptor.forClass(Query.class);
        verify(mongoTemplate).find(findQuery.capture(), eq(Post.class));
        verify(mongoTemplate).count(countQuery.capture(), eq(Post.class));

        assertThat(findQuery.getValue().getQueryObject()).doesNotContainKey("createdAt");
        assertThat(countQuery.getValue().getQueryObject()).doesNotContainKey("createdAt");
    }

    @Test
    void getFollowingFeedTrendingUsesTheMaintainedScoreWindowForResultsAndCount() {
        var pageable = PageRequest.of(0, 10);
        Instant before = Instant.now();

        when(profileProvider.getFollowingIds("user-1")).thenReturn(List.of("chef-2"));
        when(mongoTemplate.find(any(Query.class), eq(Post.class))).thenReturn(List.of());
        when(mongoTemplate.count(any(Query.class), eq(Post.class))).thenReturn(0L);

        postService.getFollowingFeed(1, pageable, "user-1");
        Instant after = Instant.now();

        ArgumentCaptor<Query> findQuery = ArgumentCaptor.forClass(Query.class);
        ArgumentCaptor<Query> countQuery = ArgumentCaptor.forClass(Query.class);
        verify(mongoTemplate).find(findQuery.capture(), eq(Post.class));
        verify(mongoTemplate).count(countQuery.capture(), eq(Post.class));

        assertTrendingCutoff(findQuery.getValue(), before, after);
        assertTrendingCutoff(countQuery.getValue(), before, after);
    }

    private void assertTrendingCutoff(Query query, Instant before, Instant after) {
        Object createdAtCriteria = query.getQueryObject().get("createdAt");
        assertThat(createdAtCriteria).isInstanceOf(org.bson.Document.class);

        Object cutoff = ((org.bson.Document) createdAtCriteria).get("$gte");
        assertThat(cutoff).isInstanceOf(Instant.class);
        assertThat((Instant) cutoff)
                .isBetween(
                        TrendingPolicy.cutoff(before),
                        TrendingPolicy.cutoff(after));
    }
}
