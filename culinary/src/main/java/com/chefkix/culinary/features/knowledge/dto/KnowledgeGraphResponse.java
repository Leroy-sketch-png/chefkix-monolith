package com.chefkix.culinary.features.knowledge.dto;

import java.util.List;

public record KnowledgeGraphResponse(List<Node> nodes, List<Edge> edges, long totalNodeCount, boolean hasMore) {
    public record Node(String id, String name, String category, List<String> allergenFlags,
                       String ckiId, String ckiStatus) {
        public Node(String id, String name, String category, List<String> allergenFlags) {
            this(id, name, category, allergenFlags, null, null);
        }
    }
    public record Edge(String source, String target, String type, Double confidence, String context,
                       Double substitutionRatio, String sourceCkiId, String targetCkiId) {
        public Edge(String source, String target, String type, Double confidence, String context,
                    Double substitutionRatio) {
            this(source, target, type, confidence, context, substitutionRatio, null, null);
        }
    }
}
