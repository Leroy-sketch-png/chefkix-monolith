package com.chefkix.shared.security;

import java.util.List;
import org.springframework.security.authentication.AbstractAuthenticationToken;
import org.springframework.security.core.Authentication;
import org.springframework.stereotype.Component;

/** Local process capability. It is never derived from HTTP credentials or a JWT role. */
@Component("localEditorialAccess")
public class LocalEditorialAccess {
    public boolean isAuthorized(Authentication authentication) {
        return authentication instanceof LocalEditorialAuthentication && authentication.isAuthenticated();
    }

    public static Authentication operator() { return new LocalEditorialAuthentication(); }

    private static final class LocalEditorialAuthentication extends AbstractAuthenticationToken {
        private LocalEditorialAuthentication() { super(List.of()); setAuthenticated(true); }
        @Override public Object getCredentials() { return null; }
        @Override public Object getPrincipal() { return "local-editorial-operator"; }
    }
}
