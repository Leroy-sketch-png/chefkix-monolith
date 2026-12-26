# M-02 lemon and lime source review

## Status

This change is ready for LEAD review. It has not been deployed. M-02 remains open.
The three web cases below use historical images and do not count toward the
fresh independently reviewed cohort. No deployment revision was attested.

## Focused deployed web check

The authenticated browser ran the upload, confirmation, visible card and
unconfirmation sequence sequentially. The report is in
`deployed-focused-20261226.json`. Timing includes upload through the first
visible card and excludes the measured confirmation wait.

| Image | Matching YOLO box | First visible card | Pair source | Time excluding wait |
| --- | --- | --- | --- | --- |
| Lemon | Yes | Lime | No | 5.887 s |
| Chicken | Yes | Tofu | Yes | 9.105 s |
| Rice | No, local vision guard only | Cauliflower rice | Yes | 8.593 s |

No graph requests occurred before confirmation in these three runs. Removing
confirmation cleared the graph in all three. None met the strict 3 s target.
The rice card does not establish YOLO detection. The lemon card does not
establish a sourced substitution. These selected historical cases do not
estimate population accuracy or prove performance on a fresh cohort.

A second replay recorded [confirmation](lemon-confirm.png) and the
[visible card](lemon-visible-card.png) with a marked region. The old deployed
card shows an identity mapping and no pair-specific substitution guide.
The [control replay](deployed-controls-20261226.json) recorded zero graph requests
before confirmation. The hard-negative lemon image produced no label. The
prepared-chicken image produced a chicken label from the local vision guard
without a matching YOLO box. The frozen manifest marks that form out of scope.
The controls were not confirmed, so this replay does not test their graph output
after a deliberate confirmation.

## Proposed change

The existing lemon to lime relation receives a guide only when the observed
ingredient fields, context and ratio match the reviewed data. The
[University of Hawaiʻi at Mānoa citrus guide](https://manoa.hawaii.edu/ctahr/pacificfoodguide/index.php/grown-from-the-ground/citrus-fruits/)
describes lemon and lime as alternatives for flavoring fish and other foods.
It does not verify the graph ratio, an arbitrary scanned dish or allergen
safety. The other lemon edge receives no source from this change. The live
web returned rice vinegar as its other edge, while the repository seed differs.
No graph records or model settings were changed.

The service test checks source propagation for a resolved lime target, the
absence of a source on the other edge and withholding under an unverified
allergen constraint. Source tests also reject changes to the reviewed context,
ratio, target and allergen fields. The isolated targeted Maven run passed
13 tests with zero failures, errors or skips. The receipt contains the tested
file hashes and log hash. Standard CI and deployed verification are still
required after integration.

## LEAD follow-up

Review and deploy the change with the related M-02 changes if accepted. Then
retest lemon, chicken, rice, allergy constraints and unconfirmation on the
deployed site. Record the deployed revision and measure to a visible sourced
card, excluding user confirmation time. Investigate the remaining latency,
YOLO coverage and unresolved graph destinations. Collect and independently
review the frozen fresh cohort before closing M-02.

The browser runner is in `../deployed-recheck-20261226/deployed-followup-20261226.mjs`.
Set the test account and Playwright environment variables described in its
header. Use `M02_AUDIT_CASES=LEMON-01,CHICKEN-01,RICE-01` and a new output path.
