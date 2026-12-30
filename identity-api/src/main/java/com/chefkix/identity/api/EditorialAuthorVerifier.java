package com.chefkix.identity.api;

/** Read-only verification of a platform-owned editorial profile. */
public interface EditorialAuthorVerifier {
    boolean isEditorialAuthor(String userId);
    String findEditorialAuthorId();
}
