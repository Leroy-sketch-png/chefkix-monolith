# M-02 downloaded-candidate audit disposition — 2026-12-11

## Decision

The Open Images V7 and Roboflow v4 downloads are **candidate-supply audits only**. They are not the fresh prospective M-02 cohort, are not scored by the ChefKix detector, and do not count toward M-02 accuracy or latency. The current LEAD protocol requires original permitted captures after the pinned checkpoint run timestamp; downloaded/reused photos and derivatives cannot fill that lane. No inference, timing run, training, or threshold tuning was performed for these audits.

## Aggregate findings

| Candidate source | Aggregate outcome | Why it is not admissible for the fresh cohort |
| --- | --- | --- |
| Open Images V7 | Exact human-verified taxonomy has at least 50 positive image IDs for 19/30 ChefKix classes and 50 negatives for 11/30. A local queue selected 1,976 class-image rows across 1,840 distinct images. | Images were downloaded; source-page rights, raw-form fit, complete 30-class labels, duplicate groups, and overlap with the pinned checkpoint remain unresolved. The downloaded set is ineligible under the fresh-capture rule. |
| Open Images OOS candidates | 60 target-photo candidates were selected. | They are not verified OOS-only: Open Images lacks complete verified-absence labels for all ChefKix classes, and spot checks found supported ingredients in candidate dishes. |
| Open Images visual pilot | 66 images were locally downloaded (49 test-split and 17 validation-split); the manual screen had 83 rows, of which 50 were provisional present, 8 not-present, 8 uncertain, and 17 not reviewed. The 98 box rows were only provisionally screened (89 visually consistent, 9 disagreement/scope flags). | The review is incomplete, label rows cover a different candidate batch from the 66 photos, and the visual judgments are not frozen human ground truth. |
| Open Images food-form triage | A separate 104-photo subset covered beef (50), rice (50), salmon (1), and tofu (3). The first-pass screen found 5 likely raw/unprepared beef, 3 dry rice, 44 cooked/served beef, 47 cooked/served rice, 1 smoked/served salmon, and 3 cooked/served tofu. | This is an assistant visual screen, not accepted labels, and does not establish eligible raw-form or rights coverage. |
| Roboflow FOOD-INGREDIENTS v4 | Archive contains 9,734 image/label pairs versus 9,780 claimed in its README. Audit found exact test-to-train/validation copies. The filtered inventory has candidates for only 18/30 target classes; its largest class has at most 15 candidate scenes after known duplicate collapse. | The download is not an original fresh capture set. Checkpoint training overlap, source-page/image rights, food-form scope, annotation completeness, and human review remain unresolved. It cannot support an independent cohort claim. |

Additional Roboflow archive checks found 21,922 box rows and 921 segmentation polygons, 24 empty label files, no malformed rows or invalid class IDs/coordinates, and 66 exact-image hash groups spanning dataset splits. Thirty-six test entries had exact copies in train/validation; eight duplicate groups had different class-ID sets. These are archive-integrity findings only, not detector scores or accepted labels.

## Pushed aggregate artifacts

These files contain per-class/source counts, not image bytes, source-page URLs, local paths, or per-image hashes/IDs:

- [Open Images human-label availability by class](m02_openimages_human_label_availability_20261210.csv)
- [Roboflow class mapping and split counts](m02_roboflow_v4_class_mapping_20261210.csv)
- [Roboflow cohort-supply gap by class](m02_roboflow_v4_cohort_supply_gap_20261210.csv)
- [Sanitized machine-readable audit result](m02_candidate_audit_summary_20261211.json)

Per-image manifests, review sheets, candidate queues with image identifiers, contact sheets, downloaded photos, and local compose overrides remain local. No USDA nutrient rows or restricted T395 bundle data are included.

## Interpretation and next action

These audits show that downloadable sources do not satisfy the current fresh-photo admission rule and that candidate labels/forms are incomplete. They do not establish model performance. Continue with original, permitted captures; freeze all 30 class labels and capture provenance before inference; then run the pinned checkpoint at confidence `0.20` and retain every error, abstention, miss, false positive, and end-to-end timing attempt. The cohort denominators and thresholds remain those in the [frozen M-02 protocol](member-m02-threshold-proposal-20261209.md).
