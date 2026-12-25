package com.chefkix.culinary.features.knowledge.service;

import com.chefkix.culinary.features.knowledge.dto.PhotoSubstitutionRequest;
import com.chefkix.culinary.features.knowledge.entity.KnowledgeIngredient;
import com.chefkix.culinary.features.knowledge.repository.KnowledgeIngredientRepository;
import com.chefkix.culinary.features.knowledge.repository.KnowledgeTechniqueRepository;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfSystemProperty;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;

/** Optional diagnostic replay of a public graph snapshot; not a deployed endpoint test. */
@EnabledIfSystemProperty(named="m02AuditSnapshot",matches=".+")
class LiveGraphEvidenceAuditTest {
    @Test void auditSnapshot() throws Exception {
        var json=new ObjectMapper().findAndRegisterModules();
        var root=json.readTree(Files.readString(Path.of(System.getProperty("m02AuditSnapshot"))));
        var nodes=List.of(json.treeToValue(root.get("data"),KnowledgeIngredient[].class));
        assertThat(nodes).isNotEmpty();
        var repo=mock(KnowledgeIngredientRepository.class);
        when(repo.findAll()).thenReturn(nodes);
        var service=new KnowledgeGraphService(repo,mock(KnowledgeTechniqueRepository.class));
        var labels=List.of("apple","banana","beef","bell pepper","cabbage","carrot","chicken","chili","crab","egg",
                "eggplant","garlic","ginger","jalapeno","kiwi","lemon","lettuce","mango","mushroom","onion",
                "oyster","pea","pork","potato","rice","salmon","shrimp","spinach","tofu","tomato");
        var rows=new ArrayList<Object>();
        int withSources=0, candidates=0, blocked=0;
        for(String label:labels) {
            var response=service.resolvePhotoSubstitutions(new PhotoSubstitutionRequest(label,"",List.of(label),List.of(),List.of()));
            var constrained=service.resolvePhotoSubstitutions(new PhotoSubstitutionRequest(label,"",List.of(label),List.of("soy"),List.of()));
            var unconfirmed=service.resolvePhotoSubstitutions(new PhotoSubstitutionRequest(label,"",List.of("different ingredient"),List.of(),List.of()));
            var pairs=new ArrayList<Object>();
            for(var candidate:response.candidates()) {
                candidates++;
                if(candidate.contextSources()!=null && !candidate.contextSources().isEmpty()) withSources++;
                var pair=new LinkedHashMap<String,Object>();
                pair.put("alternative",candidate.alternative()); pair.put("target_resolved",candidate.targetResolved());
                pair.put("source_titles",candidate.contextSources()==null?List.of():candidate.contextSources().stream().map(s->s.title()).toList());
                pairs.add(pair);
            }
            if(constrained.candidates().isEmpty() && unconfirmed.candidates().isEmpty()) blocked++;
            var row=new LinkedHashMap<String,Object>(); row.put("label",label); row.put("status",response.status());
            row.put("candidates",pairs); row.put("soy_constraint_status",constrained.status());
            row.put("soy_constraint_candidates",constrained.candidates().size()); row.put("unconfirmed_status",unconfirmed.status());
            rows.add(row);
        }
        var result=new LinkedHashMap<String,Object>();
        result.put("scope","Local source-code replay of the public graph snapshot with an explicitly empty saved profile. No UI or live authentication.");
        result.put("nodes",nodes.size()); result.put("labels",labels.size()); result.put("candidates",candidates);
        result.put("candidates_with_pair_sources",withSources); result.put("labels_with_constraint_and_unconfirmed_withheld",blocked);
        result.put("rows",rows);
        Files.writeString(Path.of(System.getProperty("m02AuditOutput")),json.writerWithDefaultPrettyPrinter().writeValueAsString(result));
        assertThat(blocked).isEqualTo(labels.size());
    }
}
