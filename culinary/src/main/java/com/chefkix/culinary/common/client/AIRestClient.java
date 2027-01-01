package com.chefkix.culinary.common.client;

import com.chefkix.culinary.features.ai.dto.internal.*;
import com.chefkix.culinary.features.ai.dto.internal.AIMealPlanRequest;
import com.chefkix.culinary.features.ai.dto.internal.AIMealPlanResponse;
import com.chefkix.shared.exception.AppException;
import com.chefkix.shared.exception.ErrorCode;
import com.chefkix.shared.event.SubstitutionFeedbackEvent;
import io.netty.channel.ChannelOption;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.core.ParameterizedTypeReference;
import org.springframework.http.MediaType;
import org.springframework.http.client.reactive.ReactorClientHttpConnector;
import org.springframework.stereotype.Component;
import org.springframework.util.StringUtils;
import org.springframework.web.reactive.function.client.WebClient;
import org.springframework.web.reactive.function.client.WebClientResponseException;
import reactor.netty.http.client.HttpClient;

import java.time.Duration;
import java.util.HashMap;
import java.util.Map;

/**
 */
@Component
@Slf4j
public class AIRestClient {

    private final WebClient webClient;
    private final WebClient ingredientPolicyClient;

    public AIRestClient(
            @Value("${app.services.ai-url:http://localhost:8000}") String aiUrl,
            @Value("${app.services.ai-api-key:}") String aiApiKey
    ) {
        HttpClient httpClient = HttpClient.create()
                .option(ChannelOption.CONNECT_TIMEOUT_MILLIS, 5_000)
                .responseTimeout(Duration.ofSeconds(30));

        WebClient.Builder builder = WebClient.builder()
                .baseUrl(aiUrl)
                .clientConnector(new ReactorClientHttpConnector(httpClient));
        if (StringUtils.hasText(aiApiKey)) {
            builder.defaultHeader("X-AI-Service-Key", aiApiKey);
        }
        this.webClient = builder.build();
        // Up to 100 bounded candidates include source-backed group details.
        // Keep this larger response allowance confined to the policy endpoint.
        this.ingredientPolicyClient = this.webClient.mutate()
                .codecs(codecs -> codecs.defaultCodecs().maxInMemorySize(4 * 1024 * 1024))
                .build();
    }


    public Map<String, Object> evaluateIngredientPolicy(Map<String, Object> request) {
        AIServiceResponse<Map<String, Object>> wrapper = ingredientPolicyClient.post()
                .uri("/api/v1/ingredient-policy/evaluate")
                .contentType(MediaType.APPLICATION_JSON).bodyValue(request).retrieve()
                .bodyToMono(new ParameterizedTypeReference<AIServiceResponse<Map<String, Object>>>() {})
                .block(Duration.ofSeconds(20));
        if (wrapper == null || !wrapper.isSuccess() || wrapper.getData() == null)
            throw new AppException(ErrorCode.AI_SERVICE_UNAVAILABLE);
        return wrapper.getData();
    }

    public AIProcessResponse processRecipe(AIProcessRequest request) {
        log.debug("Calling AI service: POST /api/v1/process_recipe");
        try {
            AIServiceResponse<AIProcessResponse> wrapper = webClient.post()
                    .uri("/api/v1/process_recipe")
                    .contentType(MediaType.APPLICATION_JSON)
                    .bodyValue(request)
                    .retrieve()
                    .bodyToMono(new ParameterizedTypeReference<AIServiceResponse<AIProcessResponse>>() {})
                    .block();

            if (wrapper == null || !wrapper.isSuccess() || wrapper.getData() == null) {
                log.error("AI process_recipe returned null or unsuccessful response");
                throw new AppException(ErrorCode.AI_SERVICE_UNAVAILABLE);
            }

            return wrapper.getData();
        } catch (WebClientResponseException e) {
            log.error("AI process_recipe HTTP error: {}", e.getStatusCode());
            throw new AppException(ErrorCode.AI_SERVICE_UNAVAILABLE);
        } catch (AppException e) {
            throw e;
        } catch (Exception e) {
            log.error("AI process_recipe failed ({})", e.getClass().getSimpleName());
            throw new AppException(ErrorCode.AI_SERVICE_UNAVAILABLE);
        }
    }

