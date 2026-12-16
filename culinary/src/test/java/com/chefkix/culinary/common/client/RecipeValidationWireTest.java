package com.chefkix.culinary.common.client;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import com.chefkix.culinary.features.ai.dto.internal.AIValidationRequest;
import com.chefkix.shared.exception.AppException;
import com.sun.net.httpserver.HttpServer;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.atomic.AtomicReference;
import org.junit.jupiter.api.Test;

class RecipeValidationWireTest {
    @Test
    void onlyExplicitBooleanApprovalCanPass() throws Exception {
        var data = new AtomicReference<String>();
        var server = HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0);
        server.createContext("/api/v1/validate_recipe", exchange -> {
            var body = ("{\"success\":true,\"data\":" + data.get() + "}").getBytes(StandardCharsets.UTF_8);
            exchange.getResponseHeaders().set("Content-Type", "application/json");
            exchange.sendResponseHeaders(200, body.length);
            try (var stream = exchange.getResponseBody()) {
                stream.write(body);
            }
        });
        server.start();
        try {
            var client = new AIRestClient("http://127.0.0.1:" + server.getAddress().getPort(), "");
            var request = AIValidationRequest.builder().title("Cucumber Lime Ribbon Salad").build();
            data.set("{\"schemaValid\":true,\"contentSafe\":true,\"legitimacyScore\":0.95,\"issues\":[]}");
            var response = client.validateRecipe(request);
            assertThat(response.isContentSafe()).isTrue();
            assertThat(response.isSchemaValid()).isTrue();
            assertThat(response.getLegitimacyScore()).isEqualTo(0.95);
            data.set("{\"content_safe\":true}");
            assertThat(client.validateRecipe(request).isContentSafe()).isTrue();
            for (var json : new String[]{"{}", "{\"contentSafe\":false}", "{\"content_safe\":false}"}) {
                data.set(json);
                assertThat(client.validateRecipe(request).isContentSafe()).isFalse();
            }
            for (var json : new String[]{"{\"contentSafe\":\"true\"}", "{\"contentSafe\":null}",
                    "{\"content_safe\":1}", "{\"contentSafe\":false,\"content_safe\":true}",
                    "{\"content_safe\":false,\"contentSafe\":true}"}) {
                data.set(json);
                assertThatThrownBy(() -> client.validateRecipe(request)).isInstanceOf(AppException.class);
            }
        } finally {
            server.stop(0);
        }
    }
}
