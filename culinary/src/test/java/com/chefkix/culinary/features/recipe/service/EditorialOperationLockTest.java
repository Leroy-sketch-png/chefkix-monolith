package com.chefkix.culinary.features.recipe.service;

import com.chefkix.shared.exception.AppException;
import java.time.Duration;
import org.junit.jupiter.api.Test;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.data.redis.core.ValueOperations;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

class EditorialOperationLockTest {
    @Test void contentionAndLostLeaseFailClosed() {
        var redis = mock(StringRedisTemplate.class);
        @SuppressWarnings("unchecked") var values = (ValueOperations<String, String>) mock(ValueOperations.class);
        when(redis.opsForValue()).thenReturn(values);
        when(values.setIfAbsent(anyString(), anyString(), any(Duration.class))).thenReturn(false, true);
        var lock = new EditorialOperationLock(redis);
        assertThrows(AppException.class, lock::acquire);
        try (var lease = lock.acquire()) {
            // Redis has lost the token or the lease expired.
            assertThrows(AppException.class, lease::renew);
        }
    }
}
