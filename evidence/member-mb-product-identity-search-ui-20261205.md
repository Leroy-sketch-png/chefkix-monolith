# M-B report: Product-graph identity search helper

Date: 2026-12-05
Status: UI helper implemented and published; ingredient identity mapping remains open.

## Purpose

The December 5 M-B handoff asks for one real ChefKix substitution proposal to be connected to the correct original-ingredient and proposed-substitute FooDB Food IDs. A comparison between two arbitrary searchable foods does not establish that they are the pair from a real proposal.

This FE change makes that identity check easier to start from the actual substitution suggestion.

## Implementation

Published in chefkix-fe commit f0dc5508, feat(graph): link substitutions to FooDB identity search.

- The substitution evidence panel links to the Product Explorer with the original ingredient and proposed substitute names prefilled.
- The graph route accepts only bounded search terms and preserves them through sign-in return.
- The Explorer displays the suggestion pair, searches each name in the pinned FooDB subset, and still requires the user to select the exact source record for each side.
- After selection, the Explorer displays the selected food names and Food IDs and can compare the selected records.
- English and Vietnamese copy explains that names are search hints, not proof of identity or substitution suitability.

Relevant FE files: src/components/recipe/CompoundExplanation.tsx; src/app/explore/graph/page.tsx; src/features/graph-explorer/components/GraphExplorer.tsx; src/features/graph-explorer/components/ProductCompositionExplorer.tsx; messages/en.json; messages/vi.json.

## Relation to M-B

The feature reduces the manual steps between a real substitution suggestion and a candidate Food-ID pair for Lead review. It supports evidence collection for the M-B identity bridge; it does not itself create or approve that bridge.

The current exploratory Yogurt to Sour cream pair is not accepted as a verified M-B example: the explanation referred to use in the sauce while the original Yogurt occurs in the chicken marinade step. Keep that pair unresolved until the exact proposal, recipe step, selected records, and mapping are reviewed together.

## Limits and verification status

- No automatic name-to-ID mapping or fuzzy selection was added.
- A no-match result means no record was found in the selected subset; it does not prove the food is absent from all of FooDB.
- FooDB compound-presence overlap does not establish cooking suitability, nutrient equivalence, allergen safety, or replacement validity.
- The FE change passed a whitespace diff check before publication. No application tests were run for this change.
- The published FE commit does not prove a deployed runtime test or Lead acceptance of an ingredient mapping.

## Evidence needed to close M-B

1. Start from a real model proposal whose suggested substitute applies to the correct recipe step.
2. Use the link, select the exact FooDB record for the original and proposed food, and record both Food IDs and the pinned source manifest.
3. Record any ambiguity or no-match as unresolved; do not choose a similar name to force a pair.
4. Have Lead review the proposal-to-step context and both selected IDs. Only then report the pair as verified.
