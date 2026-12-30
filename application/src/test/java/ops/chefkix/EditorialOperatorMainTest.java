package ops.chefkix;

import com.chefkix.shared.security.LocalEditorialAccess;
import org.junit.jupiter.api.Test;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import java.util.List;
import static org.junit.jupiter.api.Assertions.*;

class EditorialOperatorMainTest {
    @Test void requiresExplicitApplyAndArchiveConfirmation() {
        assertTrue(EditorialOperatorMain.validArgs(new String[] {"preview"}));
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
        assertFalse(access.isAuthorized(null));
    }
}
