package com.chefkix.config;

import com.chefkix.shared.exception.AppException;
import com.chefkix.culinary.common.enums.RecipeStatus;
import com.chefkix.culinary.common.enums.RecipeVisibility;
import com.chefkix.culinary.features.recipe.repository.RecipeRepository;
import com.chefkix.culinary.features.recipe.repository.custom.RecipeRepositoryImpl;
import org.springframework.data.repository.core.support.RepositoryComposition.RepositoryFragments;
import org.springframework.data.mongodb.repository.support.MongoRepositoryFactory;
import org.springframework.data.domain.PageRequest;
import com.chefkix.shared.exception.ErrorCode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.mongodb.client.MongoClients;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import org.bson.Document;
import org.bson.types.ObjectId;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfSystemProperty;
import org.springframework.data.mongodb.core.MongoTemplate;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.setup.MockMvcBuilders.standaloneSetup;

@EnabledIfSystemProperty(named = "publicRecipeSummaryTestMongoPort", matches = "[0-9]{4,5}")
class PublicDiscoveryMongoTest {
    @Test
    void staleIndexAndOutage() throws Exception {
        int port = Integer.getInteger("publicRecipeSummaryTestMongoPort");
        assertTrue(port > 1024 && port != 27017 && port < 65536);
        String db = "discovery_" + UUID.randomUUID().toString().replace("-", "");
        try (var client = MongoClients.create("mongodb://127.0.0.1:" + port + "/?serverSelectionTimeoutMS=3000")) {
            try {
                var mongo = new MongoTemplate(client, db);
                var recipes = mongo.getCollection("recipes");
                var id = new ObjectId();
                var hidden = new ObjectId();
                recipes.insertOne(new Document("_id", id).append("title","Lime Bowl")
                        .append("status","PUBLISHED").append("recipeVisibility","PUBLIC")
                        .append("totalTimeMinutes",20).append("internalNote","SECRET"));
                for (String visibility : new String[]{"PRIVATE", null, "FRIENDS_ONLY","PUBLIC"}) {
                    recipes.insertOne(new Document("_id","PRIVATE".equals(visibility) ? hidden : new ObjectId())
                            .append("title","Lime Bowl SECRET").append("recipeVisibility",visibility)
                            .append("status","PUBLIC".equals(visibility) ? "DRAFT" : "PUBLISHED"));
                }
                var index = mock(TypesenseService.class);
                var json = new ObjectMapper();
                var mvc = standaloneSetup(new SearchController(index, mongo, json, "http://localhost", "")).build();
                var stale = Map.<String,Object>of("found",2,"hits", List.of(
                        Map.of("document",Map.of("id",hidden.toHexString(),"title","SECRET")),
                        Map.of("document",Map.of("id",id.toHexString(),"title","Lime Bowl"))));
                when(index.search(eq("recipes"),any())).thenReturn(stale);
                when(index.searchOrEmpty(eq("recipes"),any())).thenReturn(stale);
                for (var path : List.of("/search","/search/autocomplete")) {
                    var body = mvc.perform(get(path).param("q","Lime Bowl").param("type","recipes"))
                            .andReturn().getResponse().getContentAsString();
                    assertFalse(body.contains("SECRET"),body);
                    assertEquals(1,json.readTree(body).at("/data/recipes/found").asInt());
                }
                recipes.updateOne(new Document("_id",id),new Document("$set",new Document("recipeVisibility","PRIVATE")));
                var body = mvc.perform(get("/search").param("q","Lime Bowl").param("type","recipes"))
                        .andReturn().getResponse().getContentAsString();
                assertFalse(body.contains(id.toHexString()),body);
                recipes.updateOne(new Document("_id",id),new Document("$set",new Document("recipeVisibility","PUBLIC")));
                recipes.updateMany(new Document(), new Document("$set", new Document("userId","creator")));
                var repo = new MongoRepositoryFactory(mongo).getRepository(RecipeRepository.class,
                        RepositoryFragments.just(new RecipeRepositoryImpl(mongo)));
                var profile = repo.findByUserIdAndStatusAndRecipeVisibilityOrderByCreatedAtDesc(
                        "creator", RecipeStatus.PUBLISHED, RecipeVisibility.PUBLIC, PageRequest.of(0,10));
                assertEquals(1, profile.getTotalElements());
                assertEquals(id.toHexString(), profile.getContent().getFirst().getId());
                assertEquals(1, repo.findPublishedForIngredientMatching().size());
                var other = new ObjectId();
                recipes.insertOne(new Document("_id",other).append("title","Other Lime Bowl")
                        .append("status","PUBLISHED").append("recipeVisibility","PUBLIC"));
                doReturn(Map.of("hits", List.of(Map.of("document", Map.of("id",other.toHexString())))))
                        .when(index).search(eq("recipes"),any());
                var missed = mvc.perform(get("/search").param("q","Lime Bowl").param("limit","1"))
                        .andReturn().getResponse().getContentAsString();
                assertEquals(id.toHexString(),json.readTree(missed).at("/data/recipes/hits/0/document/id").asText());
                assertEquals(2,json.readTree(missed).at("/data/recipes/found").asInt());
                var second = mvc.perform(get("/search").param("q","Lime Bowl").param("limit","1").param("page","2"))
                        .andReturn().getResponse().getContentAsString();
                assertEquals(other.toHexString(), json.readTree(second).at("/data/recipes/hits/0/document/id").asText());
                doThrow(new AppException(ErrorCode.SEARCH_SERVICE_UNAVAILABLE)).when(index).search(anyString(), any());
                for (String type : List.of("recipes","all")) {
                    var result = mvc.perform(get("/search").param("type",type).param("q","lime bowl").param("limit","1"))
                            .andReturn().getResponse().getContentAsString();
                    assertEquals(id.toHexString(),json.readTree(result).at("/data/recipes/hits/0/document/id").asText(),result);
                    assertFalse(result.contains("SECRET"));
                }
                var filtered = mvc.perform(get("/search").param("type","recipes").param("q","lime").param("maxTime","10"))
                        .andReturn().getResponse().getContentAsString();
                assertEquals(0,json.readTree(filtered).at("/data/recipes/found").asInt(-1));
            } finally {
                client.getDatabase(db).drop();
            }
        }
    }
}
