package com.chefkix.culinary.features.knowledge.controller;

import com.chefkix.culinary.features.knowledge.entity.KnowledgeIngredient;
import com.chefkix.culinary.features.knowledge.repository.KnowledgeIngredientRepository;
import com.chefkix.culinary.features.knowledge.repository.KnowledgeTechniqueRepository;
import com.chefkix.culinary.features.knowledge.service.KnowledgeGraphService;
import com.chefkix.identity.api.ProfileProvider;
import org.junit.jupiter.api.Test;
import org.springframework.core.MethodParameter;
import org.springframework.http.MediaType;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.web.bind.support.WebDataBinderFactory;
import org.springframework.web.context.request.NativeWebRequest;
import org.springframework.web.method.support.HandlerMethodArgumentResolver;
import org.springframework.web.method.support.ModelAndViewContainer;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;

import java.util.List;
import java.util.Optional;

import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

class PhotoSubstitutionContractTest {
    @Test
    void photoResponseSerializesAuthoredUsesAndPreservesUnknownUses() throws Exception {
        var ingredients = mock(KnowledgeIngredientRepository.class);
        var profiles = mock(ProfileProvider.class);
        var butter = KnowledgeIngredient.builder().name("Butter").canonicalName("butter")
                .substitutions(List.of(
                        KnowledgeIngredient.Substitution.builder().alternative("Coconut oil")
                                .culinaryUses(List.of(KnowledgeIngredient.CulinaryUse.BAKING)).build(),
                        KnowledgeIngredient.Substitution.builder().alternative("Ghee").build())).build();
        when(ingredients.searchByNameOrAlias("^\\QButter\\E$")).thenReturn(List.of(butter));
        when(profiles.findAllergenFlags("cook")).thenReturn(Optional.of(List.of()));
        var principal = Jwt.withTokenValue("fixture").header("alg", "RS256").subject("cook").build();
        var resolver = new HandlerMethodArgumentResolver() {
            @Override
            public boolean supportsParameter(MethodParameter parameter) {
                return parameter.getParameterType().equals(Jwt.class);
            }

            @Override
            public Object resolveArgument(MethodParameter parameter, ModelAndViewContainer container,
                                          NativeWebRequest request, WebDataBinderFactory binder) {
                return principal;
            }
        };
        var controller = new KnowledgeGraphController(new KnowledgeGraphService(
                ingredients, mock(KnowledgeTechniqueRepository.class)), profiles);
        var mvc = MockMvcBuilders.standaloneSetup(controller).setCustomArgumentResolvers(resolver).build();

        mvc.perform(post("/knowledge/substitutions/from-photo").contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {"ingredientToReplace":"Butter","dishName":"", "dishIngredients":["Butter"],
                                 "allergenConstraints":[],"dietaryConstraints":[]}
                                """))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.status").value("recommendations"))
                .andExpect(jsonPath("$.data.candidates[0].culinaryUses[0]").value("BAKING"))
                .andExpect(jsonPath("$.data.candidates[1].culinaryUses").doesNotExist());
    }
}
