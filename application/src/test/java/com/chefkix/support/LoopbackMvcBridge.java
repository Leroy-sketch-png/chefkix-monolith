package com.chefkix.support;

import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;
import java.io.ByteArrayInputStream;
import java.io.IOException;
import java.net.InetSocketAddress;
import java.net.URI;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.atomic.AtomicInteger;
import org.apache.tomcat.util.http.fileupload.FileUpload;
import org.apache.tomcat.util.http.fileupload.UploadContext;
import org.apache.tomcat.util.http.fileupload.disk.DiskFileItemFactory;
import org.springframework.http.HttpMethod;
import org.springframework.mock.web.MockMultipartFile;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.request.MockHttpServletRequestBuilder;
import org.springframework.test.web.servlet.request.MockMvcRequestBuilders;

/** Loopback-only transport for an already configured real MVC test fixture. */
public final class LoopbackMvcBridge implements AutoCloseable {
    public static final String TOKEN = "mission230-synthetic";
    private static final int MAX_BODY = 8 * 1024 * 1024;
    private final HttpServer server;
    private final ExecutorService workers = Executors.newFixedThreadPool(4);
    private final MockMvc mvc;
    private final String owner;
    private final AtomicInteger creates = new AtomicInteger();

    public LoopbackMvcBridge(MockMvc mvc, String owner) throws IOException {
        this.mvc = mvc;
        this.owner = owner;
        server = HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0);
        server.setExecutor(workers);
        server.createContext("/api/v1/", this::handle);
        server.start();
    }

    public String baseUrl() { return "http://127.0.0.1:" + server.getAddress().getPort(); }
    public int createRequests() { return creates.get(); }

    private void handle(HttpExchange exchange) throws IOException {
        try {
            String origin = exchange.getRequestHeaders().getFirst("Origin");
            if (origin != null) {
                if (!origin.matches("http://(localhost|127\\.0\\.0\\.1):[0-9]{1,5}")) {
                    respond(exchange, 403, new byte[0]);
                    return;
                }
                exchange.getResponseHeaders().set("Access-Control-Allow-Origin", origin);
                exchange.getResponseHeaders().set("Vary", "Origin");
                exchange.getResponseHeaders().set("Access-Control-Allow-Methods", "GET, POST, OPTIONS");
                exchange.getResponseHeaders().set("Access-Control-Allow-Headers", "Authorization, Content-Type");
            }
            String method = exchange.getRequestMethod();
            if (method.equals("OPTIONS")) {
                respond(exchange, 204, new byte[0]);
                return;
            }
            if (! ("Bearer " + TOKEN).equals(exchange.getRequestHeaders().getFirst("Authorization"))) {
                respond(exchange, 401, new byte[0]);
                return;
            }
            String path = exchange.getRequestURI().getRawPath().substring("/api/v1".length());
            boolean create = method.equals("POST") && path.equals("/posts");
            boolean allowed = create
                    || (method.equals("GET") && (path.matches("/posts/cooking-session/[A-Za-z0-9_-]+")
                            || path.matches("/cooking-sessions/[A-Za-z0-9_-]+")))
                    || (method.equals("POST") && path.matches("/cooking-sessions/[A-Za-z0-9_-]+/link-post"));
            if (!allowed) {
                respond(exchange, 404, new byte[0]);
                return;
            }
            byte[] body = exchange.getRequestBody().readNBytes(MAX_BODY + 1);
            if (body.length > MAX_BODY) {
                respond(exchange, 413, new byte[0]);
                return;
            }
            String query = exchange.getRequestURI().getRawQuery();
            URI uri = URI.create(path + (query == null ? "" : "?" + query));
            String contentType = exchange.getRequestHeaders().getFirst("Content-Type");
            MockHttpServletRequestBuilder request;
            if (contentType != null && contentType.startsWith("multipart/form-data")) {
                var multipart = MockMvcRequestBuilders.multipart(uri);
                var upload = new FileUpload();
                upload.setFileItemFactory(new DiskFileItemFactory(MAX_BODY, null));
                upload.setSizeMax(MAX_BODY);
                var context = new UploadContext() {
                    public String getCharacterEncoding() { return "UTF-8"; }
                    public String getContentType() { return contentType; }
                    public long contentLength() { return body.length; }
                    public java.io.InputStream getInputStream() { return new ByteArrayInputStream(body); }
                };
                for (var item : upload.parseRequest(context)) {
                    if (item.isFormField()) {
                        multipart.param(item.getFieldName(), new String(item.get(), StandardCharsets.UTF_8));
                    } else {
                        multipart.file(new MockMultipartFile(item.getFieldName(), item.getName(),
                                item.getContentType(), item.get()));
                    }
                }
                request = multipart;
            } else {
                request = MockMvcRequestBuilders.request(HttpMethod.valueOf(method), uri);
                if (contentType != null) request.contentType(contentType);
                if (body.length > 0) request.content(body);
            }
            var auth = new UsernamePasswordAuthenticationToken(owner, null, List.of());
            request.principal(auth);
            SecurityContextHolder.getContext().setAuthentication(auth);
            if (create) creates.incrementAndGet();
            var response = mvc.perform(request).andReturn().getResponse();
            if (response.getContentType() != null) {
                exchange.getResponseHeaders().set("Content-Type", response.getContentType());
            }
            respond(exchange, response.getStatus(), response.getContentAsByteArray());
        } catch (Exception error) {
            respond(exchange, 500, new byte[0]);
        } finally {
            SecurityContextHolder.clearContext();
            exchange.close();
        }
    }

    private static void respond(HttpExchange exchange, int status, byte[] body) throws IOException {
        exchange.sendResponseHeaders(status, body.length == 0 ? -1 : body.length);
        if (body.length != 0) exchange.getResponseBody().write(body);
    }

    @Override
    public void close() {
        server.stop(0);
        workers.shutdownNow();
    }
}
