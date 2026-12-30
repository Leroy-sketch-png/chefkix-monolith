package com.chefkix.identity.controller;

import com.chefkix.identity.service.EditorialAuthorProvisioner;
import com.chefkix.shared.dto.ApiResponse;
import lombok.RequiredArgsConstructor;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

/** Administrative, explicit invocation. The default is a read-only conflict check. */
@RestController
@RequestMapping("/admin/editorial/author")
@PreAuthorize("hasAuthority('ROLE_ADMIN')")
@RequiredArgsConstructor
public class EditorialAuthorController {
    private final EditorialAuthorProvisioner provisioner;

    @PostMapping("/ensure")
    public ApiResponse<EditorialAuthorProvisioner.Outcome> ensure(
            @RequestParam(defaultValue = "false") boolean apply) {
        return ApiResponse.success(provisioner.run(apply));
    }
}
