// Loopback-published test proxy. Only forwards to the isolated app container.
import java.net.ServerSocket;
import java.net.Socket;
import java.net.InetSocketAddress;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.KeyFactory;
import java.security.interfaces.RSAPublicKey;
import java.security.spec.X509EncodedKeySpec;
import java.util.Base64;
import com.sun.net.httpserver.HttpServer;

class MemberFixtureForward {
    public static void main(String[] args) throws Exception {
        String pem = Files.readString(Path.of("/public.pem"))
                .replace("-----BEGIN PUBLIC KEY-----", "").replace("-----END PUBLIC KEY-----", "")
                .replaceAll("\\s", "");
        var key = (RSAPublicKey) KeyFactory.getInstance("RSA")
                .generatePublic(new X509EncodedKeySpec(Base64.getDecoder().decode(pem)));
        String jwks = "{\"keys\":[{\"kty\":\"RSA\",\"kid\":\"fixture\",\"use\":\"sig\",\"alg\":\"RS256\","
                + "\"n\":\"" + unsigned(key.getModulus().toByteArray()) + "\","
                + "\"e\":\"" + unsigned(key.getPublicExponent().toByteArray()) + "\"}]}";
        var jwksServer = HttpServer.create(new InetSocketAddress(8082), 0);
        jwksServer.createContext("/jwks", exchange -> {
            byte[] body = jwks.getBytes(java.nio.charset.StandardCharsets.UTF_8);
            exchange.getResponseHeaders().set("Content-Type", "application/json");
            exchange.sendResponseHeaders(200, body.length);
            try (var stream = exchange.getResponseBody()) { stream.write(body); }
        });
        jwksServer.start();
        try (var server = new ServerSocket(8081)) {
            while (true) {
                Socket incoming = server.accept();
                Thread.startVirtualThread(() -> forward(incoming, args[0], Integer.parseInt(args[1])));
            }
        }
    }
    private static String unsigned(byte[] bytes) {
        int offset = bytes.length > 1 && bytes[0] == 0 ? 1 : 0;
        return Base64.getUrlEncoder().withoutPadding()
                .encodeToString(java.util.Arrays.copyOfRange(bytes, offset, bytes.length));
    }
    private static void forward(Socket incoming, String host, int port) {
        try (incoming; var outgoing = new Socket()) {
            outgoing.connect(new InetSocketAddress(host, port), 5000);
            Thread.startVirtualThread(() -> {
                try {
                    incoming.getInputStream().transferTo(outgoing.getOutputStream());
                    outgoing.shutdownOutput();
                } catch (Exception ignored) {}
            });
            outgoing.getInputStream().transferTo(incoming.getOutputStream());
        } catch (Exception ignored) {}
    }
}
