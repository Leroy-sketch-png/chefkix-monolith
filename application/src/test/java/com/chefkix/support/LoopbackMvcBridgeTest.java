package com.chefkix.support;

import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.util.Map;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;
import org.junit.jupiter.api.Test;
import org.springframework.http.ResponseEntity;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import static org.assertj.core.api.Assertions.assertThat;

class LoopbackMvcBridgeTest {
    @RestController
    static class Echo {
        private final CountDownLatch overlappingLinks = new CountDownLatch(2);

        @PostMapping("/posts")
        ResponseEntity<Map<String, String>> create(@RequestParam String content, @RequestParam String sessionId) {
            return ResponseEntity.status(201).body(Map.of("content", content, "sessionId", sessionId,
                    "owner", SecurityContextHolder.getContext().getAuthentication().getName()));
        }

        @PostMapping("/cooking-sessions/{id}/link-post")
        ResponseEntity<Void> link() throws InterruptedException {
            overlappingLinks.countDown();
            if (!overlappingLinks.await(5, TimeUnit.SECONDS)) throw new IllegalStateException("Links did not overlap");
            return ResponseEntity.ok().build();
        }
    }

    @Test
    void forwardsAuthenticatedMultipartToMvc() throws Exception {
        var mvc = MockMvcBuilders.standaloneSetup(new Echo()).build();
        String boundary = "mission230-boundary";
        String body = "--" + boundary + "\r\nContent-Disposition: form-data; name=\"content\"\r\n\r\nmeal\r\n"
                + "--" + boundary + "\r\nContent-Disposition: form-data; name=\"sessionId\"\r\n\r\nsession-1\r\n"
                + "--" + boundary + "--\r\n";
        String type = "multipart/form-data; boundary=" + boundary;
        try (var bridge = new LoopbackMvcBridge(mvc, "cook-1")) {
            var uri = URI.create(bridge.baseUrl() + "/api/v1/posts");
            var client = HttpClient.newHttpClient();
            var denied = client.send(HttpRequest.newBuilder(uri).POST(HttpRequest.BodyPublishers.ofString(body))
                    .header("Content-Type", type).build(), HttpResponse.BodyHandlers.ofString());
            assertThat(denied.statusCode()).isEqualTo(401);
            var result = client.send(HttpRequest.newBuilder(uri).POST(HttpRequest.BodyPublishers.ofString(body))
                    .header("Content-Type", type).header("Authorization", "Bearer " + LoopbackMvcBridge.TOKEN)
                    .build(), HttpResponse.BodyHandlers.ofString());
            assertThat(result.statusCode()).isEqualTo(201);
            assertThat(result.body()).contains("meal", "session-1", "cook-1");
            assertThat(bridge.createRequests()).isEqualTo(1);
        }
    }

    @Test
    void forwardsOverlappingRequestsWithoutSerializingThem() throws Exception {
        var mvc = MockMvcBuilders.standaloneSetup(new Echo()).build();
        try (var bridge = new LoopbackMvcBridge(mvc, "cook-1")) {
            var client = HttpClient.newHttpClient();
            var request = HttpRequest.newBuilder(URI.create(bridge.baseUrl() + "/api/v1/cooking-sessions/session-1/link-post"))
                    .header("Authorization", "Bearer " + LoopbackMvcBridge.TOKEN)
                    .POST(HttpRequest.BodyPublishers.noBody()).build();
            var first = client.sendAsync(request, HttpResponse.BodyHandlers.discarding());
            var second = client.sendAsync(request, HttpResponse.BodyHandlers.discarding());
            assertThat(first.get(10, TimeUnit.SECONDS).statusCode()).isEqualTo(200);
            assertThat(second.get(10, TimeUnit.SECONDS).statusCode()).isEqualTo(200);
        }
    }
}
