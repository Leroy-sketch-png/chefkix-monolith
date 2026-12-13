package com.chefkix.social.post.dto.request;

import com.chefkix.social.post.enums.PostType;
import jakarta.validation.constraints.AssertTrue;
import jakarta.validation.constraints.Size;
import lombok.*;
import lombok.experimental.FieldDefaults;
import org.springframework.util.StringUtils;
import org.springframework.web.multipart.MultipartFile;

import java.util.List;
import java.util.Objects;

@Data
@NoArgsConstructor
@AllArgsConstructor
@Builder
@FieldDefaults(level = AccessLevel.PRIVATE)
public class PostCreationRequest {
  @Size(max = 500) String avatarUrl;

  @Size(max = 5000, message = "Content must be at most 5000 characters")
  String content;

  @Size(max = 10, message = "Maximum 10 photos allowed")
  List<MultipartFile> photoUrls;

  @Size(max = 500) String videoUrl;

  @Size(max = 20, message = "Maximum 20 tags allowed")
  List<String> tags;
  
  @Size(max = 100) String sessionId;
  @Builder.Default
  Boolean isPrivateRecipe = false;

  @Size(max = 10, message = "Maximum 10 tagged users")
  List<String> taggedUserIds;

  @Builder.Default
  Boolean isHidden = false;

PostType postType;

  @Size(max = 500) String pollQuestion;
  @Size(max = 200) String pollOptionA;
  @Size(max = 200) String pollOptionB;

Integer reviewRating;

  @Size(max = 100) String battleRecipeIdA;
  @Size(max = 100) String battleRecipeIdB;

  @AssertTrue(message = "Post requires text or a nonempty photo")
  public boolean isContentOrPhotoPresent() {
    return StringUtils.hasText(content) || (photoUrls != null && photoUrls.stream()
        .filter(Objects::nonNull)
        .anyMatch(photo -> !photo.isEmpty()));
  }
}
