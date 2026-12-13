# M-02 baseline image curation

## Purpose and scope

The images form a small integration diagnostic for Lemon, Chicken, and Rice, plus hard-negative and out-of-scope controls. The three targets were chosen to expose distinct graph and detector paths. This is a scoped 14-image diagnostic, not a representative production sample and not the separate 30-class detector cohort.

## Inclusion rules applied

- The target ingredient is plainly recognizable from the image and its source-page description.
- Positive examples show the intended raw/uncooked form: whole or cut lemon, raw chicken, or dry uncooked rice.
- Images give a useful visual signal (subject visible, not merely a sliver or heavily obscured object) and enough resolution for a baseline upload. Every committed image is at least 720 pixels on each side after download; exact dimensions and hashes are in `frozen-manifest.csv`.
- Conditions vary within each target: clean whole-fruit presentation, cut/contextual lemon, raw chicken slices/butcher display/mixed cuts, and rice in bowl/kitchen/close-up contexts.
- Controls cover a visually similar citrus hard negative (lime), a form mismatch (cooked chicken for the raw-chicken scope), and unsupported foods (butter, milk, bread).
- Each source is recorded in `source-attribution.csv`. The selected sources are marked CC0, CC BY, CC BY-SA, or public domain there. Preserve the source-specific attribution and license when reusing an image; the CSV includes the direct source page and original-file URL.

## Frozen set

There are 14 images: 9 positive images (3 per target class) and 5 controls. The set was frozen before inference at `2026-12-13T17:52:29.8897353Z` UTC. The manifest contains labels for all 30 supported classes for each image; non-target supported classes are labeled absent for these single-target diagnostic cases. This makes class-wise negatives available for scoring, but does not establish that the images represent the production distribution.

Image quality screening was visual and intended to remove obviously weak inputs. It was not an expert food-image adjudication process. Labels use assistant visual review plus a Commons page/description cross-check; no independent human adjudication was done. Four candidates were excluded before freeze:

- `lemon_market_fruit.jpg`: visually ambiguous green citrus.
- `lemon_fruit_experiment.jpg`: dim/spot-affected and too similar to an already selected white-studio view.
- `chicken_raw_breast.jpg`: low-light partial crop.
- `rice_grains_bag.jpg`: low-contrast/dim.

The final 14 files have unique exact SHA-256 hashes. Near-duplicates were screened visually; no perceptual-hash audit was run, so no algorithmic near-duplicate guarantee is claimed. Images are permissively licensed Wikimedia Commons downloads, not fresh camera captures, and this run does not establish independence from training data.

## Cases

| Target / role | Cases | Images |
|---|---|---|
| Lemon positive | `LEMON-01..03` | `lemon_white_studio.jpg`, `lemon_cut_marble.jpg`, `lemon_tree_winter.jpg` |
| Chicken positive | `CHICKEN-01..03` | `chicken_raw_slices.jpg`, `chicken_butcher.jpg`, `chicken_raw_broiler.jpg` |
| Rice positive | `RICE-01..03` | `rice_bowl_raw.jpg`, `rice_uncooked.jpg`, `rice_closeup.jpg` |
| Citrus hard negative | `NEG-LEMON-01` | `lime_hard_negative.jpg` |
| Raw/cooked form mismatch | `OOS-CHICKEN-01` | `oos_cooked_chicken.jpg` |
| Unsupported-food controls | `OOS-BUTTER-01`, `OOS-MILK-01`, `OOS-BREAD-01` | `oos_butter.jpg`, `oos_milk.jpg`, `oos_bread.jpg` |

See `case-design.csv` for case-level target, form, and visual context, and `source-attribution.csv` for exact attribution. The freeze manifest SHA-256 is recorded in `freeze-receipt.json` and `run-receipt.json`.
