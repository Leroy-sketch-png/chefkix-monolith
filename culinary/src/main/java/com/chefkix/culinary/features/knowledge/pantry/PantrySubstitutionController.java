package com.chefkix.culinary.features.knowledge.pantry;

import com.chefkix.shared.dto.ApiResponse;
import jakarta.validation.Valid;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import java.util.List;
import lombok.RequiredArgsConstructor;
import org.springframework.http.HttpStatus;
import org.springframework.security.authentication.AnonymousAuthenticationToken;
import org.springframework.security.core.Authentication;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;

@RestController
@RequiredArgsConstructor
@RequestMapping("/knowledge/substitutions")
public class PantrySubstitutionController {
    private final PantrySubstitutionService service;

    public record Request(
            @NotBlank @Size(max = 128) String recipeId, @Min(1) int stepNumber,
            @NotBlank @Size(max = 120) String ingredient,
            @NotNull @Size(max = 30) List<@NotBlank @Size(max = 120) String> available,
            @NotBlank @Size(max = 32) String diet, @NotBlank @Size(max = 32) String actionState) {}

    @PostMapping("/pantry")
    public ApiResponse<PantrySubstitutionService.Result> lookup(
            Authentication auth, @Valid @RequestBody Request request) {
        if (auth == null || !auth.isAuthenticated() || auth instanceof AnonymousAuthenticationToken
                || auth.getName() == null || auth.getName().isBlank()) {
            throw new ResponseStatusException(HttpStatus.UNAUTHORIZED);
        }
        return ApiResponse.<PantrySubstitutionService.Result>builder()
                .success(true).statusCode(200).data(service.lookup(auth.getName(), request)).build();
    }
}
