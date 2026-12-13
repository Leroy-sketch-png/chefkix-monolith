package com.chefkix.identity.service;

import com.chefkix.identity.entity.UserSettings;
import com.chefkix.identity.entity.UserProfile;
import com.chefkix.identity.repository.UserSettingsRepository;
import com.chefkix.identity.util.AllergenFlagNormalizer;
import com.chefkix.shared.exception.AppException;
import com.chefkix.shared.exception.ErrorCode;
import java.util.Collection;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.function.Function;
import java.util.stream.Collectors;
import lombok.AccessLevel;
import lombok.RequiredArgsConstructor;
import lombok.experimental.FieldDefaults;
import lombok.extern.slf4j.Slf4j;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.data.mongodb.core.MongoTemplate;
import org.springframework.data.mongodb.core.query.Criteria;
import org.springframework.data.mongodb.core.query.Query;
import org.springframework.data.mongodb.core.query.Update;
import org.springframework.stereotype.Service;

/**
 */
@Service
@Slf4j
@RequiredArgsConstructor
@FieldDefaults(level = AccessLevel.PRIVATE, makeFinal = true)
public class SettingsService {

  UserSettingsRepository settingsRepository;
  MongoTemplate mongoTemplate;
  SubscriptionService subscriptionService;

  private static final Set<String> VALID_PROFILE_VISIBILITY = Set.of("public", "friends_only", "private");
  private static final Set<String> VALID_MESSAGES_FROM = Set.of("everyone", "friends", "nobody");
  private static final Set<String> VALID_SKILL_LEVELS = Set.of("beginner", "intermediate", "advanced", "expert");
  private static final Set<String> FREE_THEMES = Set.of("light", "dark", "system");
  private static final Set<String> PREMIUM_THEMES = Set.of("gradient_sunset", "midnight_gold", "neon_cyber", "chef_emerald");
  private static final Set<String> VALID_THEMES = Set.of("light", "dark", "system", "gradient_sunset", "midnight_gold", "neon_cyber", "chef_emerald");
  private static final Set<String> VALID_MEASUREMENT_UNITS = Set.of("metric", "imperial");

  private void validateEnum(String value, Set<String> allowed, String fieldName) {
    if (value != null && !allowed.contains(value)) {
      throw new AppException(ErrorCode.INVALID_REQUEST);
    }
  }


  public UserSettings getSettings() {
    String userId = getCurrentUserId();
    return getOrCreateSettings(userId);
  }

  public UserSettings getSettingsByUserId(String userId) {
    return getOrCreateSettings(userId);
  }

  public UserSettings.PrivacySettings getPrivacySettings() {
    return getSettings().getPrivacy();
  }

  public UserSettings.PrivacySettings getPrivacySettingsByUserId(String userId) {
    return getOrCreateSettings(userId).getPrivacy();
  }

  /**
   */
  public Map<String, UserSettings.PrivacySettings> getPrivacySettingsByUserIds(
      Collection<String> userIds) {
    if (userIds == null || userIds.isEmpty()) {
      return Map.of();
    }

    return settingsRepository.findAllByUserIdIn(userIds).stream()
        .filter(settings -> settings.getUserId() != null)
        .collect(
            Collectors.toMap(
                UserSettings::getUserId,
                settings ->
                    settings.getPrivacy() != null
                        ? settings.getPrivacy()
                        : UserSettings.PrivacySettings.builder().build(),
                (left, right) -> left));
  }

  public UserSettings.NotificationSettings getNotificationSettingsByUserId(String userId) {
    return getOrCreateSettings(userId).getNotifications();
  }

  public UserSettings.NotificationSettings getNotificationSettings() {
    return getSettings().getNotifications();
  }

  public UserSettings.CookingPreferences getCookingPreferences() {
    String userId = getCurrentUserId();
    var cooking = getOrCreateSettings(userId).getCooking();
    var profile = mongoTemplate.findOne(Query.query(Criteria.where("userId").is(userId)), UserProfile.class);
    var allergies = cooking.getAllergies();
    List<String> effectiveAllergies = null;
    if (allergies != null && profile != null && profile.getAllergenFlags() != null) {
      var union = new LinkedHashSet<>(allergies);
      union.addAll(profile.getAllergenFlags());
      effectiveAllergies = new java.util.ArrayList<>(union);
    }
    // Do not mutate either stored document when composing a conservative cooking view.
    return new UserSettings.CookingPreferences(cooking.getSkillLevel(), cooking.getDietaryRestrictions(),
        effectiveAllergies, cooking.getDislikedIngredients(), cooking.getPreferredCuisines(),
        cooking.getMaxCookingTimeMinutes(), cooking.getDefaultServings(), cooking.getMeasurementUnits());
  }

