"""Narrow integration of the shared policy into both monolith checkouts."""
import pathlib
from importlib.machinery import SourceFileLoader

ROOT=pathlib.Path(__file__).resolve().parents[3]
helper=SourceFileLoader('policy_install_helper',str(pathlib.Path(__file__).with_name('install-ingredient-policy-ai.py'))).load_module()
JAVA='culinary/src/main/java/com/chefkix/culinary/'


def main():
    for repo in ['chefkix-monolith','.local-demo-20261231/chefkix-monolith']:
        base=ROOT/repo
        for filename in [JAVA+'features/knowledge/service/IngredientPolicyGateway.java',JAVA+'features/knowledge/controller/IngredientPolicyController.java']:
            if repo!='chefkix-monolith': helper.save(base/filename,(ROOT/'chefkix-monolith'/filename).read_text(encoding='utf-8'))
        client=base/JAVA/'common/client/AIRestClient.java';text=client.read_text(encoding='utf-8')
        if 'evaluateIngredientPolicy(' not in text:
            marker='    public AIProcessResponse processRecipe('
            pos=text.index(marker)
            method='''    public Map<String, Object> evaluateIngredientPolicy(Map<String, Object> request) {
        AIServiceResponse<Map<String, Object>> wrapper = webClient.post()
                .uri("/api/v1/ingredient-policy/evaluate")
                .contentType(MediaType.APPLICATION_JSON).bodyValue(request).retrieve()
                .bodyToMono(new ParameterizedTypeReference<AIServiceResponse<Map<String, Object>>>() {})
                .block(Duration.ofSeconds(20));
        if (wrapper == null || !wrapper.isSuccess() || wrapper.getData() == null)
            throw new AppException(ErrorCode.AI_SERVICE_UNAVAILABLE);
        return wrapper.getData();
    }

'''
            helper.save(client,text[:pos]+method+text[pos:])
        service=base/JAVA/'features/knowledge/service/KnowledgeGraphService.java';text=service.read_text(encoding='utf-8')
        if 'IngredientPolicyGateway policyGateway' not in text:
            text=text.replace('@RequiredArgsConstructor\n','')
            marker='    KnowledgeTechniqueRepository techniqueRepo;'
            assert marker in text
            text=text.replace(marker,marker+'''
    IngredientPolicyGateway policyGateway;

    @org.springframework.beans.factory.annotation.Autowired
    public KnowledgeGraphService(KnowledgeIngredientRepository ingredientRepo,
            KnowledgeTechniqueRepository techniqueRepo, IngredientPolicyGateway policyGateway) {
        this.ingredientRepo = ingredientRepo; this.techniqueRepo = techniqueRepo;
        this.policyGateway = policyGateway;
    }

    /** Compatibility for isolated legacy repository tests; production injects the shared gateway. */
    public KnowledgeGraphService(KnowledgeIngredientRepository ingredientRepo,
            KnowledgeTechniqueRepository techniqueRepo) {
        this(ingredientRepo, techniqueRepo, null);
    }
''',1)
            marker='        if (allergens.isEmpty() && dietaryConstraints.isEmpty()) {'
            assert marker in text
            shared='''        if (policyGateway != null) {
            List<String> names = edges.stream().map(KnowledgeIngredient.Substitution::getAlternative)
                    .filter(name -> name != null && !name.isBlank()).toList();
            if (names.isEmpty()) return photoSubstitutionResult("no_graph_edges", dishName,
                    source.ingredient().getCanonicalName(), allergens, List.of(), 0, 0);
            Map<String, Object> evaluated = policyGateway.evaluate(sourceText, names, allergens,
                    dietaryConstraints, "", dishName, null, "", "vi", false);
            @SuppressWarnings("unchecked")
            List<Map<String, Object>> rows = (List<Map<String, Object>>) evaluated.get("results");
            Map<String, Map<String, Object>> byName = new LinkedHashMap<>();
            rows.forEach(row -> byName.put((String) row.get("candidate"), row));
            List<PhotoSubstitutionResponse.Candidate> accepted = new ArrayList<>();
            int blocked = 0, withheld = 0;
            for (KnowledgeIngredient.Substitution edge : edges) {
                if (edge.getAlternative() == null || edge.getAlternative().isBlank()) continue;
                Map<String, Object> row = byName.get(edge.getAlternative());
                Map<?, ?> assessment = row == null ? Map.of() : (Map<?, ?>) row.get("allergenAssessment");
                if ("blocked".equals(assessment.get("decision"))) { blocked++; continue; }
                if (!"allow_bounded".equals(assessment.get("decision"))) { withheld++; continue; }
                var target = identities.resolve(edge.getAlternative());
                accepted.add(new PhotoSubstitutionResponse.Candidate(edge.getAlternative(), edge.getContext(),
                        edge.getRatio(), target.ingredient() != null,
                        FoodbIngredientIdentityCatalog.resolvePair(sourceText, edge.getAlternative()),
                        MemberPhotoGraphCatalog.culinaryUses(source.ingredient(), edge),
                        PhotoSubstitutionContextSources.forRelation(source.ingredient(), edge), row));
            }
            String outcome = !accepted.isEmpty() ? "recommendations"
                    : withheld > 0 ? "constraint_evidence_incomplete" : "no_candidates_after_filter";
            return photoSubstitutionResult(outcome, dishName, source.ingredient().getCanonicalName(),
                    allergens, accepted, withheld, blocked);
        }

'''
            helper.save(service,text.replace(marker,shared+marker,1))
        dto=base/JAVA/'features/knowledge/dto/PhotoSubstitutionResponse.java';text=dto.read_text(encoding='utf-8')
        if 'ingredientPolicy)' not in text:
            old='''                            List<ContextSource> contextSources) {
    }'''
            new='''                            List<ContextSource> contextSources, java.util.Map<String, Object> ingredientPolicy) {
        public Candidate(String alternative, String context, Double ratio, boolean targetResolved,
                         ProductGraphPairIdentity productGraphIdentity, List<CulinaryUse> culinaryUses,
                         List<ContextSource> contextSources) {
            this(alternative, context, ratio, targetResolved, productGraphIdentity, culinaryUses, contextSources, null);
        }
    }'''
            assert old in text
            helper.save(dto,text.replace(old,new,1))
    print('Monolith shared policy adapter, authenticated endpoint and scan gate integrated.')


if __name__=='__main__':main()
