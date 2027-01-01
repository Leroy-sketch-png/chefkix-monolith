package com.chefkix.identity.service;

import com.chefkix.identity.entity.UserProfile;
import org.bson.Document;
import org.junit.jupiter.api.Test;
import org.springframework.data.mongodb.core.convert.MappingMongoConverter;
import org.springframework.data.mongodb.core.convert.MongoCustomConversions;
import org.springframework.data.mongodb.core.convert.NoOpDbRefResolver;
import org.springframework.data.mongodb.core.mapping.MongoMappingContext;

import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;

class UserProfileAllergenMappingTest {
    @Test
    void missingAndNullFlagsRemainUnknownWhileStoredEmptyIsDistinct() throws Exception {
        var context = new MongoMappingContext();
        var conversions = MongoCustomConversions.create(adapter -> {});
        context.setSimpleTypeHolder(conversions.getSimpleTypeHolder());
        context.afterPropertiesSet();
        var converter = new MappingMongoConverter(NoOpDbRefResolver.INSTANCE, context);
        converter.setCustomConversions(conversions);
        converter.afterPropertiesSet();

        assertThat(converter.read(UserProfile.class, new Document("userId", "missing")).getAllergenFlags())
                .isNull();
        assertThat(converter.read(UserProfile.class, new Document("allergenFlags", null)).getAllergenFlags())
                .isNull();
        assertThat(converter.read(UserProfile.class, new Document("allergenFlags", List.of())).getAllergenFlags())
                .isEmpty();
        assertThat(converter.read(UserProfile.class, new Document("allergenFlags", List.of("Peanuts"))).getAllergenFlags())
                .containsExactly("Peanuts");
        assertThat(UserProfile.builder().userId("new").build().getAllergenFlags()).isNull();
    }
}