  public UserSettings.AppPreferences getAppPreferences() {
    return getSettings().getApp();
  }


  public UserSettings.PrivacySettings updatePrivacySettings(UserSettings.PrivacySettings privacy) {
    String userId = getCurrentUserId();
    UserSettings settings = getOrCreateSettings(userId);

    validateEnum(privacy.getProfileVisibility(), VALID_PROFILE_VISIBILITY, "profileVisibility");
    validateEnum(privacy.getAllowMessagesFrom(), VALID_MESSAGES_FROM, "allowMessagesFrom");

    if (privacy.getProfileVisibility() != null) {
      settings.getPrivacy().setProfileVisibility(privacy.getProfileVisibility());
    }
    if (privacy.getShowCookingActivity() != null) {
      settings.getPrivacy().setShowCookingActivity(privacy.getShowCookingActivity());
    }
    if (privacy.getShowOnLeaderboard() != null) {
      settings.getPrivacy().setShowOnLeaderboard(privacy.getShowOnLeaderboard());
    }
    if (privacy.getAllowFollowers() != null) {
      settings.getPrivacy().setAllowFollowers(privacy.getAllowFollowers());
    }
    if (privacy.getAllowMessagesFrom() != null) {
      settings.getPrivacy().setAllowMessagesFrom(privacy.getAllowMessagesFrom());
    }

    settingsRepository.save(settings);
    log.info("Updated privacy settings for user {}", userId);
    return settings.getPrivacy();
  }

  public UserSettings.NotificationSettings updateNotificationSettings(
      UserSettings.NotificationSettings notifications) {
    String userId = getCurrentUserId();
    UserSettings settings = getOrCreateSettings(userId);

    if (notifications.getEmail() != null) {
      UserSettings.EmailNotificationSettings email = notifications.getEmail();
      UserSettings.EmailNotificationSettings current = settings.getNotifications().getEmail();

      if (email.getWeeklyDigest() != null) current.setWeeklyDigest(email.getWeeklyDigest());
      if (email.getNewFollower() != null) current.setNewFollower(email.getNewFollower());
      if (email.getRecipeMilestone() != null)
        current.setRecipeMilestone(email.getRecipeMilestone());
    }

    if (notifications.getInApp() != null) {
      UserSettings.InAppNotificationSettings inApp = notifications.getInApp();
      UserSettings.InAppNotificationSettings current = settings.getNotifications().getInApp();

      if (inApp.getXpAndLevelUps() != null) current.setXpAndLevelUps(inApp.getXpAndLevelUps());
      if (inApp.getBadges() != null) current.setBadges(inApp.getBadges());
      if (inApp.getSocial() != null) current.setSocial(inApp.getSocial());
      if (inApp.getFollowers() != null) current.setFollowers(inApp.getFollowers());
      if (inApp.getPostDeadline() != null) current.setPostDeadline(inApp.getPostDeadline());
      if (inApp.getStreakWarning() != null) current.setStreakWarning(inApp.getStreakWarning());
      if (inApp.getDailyChallenge() != null) current.setDailyChallenge(inApp.getDailyChallenge());
    }

    if (notifications.getPush() != null) {
      UserSettings.PushNotificationSettings push = notifications.getPush();
      UserSettings.PushNotificationSettings current = settings.getNotifications().getPush();

      if (push.getEnabled() != null) current.setEnabled(push.getEnabled());
      if (push.getTimerAlerts() != null) current.setTimerAlerts(push.getTimerAlerts());
    }

    settingsRepository.save(settings);
    log.info("Updated notification settings for user {}", userId);
    return settings.getNotifications();
  }

