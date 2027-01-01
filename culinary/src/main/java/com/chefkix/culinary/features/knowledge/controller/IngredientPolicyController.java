package com.chefkix.culinary.features.knowledge.controller;

import com.chefkix.culinary.features.knowledge.service.IngredientPolicyGateway;
import com.chefkix.culinary.features.knowledge.service.IngredientPolicyContextResolver;
import com.chefkix.identity.api.ProfileProvider;
import com.chefkix.shared.dto.ApiResponse;
import jakarta.validation.Valid;
import jakarta.validation.constraints.*;
import lombok.RequiredArgsConstructor;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.web.bind.annotation.*;
import java.util.*;

@RestController
@RequestMapping("/knowledge/ingredient-policy")
@RequiredArgsConstructor
public class IngredientPolicyController {
    private final IngredientPolicyGateway gateway;
    private final ProfileProvider profiles;
    private final IngredientPolicyContextResolver contexts;

    public record EvaluationRequest(
        @NotBlank @Size(max=200) String original,
        @NotEmpty @Size(max=100) List<@NotBlank @Size(max=200) String> candidates,
        @Size(max=100) List<@NotBlank @Size(max=100) String> additionalAllergens,
        @Size(max=20) List<@NotBlank @Size(max=50) String> dietaryTags,
        @Size(max=5000) String step, @Size(max=300) String recipeTitle,
        Object quantity, @Size(max=50) String unit, @Size(max=10) String locale,
        boolean requireCrossContact,
        @Size(max=100) String recipeId, @Min(1) @Max(1000) Integer stepNumber,
        @Size(max=100) Map<@Size(max=200) String, @Size(max=14) Map<@Size(max=40) String, @Size(max=500) String>> clarifications) {
        public EvaluationRequest(String original,List<String> candidates,List<String> additionalAllergens,
                List<String> dietaryTags,String step,String recipeTitle,Object quantity,String unit,String locale,
                boolean requireCrossContact,String recipeId,Integer stepNumber) {
            this(original,candidates,additionalAllergens,dietaryTags,step,recipeTitle,quantity,unit,locale,
                    requireCrossContact,recipeId,stepNumber,Map.of());
        }
        public EvaluationRequest(String original,List<String> candidates,List<String> additionalAllergens,
                List<String> dietaryTags,String step,String recipeTitle,Object quantity,String unit,String locale,
                boolean requireCrossContact) {
            this(original,candidates,additionalAllergens,dietaryTags,step,recipeTitle,quantity,unit,locale,
                requireCrossContact,null,null);
        }
    }

    @PostMapping("/evaluate")
    public ApiResponse<Map<String, Object>> evaluate(@Valid @RequestBody EvaluationRequest request,
                                                     @AuthenticationPrincipal Jwt principal) {
        List<String> saved = null;
        if (principal != null) {
            try { saved = profiles.findAllergenFlags(principal.getSubject()).orElse(null); }
            catch (RuntimeException unavailable) { /* Never downgrade an unreadable profile to empty. */ }
        }
        if (saved == null) {
            return ApiResponse.<Map<String,Object>>builder().success(false).statusCode(503)
                    .message("Saved allergen profile could not be verified.").build();
        }
        Set<String> combined = new LinkedHashSet<>(saved);
        if (request.additionalAllergens() != null) combined.addAll(request.additionalAllergens());
        var context=contexts.resolve(request.recipeId(),request.stepNumber(),principal.getSubject(),request.original(),
            request.quantity(),request.unit(),request.step(),request.recipeTitle());
        var answers = request.clarifications() == null ? Map.<String,Map<String,String>>of() : request.clarifications();
        Map<String,Object> result = gateway.evaluate(request.original(), request.candidates(),
                List.copyOf(combined), request.dietaryTags() == null ? List.of() : request.dietaryTags(),
                context.step(), context.title(), context.quantity(), context.unit(), request.locale(),
                request.requireCrossContact(), answers, context.recipeIngredients());
        Map<String,Object> enriched=new LinkedHashMap<>(result);
        enriched.put("quantityContext",context.provenance());
        return ApiResponse.<Map<String,Object>>builder().success(true).statusCode(200).data(enriched).build();
    }
}
