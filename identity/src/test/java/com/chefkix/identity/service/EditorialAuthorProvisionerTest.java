package com.chefkix.identity.service;

import com.chefkix.identity.client.KeycloakAdminClient;
import com.chefkix.identity.dto.identity.UserCreationParam;
import com.chefkix.identity.entity.UserProfile;
import com.chefkix.identity.repository.UserProfileRepository;
import java.net.URI;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;
import org.springframework.context.ApplicationEventPublisher;
import org.springframework.http.ResponseEntity;
import org.springframework.http.HttpHeaders;
import org.springframework.web.reactive.function.client.WebClientResponseException;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

class EditorialAuthorProvisionerTest {
    private final KeycloakAdminClient identity = mock(KeycloakAdminClient.class);
    private final UserProfileRepository profiles = mock(UserProfileRepository.class);
    private final ApplicationEventPublisher events = mock(ApplicationEventPublisher.class);
    private final EditorialAuthorProvisioner service = new EditorialAuthorProvisioner(identity, profiles, events);
    private final String id = "123e4567-e89b-12d3-a456-426614174000";

    @Test void identityFailuresExposeOnlyStageAndStatus() {
        var unauthorized = WebClientResponseException.create(401, "Unauthorized", null, null, null);
        when(identity.exchangeToken(any())).thenThrow(unauthorized);
        var token = assertThrows(EditorialAuthorProvisioner.IdentityGateFailure.class, () -> service.run(false));
        assertEquals("token-exchange", token.stage());
        assertEquals(401, token.status());
        assertEquals("absent", token.challenge());
        when(identity.findExactUsername("token", "bep_chefkix")).thenThrow(unauthorized);
        var lookup = assertThrows(EditorialAuthorProvisioner.IdentityGateFailure.class, () -> service.ensure("token", false));
        assertEquals("exact-username-lookup", lookup.stage());
        assertEquals(401, lookup.status());
        var headers = new HttpHeaders();
        headers.set("WWW-Authenticate", "Bearer error=\"invalid_token\", error_description=\"private detail\"");
        var invalid = WebClientResponseException.create(401, "Unauthorized", headers, null, null);
        assertEquals("bearer-invalid-token", EditorialAuthorProvisioner.challengeCategory(invalid));
        verify(identity, never()).createUser(anyString(), any());
    }

    @Test void dryRunDoesNotCreate() {
        when(identity.findExactUsername("token", "bep_chefkix")).thenReturn(List.of());
        assertNull(service.ensure("token", false));
        verify(identity, never()).createUser(anyString(), any());
        verifyNoInteractions(events);
    }

    @Test void localOperatorReceivesOnlyValidatedAudienceCategory() {
        var decoder = mock(org.springframework.security.oauth2.jwt.JwtDecoder.class);
        org.springframework.test.util.ReflectionTestUtils.setField(service, "jwtDecoder", decoder);
        var jwt = org.springframework.security.oauth2.jwt.Jwt.withTokenValue("test-token")
                .header("alg", "RS256").claim("sub", "test").audience(List.of("realm-management")).build();
        when(decoder.decode("test-token")).thenReturn(jwt);
        when(identity.findExactUsername("Bearer test-token", "bep_chefkix"))
                .thenThrow(WebClientResponseException.create(401, "Unauthorized", null, null, null));
        var context = org.springframework.security.core.context.SecurityContextHolder.getContext();
        try {
            context.setAuthentication(com.chefkix.shared.security.LocalEditorialAccess.operator());
            var failure = assertThrows(EditorialAuthorProvisioner.IdentityGateFailure.class,
                    () -> service.ensure("Bearer test-token", false));
            assertEquals("valid-realm-management-audience", failure.verification());
            when(decoder.decode("test-token")).thenThrow(new IllegalArgumentException());
            failure = assertThrows(EditorialAuthorProvisioner.IdentityGateFailure.class,
                    () -> service.ensure("Bearer test-token", false));
            assertEquals("local-validation-failed", failure.verification());
        } finally {
            org.springframework.security.core.context.SecurityContextHolder.clearContext();
        }
    }

    @Test void existingUnlinkedIdentityIsRejected() {
        when(identity.findExactUsername("token", "bep_chefkix"))
                .thenReturn(List.of(Map.of("id", id, "enabled", false)));
        assertThrows(IllegalStateException.class, () -> service.ensure("token", true));
        verify(profiles, never()).save(any());
        verify(identity, never()).createUser(anyString(), any());
    }

    @Test void missingEmailIndexConflictStopsBeforeIdentityCreation() {
        when(identity.findExactUsername("token", "bep_chefkix")).thenReturn(List.of());
        when(profiles.existsByEmailIsNull()).thenReturn(true);
        assertThrows(IllegalStateException.class, () -> service.ensure("token", true));
        verify(identity, never()).createUser(anyString(), any());
        verify(profiles, never()).save(any());
    }

    @Test void createsDisabledIdentityAndLinkedProfile() {
        when(identity.findExactUsername("token", "bep_chefkix")).thenReturn(List.of());
        when(identity.createUser(eq("token"), any())).thenReturn(
                ResponseEntity.created(URI.create("https://example.invalid/users/" + id)).build());
        when(profiles.save(any(UserProfile.class))).thenAnswer(call -> call.getArgument(0));
        assertEquals(id, service.ensure("token", true));
        var request = ArgumentCaptor.forClass(UserCreationParam.class);
        verify(identity).createUser(eq("token"), request.capture());
        assertFalse(request.getValue().isEnabled());
        assertFalse(request.getValue().isEmailVerified());
        assertNull(request.getValue().getEmail());
        assertNull(request.getValue().getCredentials());
        var profile = ArgumentCaptor.forClass(UserProfile.class);
        verify(profiles).save(profile.capture());
        assertEquals(id, profile.getValue().getUserId());
        assertEquals("bep_chefkix", profile.getValue().getUsername());
        assertEquals("Bếp ChefKix", profile.getValue().getDisplayName());
        assertEquals("editorial", profile.getValue().getAccountType());
        assertEquals(EditorialAuthorProvisioner.PROVISIONING_VERSION,
                profile.getValue().getEditorialProvisioningVersion());
        assertFalse(profile.getValue().isVerified());
        verify(events).publishEvent(any(com.chefkix.identity.events.UserIndexEvent.class));
    }
}
