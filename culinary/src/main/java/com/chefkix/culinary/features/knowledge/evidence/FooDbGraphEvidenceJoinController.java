package com.chefkix.culinary.features.knowledge.evidence;

import com.chefkix.culinary.features.knowledge.evidence.GraphEvidenceContractV1.Response;
import com.chefkix.culinary.features.knowledge.evidence.FooDbT395CrosswalkResolver.CrosswalkProvenance;
import com.chefkix.culinary.features.knowledge.evidence.FooDbT395CrosswalkResolver.Identity;
import com.chefkix.culinary.features.knowledge.evidence.FooDbT395CrosswalkResolver.Lookup;
import com.chefkix.culinary.features.knowledge.evidence.FooDbT395CrosswalkResolver.LookupStatus;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.util.regex.Pattern;

/** Authenticated Food.id-to-T395 join. Pending name candidates never reach the graph provider. */
@RestController
public class FooDbGraphEvidenceJoinController {
    public static final String ROUTE = "/graph/evidence/foodb-pair";
    private static final Pattern NUMERIC_ID = Pattern.compile("0|[1-9][0-9]*");

    private final FooDbT395CrosswalkResolver crosswalk;
    private final GraphEvidenceController graphEvidence;

    public FooDbGraphEvidenceJoinController(FooDbT395CrosswalkResolver crosswalk,
                                            GraphEvidenceController graphEvidence) {
        this.crosswalk = crosswalk;
        this.graphEvidence = graphEvidence;
    }

    @GetMapping(ROUTE)
    @PreAuthorize("isAuthenticated()")
    public ResponseEntity<FoodbPairResponse> getFoodbPairEvidence(
            @RequestParam("sourceFoodId") String sourceFoodId,
            @RequestParam("candidateFoodId") String candidateFoodId) {
        if (!validFoodId(sourceFoodId) || !validFoodId(candidateFoodId)) {
            return ResponseEntity.badRequest().body(response(JoinStatus.UNAVAILABLE, JoinReason.INVALID_FOOD_ID,
                    null, null, null, null));
        }

        Lookup source = crosswalk.resolve(sourceFoodId);
        Lookup candidate = crosswalk.resolve(candidateFoodId);
        CrosswalkProvenance provenance = source.provenance() != null
                ? source.provenance() : candidate.provenance();
        if (source.status() == LookupStatus.UNAVAILABLE || candidate.status() == LookupStatus.UNAVAILABLE) {
            return unavailable(JoinReason.CROSSWALK_UNAVAILABLE, source, candidate, provenance, null);
        }
        if (source.status() == LookupStatus.INVALID_ID || candidate.status() == LookupStatus.INVALID_ID) {
            return ResponseEntity.badRequest().body(response(JoinStatus.UNAVAILABLE, JoinReason.INVALID_FOOD_ID,
                    endpoint(source), endpoint(candidate), provenance, null));
        }
        if (source.status() == LookupStatus.NOT_FOUND || candidate.status() == LookupStatus.NOT_FOUND) {
            return unavailable(JoinReason.FOOD_ID_NOT_IN_CROSSWALK, source, candidate, provenance, null);
        }
        if (source.status() == LookupStatus.AMBIGUOUS || candidate.status() == LookupStatus.AMBIGUOUS) {
            return unavailable(JoinReason.CROSSWALK_AMBIGUOUS, source, candidate, provenance, null);
        }
        if (source.status() == LookupStatus.UNMAPPED || candidate.status() == LookupStatus.UNMAPPED) {
            return unavailable(JoinReason.CROSSWALK_UNMAPPED, source, candidate, provenance, null);
        }
        if (source.status() == LookupStatus.PENDING_REVIEW || candidate.status() == LookupStatus.PENDING_REVIEW) {
            return unavailable(JoinReason.CROSSWALK_REVIEW_REQUIRED, source, candidate, provenance, null);
        }
        if (source.status() != LookupStatus.RESOLVED || candidate.status() != LookupStatus.RESOLVED
                || source.identity() == null || candidate.identity() == null
                || source.identity().t395CanonicalId() == null || candidate.identity().t395CanonicalId() == null) {
            return unavailable(JoinReason.CROSSWALK_UNAVAILABLE, source, candidate, provenance, null);
        }

        ResponseEntity<Response> evidence = graphEvidence.getEvidence(
                source.identity().t395CanonicalId(), candidate.identity().t395CanonicalId());
        if (evidence.getStatusCode().is2xxSuccessful() && evidence.getBody() != null
                && evidence.getBody().status() == GraphEvidenceContractV1.ResponseStatus.AVAILABLE) {
            return ResponseEntity.ok(response(JoinStatus.AVAILABLE, null,
                    endpoint(source), endpoint(candidate), provenance, evidence.getBody()));
        }
        return ResponseEntity.status(HttpStatus.SERVICE_UNAVAILABLE).body(response(
                JoinStatus.UNAVAILABLE, JoinReason.GRAPH_EVIDENCE_UNAVAILABLE,
                endpoint(source), endpoint(candidate), provenance, evidence.getBody()));
    }

    private static boolean validFoodId(String id) {
        return id != null && NUMERIC_ID.matcher(id).matches();
    }

    private static ResponseEntity<FoodbPairResponse> unavailable(JoinReason reason, Lookup source,
                                                                  Lookup candidate,
                                                                  CrosswalkProvenance provenance,
                                                                  Response evidence) {
        return ResponseEntity.status(HttpStatus.SERVICE_UNAVAILABLE).body(response(JoinStatus.UNAVAILABLE,
                reason, endpoint(source), endpoint(candidate), provenance, evidence));
    }

    private static FoodbIdentity endpoint(Lookup lookup) {
        if (lookup == null) return null;
        Identity identity = lookup.identity();
        return new FoodbIdentity(lookup.status(), identity == null ? null : identity.foodDbFoodId(),
                identity == null ? null : identity.foodDbName(),
                identity == null || identity.candidateT395CanonicalIds().isEmpty()
                        ? null : identity.candidateT395CanonicalIds().get(0),
                identity == null ? null : identity.candidateT395DisplayName(),
                identity == null ? null : identity.t395CanonicalId(),
                identity == null ? null : identity.reviewStatus(),
                identity == null ? null : identity.approvedBy(),
                identity == null ? null : identity.approvalReference());
    }

    private static FoodbPairResponse response(JoinStatus status, JoinReason reason, FoodbIdentity source,
                                               FoodbIdentity candidate, CrosswalkProvenance provenance,
                                               Response graphEvidence) {
        return new FoodbPairResponse(FooDbT395CrosswalkResolver.CONTRACT, status, reason,
                source, candidate, provenance, graphEvidence);
    }

    public enum JoinStatus { AVAILABLE, UNAVAILABLE }
    public enum JoinReason {
        INVALID_FOOD_ID, CROSSWALK_UNAVAILABLE, FOOD_ID_NOT_IN_CROSSWALK,
        CROSSWALK_UNMAPPED, CROSSWALK_AMBIGUOUS, CROSSWALK_REVIEW_REQUIRED,
        GRAPH_EVIDENCE_UNAVAILABLE
    }

    public record FoodbPairResponse(String contractVersion, JoinStatus status, JoinReason reason,
                                    FoodbIdentity source, FoodbIdentity candidate,
                                    CrosswalkProvenance crosswalkProvenance, Response graphEvidence) {}

    public record FoodbIdentity(LookupStatus status, String foodDbFoodId, String foodDbName,
                                String candidateT395CanonicalId, String candidateT395DisplayName,
                                String resolvedT395CanonicalId, String reviewStatus,
                                String approvedBy, String approvalReference) {}
}
