package com.chefkix.culinary.features.knowledge.service;

import com.chefkix.culinary.common.client.AIRestClient;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import java.util.*;

/** One authenticated adapter to the same policy used inside the AI routes. */
@Service
@RequiredArgsConstructor
public class IngredientPolicyGateway {
    private final AIRestClient aiClient;

    public Map<String, Object> evaluate(String original, List<String> candidates,
            List<String> allergens, List<String> dietary, String step, String title,
            Object quantity, String unit, String locale, boolean crossContact) {
        return evaluate(original, candidates, allergens, dietary, step, title, quantity, unit, locale,
                crossContact, Map.of());
    }

    public Map<String, Object> evaluate(String original, List<String> candidates,
            List<String> allergens, List<String> dietary, String step, String title,
            Object quantity, String unit, String locale, boolean crossContact,
            Map<String, Map<String, String>> clarifications) {
        return evaluate(original,candidates,allergens,dietary,step,title,quantity,unit,locale,crossContact,clarifications,null);
    }

    public Map<String, Object> evaluate(String original, List<String> candidates,
            List<String> allergens, List<String> dietary, String step, String title,
            Object quantity, String unit, String locale, boolean crossContact,
            Map<String, Map<String, String>> clarifications, List<String> recipeIngredients) {
        Map<String, Object> request = new LinkedHashMap<>();
        if (recipeIngredients != null) request.put("recipe_ingredients", recipeIngredients);
        if (clarifications != null && !clarifications.isEmpty()) request.put("clarifications", clarifications);
        request.put("original", original);
        request.put("candidates", candidates);
        request.put("allergen_flags", allergens);
        request.put("dietary_tags", dietary);
        request.put("step", step == null ? "" : step);
        request.put("recipe_title", title == null ? "" : title);
        request.put("quantity", quantity);
        request.put("unit", unit == null ? "" : unit);
        request.put("locale", locale == null ? "vi" : locale);
        request.put("require_cross_contact", crossContact);
        try {
            Map<String, Object> result = aiClient.evaluateIngredientPolicy(request);
            if (!(result.get("results") instanceof List<?> rows) || rows.size() != candidates.size()
                    || !(result.get("catalogVersion") instanceof String)) {
                throw new IllegalStateException("Incomplete policy response");
            }
            for (int i = 0; i < rows.size(); i++) {
                if (!(rows.get(i) instanceof Map<?, ?> row)
                        || !Objects.equals(original, row.get("original"))
                        || !Objects.equals(candidates.get(i), row.get("candidate"))
                        || !(row.get("allergenAssessment") instanceof Map<?, ?> assessment)
                        || !Set.of("blocked", "unknown", "allow_bounded").contains(assessment.get("decision"))) {
                    throw new IllegalStateException("Policy result is not bound to the requested pair");
                }
            }
            return result;
        } catch (RuntimeException unavailable) {
            List<Map<String, Object>> rows = candidates.stream().map(name -> {
                Map<String, Object> row = new LinkedHashMap<>();
                row.put("original", original); row.put("candidate", name);
                row.put("allergenAssessment", Map.of("decision", "unknown", "reasonCode", "policy_service_unavailable",
                        "reason", "Could not verify ingredient policy; retry before using a substitute.",
                        "scope", "ingredient_source_only", "crossContactStatus", "unknown"));
                return row;
            }).toList();
            return Map.of("catalogVersion", "unavailable", "results", rows);
        }
    }
}
