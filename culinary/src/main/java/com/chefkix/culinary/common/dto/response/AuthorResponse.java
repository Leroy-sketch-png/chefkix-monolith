package com.chefkix.culinary.common.dto.response;

import com.fasterxml.jackson.annotation.JsonIgnoreProperties;
import com.fasterxml.jackson.annotation.JsonProperty;
import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
@JsonIgnoreProperties(ignoreUnknown = true)
public class AuthorResponse {
    private String userId;
    private String type;
    private String username;
    private String displayName;
    private String avatarUrl;
    @JsonProperty("isVerified")
    private boolean verified;
}
