package com.chefkix.culinary.features.knowledge.product;

import com.chefkix.shared.dto.ApiResponse;
import com.chefkix.culinary.features.knowledge.dto.PhotoSubstitutionResponse;
import com.chefkix.culinary.features.knowledge.service.KnowledgeGraphService;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotEmpty;
import jakarta.validation.constraints.Size;
import jakarta.validation.Valid;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.validation.annotation.Validated;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;

@RestController
@RequestMapping("/knowledge/product")
@Validated
@PreAuthorize("isAuthenticated()")
public class FoodbProductGraphController {
    private final FoodbProductGraphService graphService;
    private final KnowledgeGraphService knowledgeGraph;

    @Autowired
    public FoodbProductGraphController(FoodbProductGraphService graphService, KnowledgeGraphService knowledgeGraph) {
        this.graphService = graphService;
        this.knowledgeGraph = knowledgeGraph;
    }

    /** Standalone controller tests may use the legacy source-only resolver. */
    public FoodbProductGraphController(FoodbProductGraphService graphService) {
        this(graphService, null);
    }

    /**
     * Attach trusted FooDB identities to names already proposed by a caller.
     * This endpoint performs exact crosswalk lookup only; it does not search or infer IDs.
     */
    @PostMapping("/pair-identities")
    public ResponseEntity<ApiResponse<PairIdentityResponse>> resolvePairIdentities(
            @Valid @RequestBody PairIdentityRequest request) {
        var names = request.candidateIngredients();
        var identities = knowledgeGraph == null
                ? names.stream().map(name -> FoodbIngredientIdentityCatalog.resolvePair(request.originalIngredient(), name)).toList()
                : knowledgeGraph.resolveProductGraphPairs(request.originalIngredient(), names);
        List<PairIdentityCandidate> candidates = java.util.stream.IntStream.range(0, names.size())
                .mapToObj(i -> new PairIdentityCandidate(names.get(i), identities.get(i))).toList();
        var result = new PairIdentityResponse(request.originalIngredient(), candidates);
        return ResponseEntity.ok(ApiResponse.<PairIdentityResponse>builder()
                .success(true).statusCode(200).data(result).build());
    }

    @GetMapping("/foods")
    public ResponseEntity<ApiResponse<FoodbProductGraphService.FoodSearchResponse>> searchFoods(
            @RequestParam("q") @NotBlank @Size(max = 120) String query,
            @RequestParam(defaultValue = "10") @Min(1) @Max(20) int limit) {
        try {
            var result = graphService.searchFoods(query, limit);
            return ResponseEntity.ok(ApiResponse.<FoodbProductGraphService.FoodSearchResponse>builder()
                    .success(true).statusCode(200).data(result).build());
        } catch (IllegalArgumentException invalid) {
            return ResponseEntity.badRequest().body(ApiResponse.<FoodbProductGraphService.FoodSearchResponse>builder()
                    .success(false).statusCode(400).message("Invalid product graph query").build());
        } catch (FoodbProductGraphService.ProductGraphUnavailableException unavailable) {
            return ResponseEntity.status(503).body(ApiResponse.<FoodbProductGraphService.FoodSearchResponse>builder()
                    .success(false).statusCode(503).message("Product graph unavailable; no other graph was substituted")
                    .build());
        }
    }

    @GetMapping("/foods/{foodId}/compounds")
    public ResponseEntity<ApiResponse<FoodbProductGraphService.FoodCompositionResponse>> getFoodComposition(
            @PathVariable String foodId) {
        try {
            var result = graphService.getFoodComposition(foodId);
            return ResponseEntity.ok(ApiResponse.<FoodbProductGraphService.FoodCompositionResponse>builder()
                    .success(true).statusCode(200).data(result).build());
        } catch (IllegalArgumentException invalid) {
            return ResponseEntity.badRequest().body(ApiResponse.<FoodbProductGraphService.FoodCompositionResponse>builder()
                    .success(false).statusCode(400).message("Invalid source Food ID").build());
        } catch (FoodbProductGraphService.ProductGraphUnavailableException unavailable) {
            return ResponseEntity.status(503).body(ApiResponse.<FoodbProductGraphService.FoodCompositionResponse>builder()
                    .success(false).statusCode(503).message("Product graph unavailable; no other graph was substituted")
                    .build());
        }
    }

    @GetMapping("/compounds/{compoundId}/foods")
    public ResponseEntity<ApiResponse<FoodbProductGraphService.ProductFoodsResponse>> getCompoundFoods(
            @PathVariable String compoundId,
            @RequestParam(defaultValue = "8") @Min(1) @Max(20) int limit,
            @RequestParam(required = false) String excludeFoodId) {
        try {
            var result = graphService.getCompoundFoods(compoundId, limit, excludeFoodId);
            return ResponseEntity.ok(ApiResponse.<FoodbProductGraphService.ProductFoodsResponse>builder()
                    .success(true).statusCode(200).data(result).build());
        } catch (IllegalArgumentException invalid) {
            return ResponseEntity.badRequest().body(ApiResponse.<FoodbProductGraphService.ProductFoodsResponse>builder()
                    .success(false).statusCode(400).message("Invalid source ID or product graph limit").build());
        } catch (FoodbProductGraphService.ProductGraphUnavailableException unavailable) {
            return ResponseEntity.status(503).body(ApiResponse.<FoodbProductGraphService.ProductFoodsResponse>builder()
                    .success(false).statusCode(503).message("Product graph unavailable; no other graph was substituted")
                    .build());
        }
    }

    public record PairIdentityRequest(
            @NotBlank @Size(max = 120) String originalIngredient,
            @NotEmpty @Size(max = 20) List<@NotBlank @Size(max = 120) String> candidateIngredients) {}

    public record PairIdentityResponse(String originalIngredient, List<PairIdentityCandidate> candidates) {}

    public record PairIdentityCandidate(
            String candidateIngredient,
            PhotoSubstitutionResponse.ProductGraphPairIdentity productGraphIdentity) {}
}
