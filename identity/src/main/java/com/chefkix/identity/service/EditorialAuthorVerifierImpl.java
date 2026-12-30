package com.chefkix.identity.service;

import com.chefkix.identity.api.EditorialAuthorVerifier;
import com.chefkix.identity.repository.UserProfileRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;

@Service
@RequiredArgsConstructor
public class EditorialAuthorVerifierImpl implements EditorialAuthorVerifier {
    private final UserProfileRepository profiles;
    private final EditorialAuthorProvisioner provisioner;

    @Override
    public String findEditorialAuthorId() {
        // Confirm the disabled identity and linked profile through the same
        // administrative conflict check used by provisioning.
        String id = provisioner.run(false).userId();
        return id != null && isEditorialAuthor(id) ? id : null;
    }

    @Override
    public boolean isEditorialAuthor(String userId) {
        if (userId == null || userId.isBlank()) return false;
        return profiles.findByUserId(userId).filter(p ->
                "bep_chefkix".equals(p.getUsername()) && "Bếp ChefKix".equals(p.getDisplayName())
                && "editorial".equals(p.getAccountType()) && !p.isVerified()
                && EditorialAuthorProvisioner.PROVISIONING_VERSION.equals(p.getEditorialProvisioningVersion())
                && (p.getEmail() == null || p.getEmail().isBlank())).isPresent();
    }
}
