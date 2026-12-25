package com.chefkix.culinary.features.knowledge.repository;

import com.chefkix.culinary.features.knowledge.entity.KnowledgeIngredient;
import org.springframework.data.mongodb.repository.MongoRepository;
import org.springframework.data.mongodb.repository.Query;
import org.springframework.data.mongodb.repository.Update;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;

import java.util.Collection;
import java.util.List;
import java.util.Optional;

public interface KnowledgeIngredientRepository extends MongoRepository<KnowledgeIngredient, String> {

    /** Atomic additive migration; does not overwrite curated properties or timestamps. */
    @Query("{ '_id': ?0 }")
    @Update(pipeline = "{ '$set': { 'aliases': { '$setUnion': [ { '$ifNull': [ '$aliases', [] ] }, { '$literal': ?1 } ] } } }")
    long addReviewedAliasesById(String id, List<String> aliases);

    @Query("{ '_id': ?0, 'canonicalName': ?1 }")
    @Update("{ '$pull': { 'aliases': { '$in': ?2 } } }")
    long removeRetiredTomatoAliases(String id, String canonicalName, List<String> aliases);

    Optional<KnowledgeIngredient> findByCanonicalName(String canonicalName);

    List<KnowledgeIngredient> findByCanonicalNameIn(Collection<String> canonicalNames);

    List<KnowledgeIngredient> findByAliasesIn(Collection<String> aliases);

    List<KnowledgeIngredient> findByCategory(String category);

    @Query("{ '$or': [ " +
            "{ 'canonicalName': { '$regex': ?0, '$options': 'i' } }, " +
            "{ 'name': { '$regex': ?0, '$options': 'i' } }, " +
            "{ 'aliases': { '$regex': ?0, '$options': 'i' } } " +
            "] }")
    List<KnowledgeIngredient> searchByNameOrAlias(String pattern);

    @Query("{ '$or': [ " +
            "{ 'canonicalName': { '$regex': ?0, '$options': 'i' } }, " +
            "{ 'name': { '$regex': ?0, '$options': 'i' } }, " +
            "{ 'aliases': { '$regex': ?0, '$options': 'i' } } " +
            "] }")
    Page<KnowledgeIngredient> searchByNameOrAlias(String pattern, Pageable pageable);

    @Query("{ 'substitutions': { '$exists': true, '$ne': [] } }")
    List<KnowledgeIngredient> findAllWithSubstitutions();

    boolean existsByCanonicalName(String canonicalName);
}
