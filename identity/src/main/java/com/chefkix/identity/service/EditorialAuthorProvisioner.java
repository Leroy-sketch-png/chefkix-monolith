package com.chefkix.identity.service;

import com.chefkix.identity.client.KeycloakAdminClient;
import com.chefkix.identity.dto.identity.UserCreationParam;
import com.chefkix.identity.dto.identity.TokenExchangeParam;
import com.chefkix.identity.entity.Statistics;
import com.chefkix.identity.entity.UserProfile;
import com.chefkix.identity.events.UserIndexEvent;
import com.chefkix.identity.repository.UserProfileRepository;
import java.net.URI;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import lombok.RequiredArgsConstructor;
import org.springframework.context.ApplicationEventPublisher;
import org.springframework.stereotype.Service;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.reactive.function.client.WebClientResponseException;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.security.oauth2.jwt.JwtDecoder;
import com.chefkix.shared.security.LocalEditorialAccess;

/** Internal provisioning primitive. No public endpoint or startup invocation. */
@Service
@RequiredArgsConstructor
public class EditorialAuthorProvisioner {
    /** Safe diagnostics: never include a response body, token or client credential. */
    public static final class IdentityGateFailure extends RuntimeException {
        private final String stage;
        private final int status;
        private final String challenge;
        private final String verification;
        IdentityGateFailure(String stage, int status, String challenge, String verification) {
            super("Editorial identity gate failed");
            this.stage = stage;
            this.status = status;
            this.challenge = challenge;
            this.verification = verification;
        }
        public String stage() { return stage; }
        public int status() { return status; }
        public String challenge() { return challenge; }
        public String verification() { return verification; }
    }

    // Report only recognized challenge categories. Never emit the raw header.
    static String challengeCategory(WebClientResponseException e) {
        String value = e.getHeaders().getFirst("WWW-Authenticate");
        if (value == null || value.isBlank()) return "absent";
        String lower = value.toLowerCase(java.util.Locale.ROOT);
        if (!lower.startsWith("bearer")) return "other";
        if (lower.contains("invalid_token")) return "bearer-invalid-token";
        if (lower.contains("insufficient_scope")) return "bearer-insufficient-scope";
        return "bearer";
    }
    static final String USERNAME = "bep_chefkix";
    static final String DISPLAY_NAME = "Bếp ChefKix";
    static final String PROVISIONING_VERSION = "chefkix-editorial-v1";
    private final KeycloakAdminClient identity;
    private final UserProfileRepository profiles;
    private final ApplicationEventPublisher events;
    @Autowired(required = false)
    private JwtDecoder jwtDecoder;

    @Value("${idp.client-id}")
    private String clientId;
    @Value("${idp.client-secret}")
    private String clientSecret;

    public record Outcome(String userId, String state) {}

    /** Explicit administrative invocation only. Never called on startup. */
    @PreAuthorize("hasAuthority('ROLE_ADMIN') or @localEditorialAccess.isAuthorized(authentication)")
    public Outcome run(boolean apply) {
        com.chefkix.identity.dto.identity.TokenExchangeResponse token;
        try {
            token = identity.exchangeToken(TokenExchangeParam.builder()
                    .grant_type("client_credentials").client_id(clientId)
                    .client_secret(clientSecret).scope("openid").build());
        } catch (WebClientResponseException e) {
            throw new IdentityGateFailure("token-exchange", e.getStatusCode().value(), challengeCategory(e), "not-checked");
        }
        if (token == null || token.getAccessToken() == null || token.getAccessToken().isBlank())
            throw new IllegalStateException("Identity administration unavailable");
        String id = ensure("Bearer " + token.getAccessToken(), apply);
        return new Outcome(id, id == null ? "would-create" : "existing-or-created");
    }

    /**
     * Call only from a reviewed administrative operation with an authorized admin token.
     * Existing identities are never modified or adopted without a matching editorial profile.
     */
    public String ensure(String adminToken, boolean apply) {
        var profile = profiles.findByUsername(USERNAME);
        List<Map<String, Object>> matches;
        try {
            matches = identity.findExactUsername(adminToken, USERNAME);
        } catch (WebClientResponseException e) {
            throw new IdentityGateFailure("exact-username-lookup", e.getStatusCode().value(), challengeCategory(e),
                    verifyOperatorToken(adminToken));
        }
        if (matches == null || matches.size() > 1) throw conflict();
        if (profile.isPresent()) {
            var p = profile.get();
            if (matches.size() != 1 || !p.getUserId().equals(matches.get(0).get("id"))
                    || !DISPLAY_NAME.equals(p.getDisplayName())
                    || !"editorial".equals(p.getAccountType())
                    || !PROVISIONING_VERSION.equals(p.getEditorialProvisioningVersion()) || p.isVerified()
                    || (p.getEmail() != null && !p.getEmail().isBlank())
                    || !Boolean.FALSE.equals(matches.get(0).get("enabled"))
                    || matches.get(0).get("email") != null) throw conflict();
            return p.getUserId();
        }
        if (!matches.isEmpty()) throw conflict();
        // The existing unique email index can reject another missing email.
        if (profiles.existsByEmailIsNull())
            throw new IllegalStateException("Email-less profile index conflict");
        if (!apply) return null;
        var request = UserCreationParam.builder().username(USERNAME).enabled(false)
                .emailVerified(false).firstName("Bếp").lastName("ChefKix").build();
        var response = identity.createUser(adminToken, request);
        URI location = response.getHeaders().getLocation();
        if (response.getStatusCode().value() != 201 || location == null)
            throw new IllegalStateException("Identity creation not confirmed; reconcile before retry");
        String path = location.getPath();
        String id = UUID.fromString(path.substring(path.lastIndexOf('/') + 1)).toString();
        // A failure here leaves a disabled identity for manual reconciliation.
        if (profiles.findByUserId(id).isPresent() || profiles.findByUsername(USERNAME).isPresent())
            throw new IllegalStateException("Profile conflict after identity creation; reconcile before retry");
        var p = UserProfile.builder().userId(id).username(USERNAME).displayName(DISPLAY_NAME)
                .firstName("Bếp").lastName("ChefKix").accountType("editorial")
                .editorialProvisioningVersion(PROVISIONING_VERSION)
                .verified(false).statistics(Statistics.builder().build()).build();
        var saved = profiles.save(p);
        events.publishEvent(UserIndexEvent.index(saved));
        return saved.getUserId();
    }

    /** Verify the already-issued service token locally. Never return claims or token values. */
    private String verifyOperatorToken(String bearer) {
        var auth = SecurityContextHolder.getContext().getAuthentication();
        if (!new LocalEditorialAccess().isAuthorized(auth) || jwtDecoder == null
                || bearer == null || !bearer.startsWith("Bearer ")) return "not-checked";
        try {
            var jwt = jwtDecoder.decode(bearer.substring(7));
            return jwt.getAudience() != null && jwt.getAudience().contains("realm-management")
                    ? "valid-realm-management-audience" : "valid-without-realm-management-audience";
        } catch (RuntimeException e) {
            return "local-validation-failed";
        }
    }

    private IllegalStateException conflict() {
        return new IllegalStateException("Editorial identity conflict; no changes allowed");
    }
}