    public Map<String, Object> getGraphCandidatePreview(String query, String root, int limit) {
        log.debug("Calling AI service: GET /api/v1/graph/candidate-preview");
        try {
            AIServiceResponse<Map<String, Object>> wrapper = webClient.get()
                    .uri(uriBuilder -> {
                        var builder = uriBuilder.path("/api/v1/graph/candidate-preview").queryParam("limit", limit);
                        if (StringUtils.hasText(query)) builder.queryParam("q", query.trim());
                        if (StringUtils.hasText(root)) builder.queryParam("root", root.trim());
                        return builder.build();
                    })
                    .retrieve()
                    .bodyToMono(new ParameterizedTypeReference<AIServiceResponse<Map<String, Object>>>() {})
                    .block();

            if (wrapper == null || !wrapper.isSuccess() || wrapper.getData() == null) {
                log.error("AI graph candidate preview returned null or unsuccessful response");
                throw new AppException(ErrorCode.AI_SERVICE_UNAVAILABLE);
            }
            return wrapper.getData();
        } catch (WebClientResponseException e) {
            log.error("AI graph candidate preview HTTP error: {}", e.getStatusCode());
            throw new AppException(ErrorCode.AI_SERVICE_UNAVAILABLE);
        } catch (AppException e) {
            throw e;
        } catch (Exception e) {
            log.error("AI graph candidate preview failed ({})", e.getClass().getSimpleName());
            throw new AppException(ErrorCode.AI_SERVICE_UNAVAILABLE);
        }
    }

    public AIMetaResponse calculateMetas(AIMetaRequest request) {
        log.debug("Calling AI service: POST /api/v1/calculate_metas");
        try {
            AIServiceResponse<AIMetaResponse> wrapper = webClient.post()
                    .uri("/api/v1/calculate_metas")
                    .contentType(MediaType.APPLICATION_JSON)
                    .bodyValue(request)
                    .retrieve()
                    .bodyToMono(new ParameterizedTypeReference<AIServiceResponse<AIMetaResponse>>() {})
                    .block();

            if (wrapper == null || !wrapper.isSuccess() || wrapper.getData() == null) {
                log.error("AI calculate_metas returned null or unsuccessful response");
                throw new AppException(ErrorCode.AI_SERVICE_UNAVAILABLE);
            }

            return wrapper.getData();
        } catch (WebClientResponseException e) {
            log.error("AI calculate_metas HTTP error: {}", e.getStatusCode());
            throw new AppException(ErrorCode.AI_SERVICE_UNAVAILABLE);
        } catch (AppException e) {
            throw e;
        } catch (Exception e) {
            log.error("AI calculate_metas failed ({})", e.getClass().getSimpleName());
            throw new AppException(ErrorCode.AI_SERVICE_UNAVAILABLE);
        }
    }


    /**
     *
     */
    public AIValidationResponse validateRecipe(AIValidationRequest request) {
        log.debug("Calling AI service: POST /api/v1/validate_recipe");
        try {
            AIServiceResponse<AIValidationResponse> wrapper = webClient.post()
                    .uri(request.isRulesOnly() ? "/api/v1/validate_recipe/rules-only" : "/api/v1/validate_recipe")
                    .contentType(MediaType.APPLICATION_JSON)
                    .bodyValue(request)
                    .retrieve()
                    .bodyToMono(new ParameterizedTypeReference<AIServiceResponse<AIValidationResponse>>() {})
                    .block();

            if (wrapper == null || !wrapper.isSuccess() || wrapper.getData() == null) {
                log.error("AI validation returned null or unsuccessful response");
                throw new AppException(ErrorCode.AI_SERVICE_UNAVAILABLE);
            }

            return wrapper.getData();
        } catch (WebClientResponseException e) {
            log.error("AI validate_recipe HTTP error: {}", e.getStatusCode());
            throw new AppException(ErrorCode.AI_SERVICE_UNAVAILABLE);
        } catch (AppException e) {
throw e;
        } catch (Exception e) {
            log.error("AI validate_recipe failed ({})", e.getClass().getSimpleName());
            throw new AppException(ErrorCode.AI_SERVICE_UNAVAILABLE);
        }
    }

    /**
     *
     */
    public AIModerationResponse moderateContent(AIModerationRequest request) {
        return moderateContent(request, false);
    }

    public AIModerationResponse moderateContent(AIModerationRequest request, boolean rulesOnly) {
        log.debug("Calling AI service: POST /api/v1/moderate");
        try {
            AIServiceResponse<AIModerationResponse> wrapper = webClient.post()
                    .uri(rulesOnly ? "/api/v1/moderate/rules-only" : "/api/v1/moderate")
                    .contentType(MediaType.APPLICATION_JSON)
                    .bodyValue(request)
                    .retrieve()
                    .bodyToMono(new ParameterizedTypeReference<AIServiceResponse<AIModerationResponse>>() {})
                    .block();

            if (wrapper == null || !wrapper.isSuccess() || wrapper.getData() == null) {
                log.error("AI moderation returned null or unsuccessful response");
                throw new AppException(ErrorCode.AI_SERVICE_UNAVAILABLE);
            }

            return wrapper.getData();
        } catch (WebClientResponseException e) {
            log.error("AI moderate HTTP error: {}", e.getStatusCode());
            throw new AppException(ErrorCode.AI_SERVICE_UNAVAILABLE);
        } catch (AppException e) {
            throw e;
        } catch (Exception e) {
            log.error("AI moderate failed ({})", e.getClass().getSimpleName());
            throw new AppException(ErrorCode.AI_SERVICE_UNAVAILABLE);
        }
    }