  public UserSettings.CookingPreferences updateCookingPreferences(
      UserSettings.CookingPreferences cooking) {
    String userId = getCurrentUserId();
    UserSettings settings = getOrCreateSettings(userId);

    validateEnum(cooking.getSkillLevel(), VALID_SKILL_LEVELS, "skillLevel");
    validateEnum(cooking.getMeasurementUnits(), VALID_MEASUREMENT_UNITS, "measurementUnits");

    if (cooking.getSkillLevel() != null) {
      settings.getCooking().setSkillLevel(cooking.getSkillLevel());
    }
    if (cooking.getDietaryRestrictions() != null) {
      settings.getCooking().setDietaryRestrictions(cooking.getDietaryRestrictions());
    }
    if (cooking.getAllergies() != null) {
      var normalizedAllergens = AllergenFlagNormalizer.normalize(cooking.getAllergies());
      settings.getCooking().setAllergies(normalizedAllergens);
      mongoTemplate.updateFirst(
          Query.query(Criteria.where("userId").is(userId)),
          new Update().set("allergenFlags", normalizedAllergens),
          "user_profiles");
    }
    if (cooking.getDislikedIngredients() != null) {
      settings.getCooking().setDislikedIngredients(cooking.getDislikedIngredients());
    }
    if (cooking.getPreferredCuisines() != null) {
      settings.getCooking().setPreferredCuisines(cooking.getPreferredCuisines());
    }
    if (cooking.getMaxCookingTimeMinutes() != null) {
      settings.getCooking().setMaxCookingTimeMinutes(cooking.getMaxCookingTimeMinutes());
    }
    if (cooking.getDefaultServings() != null) {
      settings.getCooking().setDefaultServings(cooking.getDefaultServings());
    }
    if (cooking.getMeasurementUnits() != null) {
      settings.getCooking().setMeasurementUnits(cooking.getMeasurementUnits());
    }

    settingsRepository.save(settings);
    log.info("Updated cooking preferences for user {}", userId);
    return settings.getCooking();
  }

  public UserSettings.AppPreferences updateAppPreferences(UserSettings.AppPreferences app) {
    String userId = getCurrentUserId();
    UserSettings settings = getOrCreateSettings(userId);

    validateEnum(app.getTheme(), VALID_THEMES, "theme");

    if (app.getTheme() != null) {
      if (PREMIUM_THEMES.contains(app.getTheme())) {
        subscriptionService.requirePremium(userId);
      }
      settings.getApp().setTheme(app.getTheme());
    }
    if (app.getLanguage() != null) {
      settings.getApp().setLanguage(app.getLanguage());
    }
    if (app.getAutoPlayVideos() != null) {
      settings.getApp().setAutoPlayVideos(app.getAutoPlayVideos());
    }
    if (app.getReducedMotion() != null) {
      settings.getApp().setReducedMotion(app.getReducedMotion());
    }
    if (app.getSoundEffects() != null) {
      settings.getApp().setSoundEffects(app.getSoundEffects());
    }
    if (app.getKitchenAudio() != null) {
      UserSettings.KitchenAudioPreferences incoming = app.getKitchenAudio();
      UserSettings.KitchenAudioPreferences current = settings.getApp().getKitchenAudio();
      if (current == null) {
        current = UserSettings.KitchenAudioPreferences.builder().build();
        settings.getApp().setKitchenAudio(current);
      }
      if (incoming.getSpokenGuidanceEnabled() != null) {
        current.setSpokenGuidanceEnabled(incoming.getSpokenGuidanceEnabled());
      }
      if (incoming.getTimerVoiceEnabled() != null) {
        current.setTimerVoiceEnabled(incoming.getTimerVoiceEnabled());
      }
      if (incoming.getTimerChimesEnabled() != null) {
        current.setTimerChimesEnabled(incoming.getTimerChimesEnabled());
      }
      if (incoming.getSoundEffectsEnabled() != null) {
        current.setSoundEffectsEnabled(incoming.getSoundEffectsEnabled());
      }
    }
    if (app.getKeepScreenOn() != null) {
      settings.getApp().setKeepScreenOn(app.getKeepScreenOn());
    }

    settingsRepository.save(settings);
    log.info("Updated app preferences for user {}", userId);
    return settings.getApp();
  }


  private UserSettings getOrCreateSettings(String userId) {
    UserSettings settings =
        settingsRepository
        .findByUserId(userId)
        .orElseGet(
            () -> {
              log.info("Creating default settings for user {}", userId);
              UserSettings newSettings = UserSettings.builder().userId(userId).build();
              return settingsRepository.save(newSettings);
            });
    boolean changed = false;
    if (settings.getPrivacy() == null) {
      settings.setPrivacy(UserSettings.PrivacySettings.builder().build());
      changed = true;
    }
    if (settings.getNotifications() == null) {
      settings.setNotifications(UserSettings.NotificationSettings.builder().build());
      changed = true;
    }
    if (settings.getCooking() == null) {
      settings.setCooking(UserSettings.CookingPreferences.builder().build());
      changed = true;
    }
    if (settings.getApp() == null) {
      settings.setApp(UserSettings.AppPreferences.builder().build());
      changed = true;
    }
    if (settings.getApp().getKitchenAudio() == null) {
      settings.getApp().setKitchenAudio(UserSettings.KitchenAudioPreferences.builder().build());
      changed = true;
    }
    return changed ? settingsRepository.save(settings) : settings;
  }

  private String getCurrentUserId() {
    return SecurityContextHolder.getContext().getAuthentication().getName();
  }
}
