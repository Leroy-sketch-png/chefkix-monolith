package com.chefkix.identity.service;

import com.chefkix.identity.api.ProfileProvider.PantryRestrictions;
import com.chefkix.identity.entity.UserProfile;
import com.chefkix.identity.entity.UserSettings;
import com.chefkix.identity.repository.UserProfileRepository;
import com.chefkix.identity.repository.UserSettingsRepository;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

import java.util.List;
import java.util.Optional;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;

@ExtendWith(MockitoExtension.class)
class ProfileProviderPantryRestrictionsTest {
    @Mock UserProfileRepository profiles;
    @Mock UserSettingsRepository settings;
    @InjectMocks ProfileProviderImpl provider;

    @Test
    void readsCurrentSettingsAndProfileFlagsForOnlyTheRequestedAccount() {
        when(profiles.findByUserId("first")).thenReturn(Optional.of(
                UserProfile.builder().userId("first").allergenFlags(List.of("milk")).build()));
        when(profiles.findByUserId("second")).thenReturn(Optional.of(
                UserProfile.builder().userId("second").allergenFlags(List.of()).build()));
        when(settings.findByUserId("first")).thenReturn(
                cooking("first", List.of("vegetarian"), List.of("sesame")),
                cooking("first", List.of("no-pork"), List.of("sesame")));
        when(settings.findByUserId("second")).thenReturn(Optional.empty());

        assertThat(provider.findPantryRestrictions("first"))
                .contains(new PantryRestrictions(List.of("vegetarian"), List.of("sesame"), List.of("milk")));
        assertThat(provider.findPantryRestrictions("second"))
                .contains(new PantryRestrictions(List.of(), List.of(), List.of()));
        assertThat(provider.findPantryRestrictions("first"))
                .contains(new PantryRestrictions(List.of("no-pork"), List.of("sesame"), List.of("milk")));
    }

    @Test
    void missingProfileDoesNotReadOrInitializeSettings() {
        when(profiles.findByUserId("missing")).thenReturn(Optional.empty());
        assertThat(provider.findPantryRestrictions("missing")).isEmpty();
        verifyNoInteractions(settings);
    }

    @Test
    void incompletePersistedRestrictionListsDoNotBecomeKnownEmpty() {
        when(profiles.findByUserId("cook")).thenReturn(Optional.of(
                UserProfile.builder().userId("cook").allergenFlags(List.of()).build()));
        when(settings.findByUserId("cook")).thenReturn(
                cooking("cook", null, List.of()),
                cooking("cook", List.of(), null),
                cooking("cook", List.of(" "), List.of()));

        assertThat(provider.findPantryRestrictions("cook")).isEmpty();
        assertThat(provider.findPantryRestrictions("cook")).isEmpty();
        assertThat(provider.findPantryRestrictions("cook")).isEmpty();
    }

    @Test
    void nullProfileFlagsDoNotBecomeKnownEmptyEvenWithoutASettingsDocument() {
        when(profiles.findByUserId("cook")).thenReturn(Optional.of(
                UserProfile.builder().userId("cook").allergenFlags(null).build()));
        when(settings.findByUserId("cook")).thenReturn(Optional.empty());

        assertThat(provider.findPantryRestrictions("cook")).isEmpty();
    }

    private static Optional<UserSettings> cooking(String userId, List<String> diets, List<String> allergies) {
        return Optional.of(UserSettings.builder().userId(userId).cooking(
                UserSettings.CookingPreferences.builder()
                        .dietaryRestrictions(diets).allergies(allergies).build()).build());
    }
}
