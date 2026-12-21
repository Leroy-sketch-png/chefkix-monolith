package com.chefkix.support;

import com.chefkix.culinary.api.RecipeProvider;
import com.chefkix.culinary.api.SessionProvider;
import com.chefkix.identity.entity.Statistics;
import com.chefkix.identity.entity.UserProfile;
import com.chefkix.identity.listener.XpRewardListener;
import com.chefkix.identity.mapper.ProfileMapper;
import com.chefkix.identity.repository.UserProfileRepository;
import com.chefkix.identity.service.BlockService;
import com.chefkix.identity.service.SettingsService;
import com.chefkix.identity.service.StatisticsService;
import com.chefkix.shared.event.XpRewardEvent;
import com.chefkix.shared.service.KafkaIdempotencyService;
import org.springframework.data.mongodb.core.MongoTemplate;
import org.springframework.data.mongodb.repository.support.MongoRepositoryFactory;
import org.springframework.kafka.core.KafkaTemplate;
import java.util.Set;

import static org.mockito.Mockito.mock;

/** Test-only, controlled transport into the real XP consumer and Mongo repository. */
public final class CookingLinkXpProbe {
    private final UserProfileRepository profiles;
    private final XpRewardListener listener;
    private final StatisticsService statistics;

    public CookingLinkXpProbe(MongoTemplate mongo) {
        if (!mongo.getDb().getName().startsWith("mission230_")) {
            throw new IllegalArgumentException("Use a disposable mission230_ database");
        }
        profiles = new MongoRepositoryFactory(mongo).getRepository(UserProfileRepository.class);
        var idempotency = mock(KafkaIdempotencyService.class);
        statistics = new StatisticsService(mongo, profiles, mock(ProfileMapper.class),
                mock(KafkaTemplate.class), mock(SettingsService.class), mock(BlockService.class),
                idempotency, mock(RecipeProvider.class), mock(SessionProvider.class));
        listener = new XpRewardListener(statistics, idempotency);
    }

    public void seedProfile(String userId, double initialXp) {
        var stats = Statistics.builder().currentLevel(1).currentXP(initialXp)
                .currentXPGoal(1000000.0).build();
        profiles.insert(UserProfile.builder().userId(userId).displayName(userId)
                .statistics(stats).build());
    }

    public void deliver(XpRewardEvent event) {
        listener.listenXpRewardDelivery(event);
    }

    public double storedXp(String userId) {
        return profiles.findByUserId(userId).orElseThrow().getStatistics().getCurrentXP();
    }

    public Set<String> storedReceipts(String userId) {
        return Set.copyOf(profiles.findByUserId(userId).orElseThrow().getCookingXpReceipts());
    }

    public com.chefkix.identity.api.dto.CookingCreditSnapshot readCredits(String userId, String sessionId) {
        return statistics.readCookingCredits(userId, sessionId);
    }
}
