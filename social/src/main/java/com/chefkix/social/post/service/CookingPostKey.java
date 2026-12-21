package com.chefkix.social.post.service;

import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HexFormat;

final class CookingPostKey {
    private CookingPostKey() {
    }

    static String forOwnerAndSession(String owner, String session) {
        byte[] ownerBytes = owner.getBytes(StandardCharsets.UTF_8);
        byte[] sessionBytes = session.getBytes(StandardCharsets.UTF_8);
        try {
            MessageDigest digest = MessageDigest.getInstance("SHA-256");
            digest.update("chefkix:manual-cooking-post:v1".getBytes(StandardCharsets.UTF_8));
            digest.update(ByteBuffer.allocate(Integer.BYTES).putInt(ownerBytes.length).array());
            digest.update(ownerBytes);
            digest.update(ByteBuffer.allocate(Integer.BYTES).putInt(sessionBytes.length).array());
            digest.update(sessionBytes);
            // A Mongo ObjectId-compatible key; insert, never save, enforces uniqueness.
            return HexFormat.of().formatHex(digest.digest(), 0, 12);
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException("SHA-256 is unavailable", e);
        }
    }
}
