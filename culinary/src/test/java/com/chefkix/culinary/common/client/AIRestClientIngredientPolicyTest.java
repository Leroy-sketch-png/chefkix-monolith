package com.chefkix.culinary.common.client;

import com.sun.net.httpserver.HttpServer;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.Test;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.util.Map;
import java.util.concurrent.atomic.AtomicReference;
import static org.junit.jupiter.api.Assertions.*;

class AIRestClientIngredientPolicyTest {
    private HttpServer server;
    @AfterEach void closeServer() { if (server != null) server.stop(0); }

    private AIRestClient clientFor(String body, AtomicReference<String> key) throws Exception {
        server=HttpServer.create(new InetSocketAddress("127.0.0.1",0),0);
        server.createContext("/api/v1/ingredient-policy/evaluate",exchange -> {
            key.set(exchange.getRequestHeaders().getFirst("X-AI-Service-Key"));
            exchange.getRequestBody().readAllBytes();
            byte[] bytes=body.getBytes(StandardCharsets.UTF_8);
            exchange.getResponseHeaders().set("Content-Type","application/json");
            exchange.sendResponseHeaders(200,bytes.length);
            try (var output=exchange.getResponseBody()) { output.write(bytes); }
        });
        server.start();
        return new AIRestClient("http://127.0.0.1:"+server.getAddress().getPort(),"unit-test-service-key");
    }

    @Test void readsACompleteSourcedPolicyResponseBeyondTheDefaultBuffer() throws Exception {
        var key=new AtomicReference<String>();
        String body="{\"success\":true,\"data\":{\"catalogVersion\":\"fixture\",\"sourceDetails\":\""+"x".repeat(400_000)+"\"}}";
        var result=clientFor(body,key).evaluateIngredientPolicy(Map.of("original","butter","candidates",java.util.List.of("ghee")));
        assertEquals(400_000,((String)result.get("sourceDetails")).length());
        assertEquals("unit-test-service-key",key.get());
    }

    @Test void rejectsAnUnboundedPolicyResponse() throws Exception {
        String body="{\"success\":true,\"data\":{\"sourceDetails\":\""+"x".repeat(4*1024*1024+1)+"\"}}";
        var client=clientFor(body,new AtomicReference<>());
        assertThrows(RuntimeException.class,()->client.evaluateIngredientPolicy(Map.of("original","butter")));
    }
}
