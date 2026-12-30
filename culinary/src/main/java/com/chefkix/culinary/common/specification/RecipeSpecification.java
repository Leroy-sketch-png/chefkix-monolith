package com.chefkix.culinary.common.specification;

import com.chefkix.culinary.common.dto.query.RecipeSearchQuery;
import org.springframework.data.mongodb.core.query.Criteria;
import org.springframework.util.StringUtils;

import java.util.ArrayList;
import java.util.List;
import java.util.regex.Pattern;

public class RecipeSpecification {

    /**
     */
    public static Criteria getCriteria(RecipeSearchQuery queryDto) {
        List<Criteria> criteriaList = new ArrayList<>();

        criteriaList.add(Criteria.where("status").is("PUBLISHED"));

        if (StringUtils.hasText(queryDto.getCurrentUserId()) && !"anonymousUser".equals(queryDto.getCurrentUserId())) {
            List<Criteria> visibilityCriteria = new ArrayList<>();
            visibilityCriteria.add(Criteria.where("recipeVisibility").is("PUBLIC"));
            visibilityCriteria.add(Criteria.where("userId").is(queryDto.getCurrentUserId()));
            if (queryDto.getFriendIds() != null && queryDto.getFriendIds().stream().anyMatch(StringUtils::hasText)) {
                visibilityCriteria.add(new Criteria().andOperator(
                        Criteria.where("recipeVisibility").is("FRIENDS_ONLY"),
                        Criteria.where("userId").in(queryDto.getFriendIds().stream().filter(StringUtils::hasText).toList())
                ));
            }
            criteriaList.add(new Criteria().orOperator(visibilityCriteria.toArray(new Criteria[0])));
        } else {
            criteriaList.add(Criteria.where("recipeVisibility").is("PUBLIC"));
        }

        if (StringUtils.hasText(queryDto.getQuery())) {
            String escaped = Pattern.quote(queryDto.getQuery().trim());
            String regex = ".*" + escaped + ".*";
            List<Criteria> matches = new ArrayList<>(List.of(
                    Criteria.where("title").regex(regex, "i"),
                    Criteria.where("description").regex(regex, "i"),
                    Criteria.where("fullIngredientList.name").regex(regex, "i")));
            var editorial = EditorialRecipeSearch.sourceKeyPrefix(queryDto.getQuery());
            if (editorial != null) matches.add(Criteria.where("editorialSourceKey").regex(editorial));
            criteriaList.add(new Criteria().orOperator(matches.toArray(Criteria[]::new)));
        }

        if (queryDto.getDifficulty() != null) {
            criteriaList.add(Criteria.where("difficulty").is(queryDto.getDifficulty()));
        }
        if (queryDto.getDifficulties() != null && !queryDto.getDifficulties().isEmpty()) {
            criteriaList.add(Criteria.where("difficulty").in(queryDto.getDifficulties()));
        }

        if (StringUtils.hasText(queryDto.getCuisineType())) {
            criteriaList.add(Criteria.where("cuisineType").is(queryDto.getCuisineType()));
        }
        if (queryDto.getCuisineTypes() != null && !queryDto.getCuisineTypes().isEmpty()) {
            criteriaList.add(Criteria.where("cuisineType").in(queryDto.getCuisineTypes()));
        }

        if (queryDto.getMaxTimeMinutes() != null) {
            criteriaList.add(Criteria.where("totalTimeMinutes").lte(queryDto.getMaxTimeMinutes()));
        }

        if (queryDto.getDietaryTags() != null && !queryDto.getDietaryTags().isEmpty()) {
            criteriaList.add(Criteria.where("dietaryTags").all(queryDto.getDietaryTags()));
        }

        if (queryDto.getMinRating() != null) {
            criteriaList.add(Criteria.where("averageRating").gte(queryDto.getMinRating()));
        }

        if (queryDto.getQualityTier() != null) {
            criteriaList.add(Criteria.where("qualityTier").is(queryDto.getQualityTier()));
        }

        return new Criteria().andOperator(criteriaList.toArray(new Criteria[0]));
    }
}
