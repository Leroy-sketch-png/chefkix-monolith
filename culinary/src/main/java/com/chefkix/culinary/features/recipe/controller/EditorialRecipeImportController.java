package com.chefkix.culinary.features.recipe.controller;

import com.chefkix.culinary.features.recipe.service.EditorialRecipeImportService;
import com.chefkix.culinary.features.recipe.service.EditorialRecipeRollbackService;
import com.chefkix.shared.dto.ApiResponse;
import java.util.List;
import lombok.RequiredArgsConstructor;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/admin/editorial/recipes")
@PreAuthorize("hasAuthority('ROLE_ADMIN')")
@RequiredArgsConstructor
public class EditorialRecipeImportController {
    private final EditorialRecipeImportService imports;
    private final EditorialRecipeRollbackService rollback;

    @PostMapping("/vietnamese/preview")
    public ApiResponse<List<EditorialRecipeImportService.Result>> preview() {
        return ApiResponse.success(imports.vietnameseCatalog(false));
    }

    @PostMapping("/vietnamese/publish")
    public ApiResponse<List<EditorialRecipeImportService.Result>> publish() {
        return ApiResponse.success(imports.vietnameseCatalog(true));
    }

    @GetMapping("/vietnamese/readback")
    public ApiResponse<List<EditorialRecipeImportService.Readback>> readback() {
        return ApiResponse.success(imports.vietnameseReadback());
    }

    @PostMapping("/vietnamese/archive")
    public ApiResponse<Boolean> archive(@RequestParam String id, @RequestParam String expectedHash) {
        rollback.archive(id, expectedHash);
        return ApiResponse.success(true);
    }
}
