package com.chefkix.identity.entity;

import java.time.Instant;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.List;
import java.util.HashSet;
import java.util.Set;
import lombok.*;
import lombok.experimental.FieldDefaults;
import org.springframework.data.annotation.*;
import org.springframework.data.mongodb.core.index.Indexed;
import org.springframework.data.mongodb.core.index.TextIndexed;
import org.springframework.data.mongodb.core.mapping.Document;
import org.springframework.format.annotation.DateTimeFormat;

@Data
@NoArgsConstructor
@AllArgsConstructor
@Builder
@FieldDefaults(level = AccessLevel.PRIVATE)
@Document(collection = "user_profiles")
public class UserProfile {

  @Id String id;

  /**
   */
  @Version Long version;

  @Indexed(unique = true) String userId;

  @TextIndexed(weight = 10)
  String displayName;
  @Indexed(unique = true) @TextIndexed(weight = 8)
  String username;
  @Indexed(unique = true) String email;
  @TextIndexed(weight = 5)
  String firstName;
  @TextIndexed(weight = 5)
  String lastName;
  String fullName;
  String phoneNumber;
  String avatarUrl;
  String coverImageUrl;
  @TextIndexed(weight = 3)
  String bio;
String accountType;
  /** Set only when the dedicated editorial identity is provisioned. */
  @com.fasterxml.jackson.annotation.JsonIgnore
  String editorialProvisioningVersion;
  String location;

  @DateTimeFormat(iso = DateTimeFormat.ISO.DATE)
  LocalDate dob;

  List<String> preferences;

  /** Null means the field was never recorded. An explicitly stored empty list is distinct. */
  List<String> allergenFlags;


  Statistics statistics;

  // Saved with statistics in the same versioned Mongo document.
  @com.fasterxml.jackson.annotation.JsonIgnore
  @Builder.Default
  Set<String> cookingXpReceipts = new HashSet<>();

  @com.fasterxml.jackson.annotation.JsonIgnore
  @Builder.Default
  List<CookingCreditAmount> cookingCreditAmounts = new ArrayList<>();

  List<Friendship> friends;

  @Builder.Default
  boolean verified = false;

  @CreatedDate Instant createdAt;

  @LastModifiedDate Instant updatedAt;
}
