package com.chefkix.culinary.common.specification;

import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

class EditorialRecipeSearchTest {
    @Test void foldsVietnameseTitlesAndPreservesPrefixBreadth() {
        assertTrue(EditorialRecipeSearch.sourceKeyPrefix("Cà phê sữa đá").matcher("ca-phe-sua-da").find());
        assertTrue(EditorialRecipeSearch.sourceKeyPrefix("Bún chả").matcher("bun-cha-ha-noi").find());
        assertTrue(EditorialRecipeSearch.sourceKeyPrefix("Chè đậu").matcher("che-dau-den").find());
        assertFalse(EditorialRecipeSearch.sourceKeyPrefix("Bánh xèo").matcher("bun-cha-ha-noi").find());
        assertNull(EditorialRecipeSearch.sourceKeyPrefix(".*"));
        assertFalse(EditorialRecipeSearch.sourceKeyPrefix("bánh.*xèo").matcher("banh-anything-xeo").find());
    }
}
