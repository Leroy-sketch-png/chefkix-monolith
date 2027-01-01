package com.chefkix.culinary.features.knowledge.product;

import com.chefkix.shared.dto.ApiResponse;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/knowledge/product/food-forms")
@RequiredArgsConstructor
@PreAuthorize("isAuthenticated()")
public class FoodbFormEvidenceController {
    private final FoodbFormEvidenceService service;

    @GetMapping("/{formId}/compounds")
    public ResponseEntity<ApiResponse<FoodbFormEvidenceService.Response>> getForm(@PathVariable String formId) {
        try {
            var result = service.getForm(formId);
            if (result.isEmpty()) return response(404, null, "Unknown source form");
            return response(200, result.get(), null);
        } catch (IllegalArgumentException e) {
            return response(400, null, "Invalid source form ID");
        } catch (IllegalStateException e) {
            return response(503, null, "Source form evidence unavailable");
        }
    }

    private ResponseEntity<ApiResponse<FoodbFormEvidenceService.Response>> response(
            int status, FoodbFormEvidenceService.Response data, String message) {
        return ResponseEntity.status(status).body(ApiResponse.<FoodbFormEvidenceService.Response>builder()
                .success(status == 200).statusCode(status).data(data).message(message).build());
    }
}