    /**
     *
     */
    public AIMealPlanResponse generateMealPlan(AIMealPlanRequest request) {
        log.debug("Calling AI service: POST /api/v1/generate_meal_plan");
        try {
            AIServiceResponse<AIMealPlanResponse> wrapper = webClient.post()
                    .uri("/api/v1/generate_meal_plan")
                    .contentType(MediaType.APPLICATION_JSON)
                    .bodyValue(request)
                    .retrieve()
                    .bodyToMono(new ParameterizedTypeReference<AIServiceResponse<AIMealPlanResponse>>() {})
                    .block();

            if (wrapper == null || !wrapper.isSuccess() || wrapper.getData() == null) {
                log.error("AI meal plan returned null or unsuccessful response");
                throw new AppException(ErrorCode.AI_SERVICE_UNAVAILABLE);
            }

            return wrapper.getData();
        } catch (WebClientResponseException e) {
            log.error("AI generate_meal_plan HTTP error: {}", e.getStatusCode());
            throw new AppException(ErrorCode.AI_SERVICE_UNAVAILABLE);
        } catch (AppException e) {
            throw e;
        } catch (Exception e) {
            log.error("AI generate_meal_plan failed ({})", e.getClass().getSimpleName());
            throw new AppException(ErrorCode.AI_SERVICE_UNAVAILABLE);
        }
    }

    /**
     */
    public AIQualityScoreResponse scoreRecipeQuality(AIQualityScoreRequest request) {
        log.debug("Calling AI service: POST /api/v1/score_recipe_quality");
        try {
            AIServiceResponse<AIQualityScoreResponse> wrapper = webClient.post()
                    .uri("/api/v1/score_recipe_quality")
                    .contentType(MediaType.APPLICATION_JSON)
                    .bodyValue(request)
                    .retrieve()
                    .bodyToMono(new ParameterizedTypeReference<AIServiceResponse<AIQualityScoreResponse>>() {})
                    .block();

            if (wrapper == null || !wrapper.isSuccess() || wrapper.getData() == null) {
                log.warn("AI quality scoring returned null or unsuccessful response — skipping RQS");
                return null;
            }

            return wrapper.getData();
        } catch (Exception e) {
            log.warn("AI score_recipe_quality failed — skipping RQS ({})",
                    e.getClass().getSimpleName());
            return null;
        }
    }


    /**
     */
    @SuppressWarnings("unchecked")
    public float[] generateEmbedding(String text) {
        log.debug("Calling AI service: POST /api/v1/embed");
        try {
            var response = webClient.post()
                    .uri("/api/v1/embed")
                    .contentType(MediaType.APPLICATION_JSON)
                    .bodyValue(java.util.Map.of("text", text))
                    .retrieve()
                    .bodyToMono(new ParameterizedTypeReference<java.util.Map<String, Object>>() {})
                    .block(Duration.ofSeconds(10));

            if (response == null || !Boolean.TRUE.equals(response.get("success"))) {
                log.warn("Embedding generation returned unsuccessful response");
                return null;
            }

            var data = (java.util.Map<String, Object>) response.get("data");
            if (data == null || data.get("embedding") == null) {
                return null;
            }

            var embedding = (java.util.List<Number>) data.get("embedding");
            float[] vector = new float[embedding.size()];
            for (int i = 0; i < embedding.size(); i++) {
                vector[i] = embedding.get(i).floatValue();
            }
            return vector;
        } catch (Exception e) {
            log.warn("Embedding generation failed (search falls back to keyword): {}",
                    e.getClass().getSimpleName());
            return null;
        }
    }

    public void recordSubstitutionFeedback(SubstitutionFeedbackEvent event) {
        Map<String, Object> payload = new HashMap<>();
        payload.put("event_id", event.getEventId());
        payload.put("session_id", event.getSessionId());
        payload.put("original_ingredient", event.getOriginalIngredient());
        payload.put("substitute_ingredient", event.getSubstituteIngredient());
        payload.put("candidate_receipt", event.getCandidateReceipt());
        payload.put("accepted", event.isAccepted());
        payload.put("session_completed", event.isSessionCompleted());
        payload.put("shared", event.isShared());
        if (event.getUserRating() != null) payload.put("user_rating", event.getUserRating());
        if (event.getTechnique() != null) payload.put("technique", event.getTechnique());
        if (event.getCuisine() != null) payload.put("cuisine", event.getCuisine());

        try {
            webClient.post()
                    .uri("/flywheel/feedback")
                    .contentType(MediaType.APPLICATION_JSON)
                    .bodyValue(payload)
                    .retrieve()
                    .toBodilessEntity()
                    .block(Duration.ofSeconds(10));
        } catch (Exception e) {
            log.error("AI substitution feedback delivery failed ({})",
                    e.getClass().getSimpleName());
            throw new AppException(ErrorCode.AI_SERVICE_UNAVAILABLE);
        }
    }
}
