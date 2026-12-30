package ops.chefkix;

import com.chefkix.ChefkixApplication;
import com.chefkix.culinary.features.recipe.service.EditorialRecipeImportService;
import com.chefkix.culinary.features.recipe.service.EditorialRecipeRollbackService;
import com.chefkix.identity.service.EditorialAuthorProvisioner;
import com.chefkix.shared.security.LocalEditorialAccess;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.util.Map;
import org.springframework.boot.context.config.ConfigDataEnvironmentPostProcessor;
import org.springframework.boot.context.properties.bind.Binder;
import org.springframework.boot.web.servlet.context.AnnotationConfigServletWebServerApplicationContext;
import org.springframework.core.env.MapPropertySource;
import org.springframework.kafka.config.KafkaListenerConfigUtils;
import org.springframework.security.core.context.SecurityContextHolder;

/** Explicit local maintenance entrypoint. Never invoked by the web application. */
public final class EditorialOperatorMain {
    private EditorialOperatorMain() {}

    public static void main(String[] args) {
        if (!validArgs(args)) {
            System.err.println("Usage: preview | apply --confirm-reviewed-six | readback | archive <id> <sha256> --confirm-archive");
            System.exit(2);
        }
        int result = 1;
        String stage = "context";
        try (var context = createContext()) {
            context.refresh();
            if (context.getWebServer().getPort() != -1)
                throw new IllegalStateException("Operator context must not listen on a port");
            SecurityContextHolder.getContext().setAuthentication(LocalEditorialAccess.operator());
            try {
                stage = "operation";
                var imports = context.getBean(EditorialRecipeImportService.class);
                var json = context.getBean(ObjectMapper.class);
                switch (args[0]) {
                    case "preview" -> System.out.println(json.writeValueAsString(imports.operatorPreview()));
                    case "apply" -> {
                        var preview = imports.operatorPreview();
                        System.out.println(json.writeValueAsString(preview));
                        context.getBean(EditorialAuthorProvisioner.class).run(true);
                        var published = imports.vietnameseCatalog(true);
                        System.out.println(json.writeValueAsString(published));
                        var readback = imports.vietnameseReadback();
                        System.out.println(json.writeValueAsString(readback));
                        if (readback.stream().anyMatch(r -> !r.contentMatches() || !r.published()
                                || !r.publicVisible() || !r.searchVisible()))
                            throw new IllegalStateException("Readback incomplete; reconcile before any retry");
                    }
                    case "readback" -> System.out.println(json.writeValueAsString(imports.vietnameseReadback()));
                    case "archive" -> {
                        context.getBean(EditorialRecipeRollbackService.class).archive(args[1], args[2]);
                        System.out.println("Archived requested catalog record");
                    }
                    default -> throw new IllegalStateException("Unsupported operation");
                }
                result = 0;
            } finally {
                SecurityContextHolder.clearContext();
            }
        } catch (Exception e) {
            // Do not print connection details or credentials. A failed apply may be partial.
            Throwable cause = e;
            for (int i = 0; i < 8 && cause.getCause() != null && cause.getCause() != cause; i++)
                cause = cause.getCause();
            if (cause instanceof EditorialAuthorProvisioner.IdentityGateFailure gate)
                System.err.println("Editorial identity gate " + gate.stage() + " HTTP " + gate.status()
                        + " challenge=" + gate.challenge() + " verification=" + gate.verification());
            System.err.println("Editorial operation stopped at " + stage + " (" + e.getClass().getSimpleName()
                    + "/" + cause.getClass().getSimpleName()
                    + "); reconcile readback before retrying.");
        }
        System.exit(result);
    }

    static boolean validArgs(String[] args) {
        return args.length == 1 && ("preview".equals(args[0]) || "readback".equals(args[0]))
                || args.length == 2 && "apply".equals(args[0]) && "--confirm-reviewed-six".equals(args[1])
                || args.length == 4 && "archive".equals(args[0]) && args[1].matches("[0-9a-fA-F-]{36}")
                && args[2].matches("[0-9a-f]{64}") && "--confirm-archive".equals(args[3]);
    }

    static AnnotationConfigServletWebServerApplicationContext createContext() {
        var context = new AnnotationConfigServletWebServerApplicationContext();
        context.getEnvironment().getPropertySources().addFirst(new MapPropertySource("editorialOperator",
                Map.of("server.port", "-1", "spring.data.mongodb.auto-index-creation", "false",
                        "chefkix.push.enabled", "false", "logging.level.root", "OFF", "spring.jmx.enabled", "false",
                        "spring.kafka.admin.auto-create", "false")));
        ConfigDataEnvironmentPostProcessor.applyTo(context.getEnvironment());
        context.getDefaultListableBeanFactory().setAllowCircularReferences(
                Binder.get(context.getEnvironment()).bind("spring.main.allow-circular-references", Boolean.class).orElse(false));
        context.addBeanFactoryPostProcessor(factory -> {
            var registry = (org.springframework.beans.factory.support.BeanDefinitionRegistry) factory;
            // No scheduled jobs or Kafka consumers in this separate process.
            for (String name : new String[] {
                    "org.springframework.context.annotation.internalScheduledAnnotationProcessor",
                    KafkaListenerConfigUtils.KAFKA_LISTENER_ANNOTATION_PROCESSOR_BEAN_NAME}) {
                if (registry.containsBeanDefinition(name)) registry.removeBeanDefinition(name);
            }
        });
        // Direct context refresh deliberately does not run SpringApplication runners or
        // publish ApplicationReadyEvent, which would run unrelated migrations and seeds.
        context.register(ChefkixApplication.class);
        return context;
    }
}
