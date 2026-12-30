package com.chefkix.culinary.features.recipe.service;

import com.chefkix.shared.exception.AppException;
import com.chefkix.shared.exception.ErrorCode;
import java.time.Duration;
import java.util.List;
import java.util.UUID;
import lombok.RequiredArgsConstructor;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.data.redis.core.script.DefaultRedisScript;
import org.springframework.stereotype.Service;

/** Cross-instance lease for catalog publication and archival. Fail closed on contention. */
@Service
@RequiredArgsConstructor
public class EditorialOperationLock {
    private static final String KEY = "chefkix:editorial:vietnamese:operation";
    private static final Duration TTL = Duration.ofMinutes(15);
    private static final DefaultRedisScript<Long> RENEW = new DefaultRedisScript<>(
            "if redis.call('get',KEYS[1]) == ARGV[1] then return redis.call('pexpire',KEYS[1],ARGV[2]) else return 0 end",
            Long.class);
    private static final DefaultRedisScript<Long> RELEASE = new DefaultRedisScript<>(
            "if redis.call('get',KEYS[1]) == ARGV[1] then return redis.call('del',KEYS[1]) else return 0 end",
            Long.class);
    private final StringRedisTemplate redis;

    public Lease acquire() {
        String token = UUID.randomUUID().toString();
        if (!Boolean.TRUE.equals(redis.opsForValue().setIfAbsent(KEY, token, TTL)))
            throw new AppException(ErrorCode.INVALID_ACTION);
        return new Lease(token);
    }

    public class Lease implements AutoCloseable {
        private final String token;
        private Lease(String token) { this.token = token; }
        public void renew() {
            if (!Long.valueOf(1).equals(redis.execute(RENEW, List.of(KEY), token, Long.toString(TTL.toMillis()))))
                throw new AppException(ErrorCode.INVALID_ACTION);
        }
        @Override public void close() { redis.execute(RELEASE, List.of(KEY), token); }
    }
}
