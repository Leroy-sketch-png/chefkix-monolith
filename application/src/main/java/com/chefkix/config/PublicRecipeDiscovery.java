package com.chefkix.config;

import com.chefkix.shared.exception.AppException;
import com.chefkix.culinary.common.specification.EditorialRecipeSearch;
import com.chefkix.shared.exception.ErrorCode;
import java.util.*;
import java.util.function.Supplier;
import java.util.regex.Pattern;
import org.bson.Document;
import org.bson.types.ObjectId;
import org.springframework.data.domain.Sort;
import org.springframework.data.mongodb.core.MongoTemplate;
import org.springframework.data.mongodb.core.query.Criteria;
import org.springframework.data.mongodb.core.query.Query;

/** Index results are ranking hints only. Never forward stale documents, highlights or totals. */
record PublicRecipeDiscovery(MongoTemplate mongo, List<String> difficulty, List<String> cuisine,
        List<String> dietary, Integer maxTime, Double minRating, String qualityTier) {

    // One bounded index window; never infer a public count from unverified later hits.
    static final int WINDOW = 250;

    static boolean hasEditorialAlias(MongoTemplate mongo, String text) {
        Pattern key = EditorialRecipeSearch.sourceKeyPrefix(text);
        if (key == null) return false;
        return mongo.exists(Query.query(Criteria.where("status").is("PUBLISHED")
                .and("recipeVisibility").is("PUBLIC").and("editorialSourceKey").regex(key)), "recipes");
    }

    Map<String, Object> search(String text, int limit, int page, Supplier<Map<String, Object>> index) {
        Map<String, Object> result;
        try {
            result = index.get();
        } catch (AppException ex) {
            if (ex.getErrorCode() != ErrorCode.SEARCH_SERVICE_UNAVAILABLE) throw ex;
            result = Map.of();
        }
        var ids = new LinkedHashSet<String>();
        if (result != null && result.get("hits") instanceof List<?> hits) {
            for (var hit : hits) {
                if (hit instanceof Map<?, ?> h && h.get("document") instanceof Map<?, ?> doc
                        && doc.get("id") instanceof String id && !id.isBlank()) ids.add(id);
            }
        }
        var verified = new HashMap<String, Document>();
        if (!ids.isEmpty()) {
            List<Object> keys = new ArrayList<>(ids);
            ids.stream().filter(ObjectId::isValid).map(ObjectId::new).forEach(keys::add);
            for (var doc : mongo.find(query().addCriteria(Criteria.where("_id").in(keys)), Document.class, "recipes"))
                verified.put(doc.get("_id").toString(), doc);
        }
        var ordered = new LinkedHashMap<String, Document>();
        String term = text.strip();
        // A failed write can leave the index healthy but missing a newly published exact title.
        if (!term.isEmpty()) {
            var exactTitles = query().addCriteria(Criteria.where("title").regex("^" + Pattern.quote(term) + "$", "i"))
                    .with(Sort.by(Sort.Direction.DESC, "createdAt", "_id")).limit(WINDOW);
            for (var doc : mongo.find(exactTitles, Document.class, "recipes"))
                ordered.put(doc.get("_id").toString(), doc);
            Pattern editorial = EditorialRecipeSearch.sourceKeyPrefix(term);
            if (editorial != null) {
                var aliases = query().addCriteria(Criteria.where("editorialSourceKey").regex(editorial))
                        .with(Sort.by(Sort.Direction.DESC, "createdAt", "_id")).limit(WINDOW);
                for (var doc : mongo.find(aliases, Document.class, "recipes"))
                    ordered.put(doc.get("_id").toString(), doc);
            }
        }
        if (!term.isEmpty() && verified.isEmpty() && ordered.size() < WINDOW) {
            String literal = Pattern.quote(term);
            var titles = query().addCriteria(Criteria.where("title").regex(literal, "i"))
                    .with(Sort.by(Sort.Direction.DESC, "createdAt", "_id"))
                    .limit(WINDOW);
            for (var doc : mongo.find(titles, Document.class, "recipes"))
                ordered.put(doc.get("_id").toString(), doc);
        }
        for (String id : ids) if (verified.containsKey(id)) ordered.put(id, verified.get(id));
        var docs = ordered.values().stream().limit(WINDOW).skip((long) (page - 1) * limit).limit(limit)
                .map(TypesenseDataSyncer::mongoRecipeToDocument).toList();
        var authors = new HashMap<String, TypesenseDataSyncer.PublicAuthor>();
        var authorIds = docs.stream().map(doc -> Objects.toString(doc.get("authorId"), ""))
                .filter(id -> !id.isBlank()).toList();
        if (!authorIds.isEmpty()) {
            Query profiles = Query.query(Criteria.where("userId").in(authorIds));
            profiles.fields().include("userId", "displayName", "username", "avatarUrl", "verified");
            for (var profile : mongo.find(profiles, Document.class, "user_profiles")) {
                var author = TypesenseDataSyncer.publicAuthorFrom(profile);
                authors.put(author.userId(), author);
            }
        }
        var hits = docs.stream().map(doc -> Map.of("document",
                TypesenseDataSyncer.withAuthor(doc, authors.get(doc.get("authorId"))))).toList();
        return Map.of("hits", hits, "found", Math.min(WINDOW, ordered.size()), "page", page);
    }

    private Query query() {
        Criteria c = Criteria.where("status").is("PUBLISHED").and("recipeVisibility").is("PUBLIC");
        if (difficulty != null && !difficulty.isEmpty()) c.and("difficulty").in(exact(difficulty));
        if (cuisine != null && !cuisine.isEmpty()) c.and("cuisineType").in(exact(cuisine));
        if (dietary != null && !dietary.isEmpty()) c.and("dietaryTags").all(exact(dietary));
        if (maxTime != null) c.and("totalTimeMinutes").lte(maxTime);
        if (minRating != null) c.and("averageRating").gte(minRating);
        if (qualityTier != null) c.and("qualityTier").in(exact(List.of(qualityTier, qualityTier.replace(' ', '_'))));
        Query q = Query.query(c);
        q.fields().include("title","description","cuisineType","difficulty","totalTimeMinutes","cookCount",
                "averageRating","xpReward","qualityTier","fullIngredientList.name","dietaryTags","userId","editorialAuthorKey",
                "coverImageUrl","createdAt");
        return q;
    }

    private static List<Pattern> exact(List<String> values) {
        return values.stream().map(v -> Pattern.compile("^" + Pattern.quote(v.strip()) + "$",
                Pattern.CASE_INSENSITIVE)).toList();
    }
}
