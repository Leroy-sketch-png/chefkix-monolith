package ops.chefkix;

import com.chefkix.shared.security.LocalEditorialAccess;
import org.junit.jupiter.api.Test;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import java.util.List;
import static org.junit.jupiter.api.Assertions.*;

class EditorialOperatorMainTest {
    @Test void requiresExplicitApplyAndArchiveConfirmation() {
        assertTrue(EditorialOperatorMain.validArgs(new String[] {"preview"}));
        assertTrue(EditorialOperatorMain.validArgs(new String[] {"kitchen-preview"}));
        assertTrue(EditorialOperatorMain.validArgs(new String[] {"kitchen-readback"}));
        assertTrue(EditorialOperatorMain.validArgs(new String[] {"kitchen-apply", "--confirm-reviewed-kitchen"}));
        assertFalse(EditorialOperatorMain.validArgs(new String[] {"kitchen-apply", "--confirm-reviewed-six"}));
        assertTrue(EditorialOperatorMain.validArgs(new String[] {"readback"}));
        assertFalse(EditorialOperatorMain.validArgs(new String[] {"apply"}));
        assertFalse(EditorialOperatorMain.validArgs(new String[] {"apply", "--yes"}));
        assertTrue(EditorialOperatorMain.validArgs(new String[] {"apply", "--confirm-reviewed-six"}));
        assertFalse(EditorialOperatorMain.validArgs(new String[] {"archive", "anything", "hash", "--confirm-archive"}));
    }

    @Test void onlyLocalCapabilityIsAccepted() {
        var access = new LocalEditorialAccess();
        assertTrue(access.isAuthorized(LocalEditorialAccess.operator()));
        assertFalse(access.isAuthorized(UsernamePasswordAuthenticationToken.authenticated("local-editorial-operator", null, List.of())));
        assertFalse(access.isAuthorized(UsernamePasswordAuthenticationToken.authenticated("admin", null,
                List.of(new org.springframework.security.core.authority.SimpleGrantedAuthority("ROLE_ADMIN")))));
        assertFalse(access.isAuthorized(null));
    }

    @Test void editorialOperationsRequireTheLocalCapability() throws Exception {
        for (Class<?> type : List.of(
                com.chefkix.culinary.features.recipe.service.EditorialRecipeImportService.class,
                com.chefkix.culinary.features.recipe.service.EditorialRecipeRollbackService.class)) {
            int guarded = 0;
            for (var method : type.getDeclaredMethods()) {
                var guard = method.getAnnotation(org.springframework.security.access.prepost.PreAuthorize.class);
                if (guard != null) {
                    guarded++;
                    assertEquals("@localEditorialAccess.isAuthorized(authentication)", guard.value());
                }
            }
            assertEquals(type.getSimpleName().equals("EditorialRecipeImportService") ? 6 : 1, guarded);
        }
    }
}
