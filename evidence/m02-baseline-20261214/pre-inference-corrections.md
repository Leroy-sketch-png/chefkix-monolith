# Pre-inference freeze correction — 2026-12-14

The first freeze attempt exposed a CSV parsing issue: the Commons page URL for `lemon_cut_marble.jpg` contained literal commas and its attribution fields shifted columns in the exported frozen manifest. This was found by reading the manifest before inference. No model request had been made, and no prediction informed the labels or image selection. The first manifest and receipt were discarded, the comma was percent-encoded in the source URL, and the freeze was rerun. The corrected manifest is the only baseline freeze used for inference.
