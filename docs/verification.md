# Verification record

## Platform comparison

The [Linux reference run](https://github.com/TheThunda01/cell-feature-model-validation/actions/runs/48930342603) passed. On macOS arm64, the [pinned packages](../requirements.txt) passed the unit tests, yet the standard installation **failed the full numerical comparison**. A source build of scikit-learn 1.8.0 with floating-point contraction disabled reproduced all nine CSV tables and two JSON files within the existing tolerances.

The [comparison script](../scripts/check_reproduction.py) flagged 16 values across three tables, all in random forest rows. It checks every file, reports the number of differing cells and shows up to 12 examples per CSV. Row indices in diagnostics start at zero. The relative tolerance is `1e-8` and the absolute tolerance is `1e-10`.

| Archived table | Differences in the rerun |
| --- | --- |
| [Nested folds](../results/nested_cv_folds.csv) | Three values across two folds. For repeat 1, fold 3, the Brier score was 0.03152336 in the archive and 0.03153411 on rerun. Repeat 2, fold 3 differed on the Brier score and ROC AUC. |
| [Fold summaries](../results/nested_cv_summary.csv) | The means and descriptive standard deviations for those two metrics differed. |
| [Threshold tuning](../results/threshold_tuning_curves.csv) | At 0.90, each of the three cost ratios had a different loss, sensitivity and false-negative count. There were 51 false negatives in the saved development predictions and 50 on rerun. |

The six rows of [selected cutoffs](../results/threshold_selection.csv) and the six [historical evaluation rows](../results/holdout_thresholds.csv) still matched within tolerance. The README reports the archived results. Those results describe this dataset only.

### Controlled rerun on the same Mac

Two isolated builds used Python 3.12.16, NumPy 2.3.5, SciPy 1.17.0 and the same scikit-learn 1.8.0 source archive. The C and C++ compiler flags were set to `-ffp-contract=on` for one build and `-ffp-contract=off` for the other. [Clang’s manual](https://clang.llvm.org/docs/UsersManual.html) explains when a compiler can combine arithmetic operations and change intermediate rounding.

| Check | Contraction permitted | Contraction disabled |
| --- | --- | --- |
| Random forest, repeat 1, fold 3, Brier score | 0.03153411 | 0.03152336 |
| False negatives at the 0.90 development cutoff | 50 | 51 |
| Comparison with the archived numerical outputs | 16 differences across three tables | All 11 files matched within tolerance |

A second clean installation with contraction disabled passed the same comparison and all 49 unit tests. The [build instructions and cross-project results](https://github.com/TheThunda01/TheThunda01/blob/main/MAINTENANCE.md#reproducing-the-archived-model-results) identify the tested environment. These checks demonstrate sensitivity to the build setting on this machine. They cannot identify the build flags used by the distributor of the original binary package.

## Original verification

Terminology: [glossary](glossary.md). Scientific and operational choices: [assumptions](assumptions.md).

The reproduction checker verifies each prevalence report's SHA-256 against the source CSV from the same run. It then compares numeric tables with the documented tolerance. Equivalent floating-point values can be serialized differently across numerical environments, so byte hashes from different runs are not required to match. A stale within-run fingerprint or a material numerical difference still fails the check.

Version 0.2 was run locally on 2026-10-20 with Python 3.12 and the pinned dependency versions recorded in `results/metrics.json`.

- All 14 unit tests passed. They cover the preserved split, label orientation, training-only scaler fitting, nested cross-fit exclusion, cutoff penalties and tie-breaking, probability input validation, tied calibration values, Wilson boundaries, and bootstrap behavior.
- The complete study ran successfully in approximately 21 seconds in this environment.
- A separate full run reproduced `metrics.json` and all eight aggregate CSV tables within the comparator's declared tolerance (relative `1e-8`, absolute `1e-10`).
- All three PNGs were byte-identical between these two runs and were visually inspected for labels, overlap, and uncertainty presentation.
- The starting GitHub commit was `6ddd8bbdfcee1a96f88c00fc82b45ebb14225ad1`; all 19 source/output blobs matched that version before this extension began. No historical holdout records were moved.

This local verification does not certify the scientific validity of the data or clinical use. The GitHub Actions workflow includes tests, a complete rerun, and numerical output comparison, but its status for version 0.2 depends on running it after the upgrade is published.

## Version 0.3 prevalence and biology extension

The extension adds a source-linked biology/concepts guide and a conditional predictive-value calculation using existing logistic cutoffs. All **24 tests** passed, including Bayes identities, recovery of observed predictive values from confusion counts, invalid prevalence/rates, absent-class handling, and undefined predictive-value serialization. A full rerun reproduced the existing model results; the new arithmetic step requires no retraining or threshold selection. Two JSON outputs and nine aggregate CSV tables passed numerical comparison, and all four figures were byte-identical across reproductions. The prevalence figure was visually checked.

The new curves are point calculations under assumed stable sensitivity/specificity, not external validation or uncertainty intervals. Documentation and source links were reviewed against the original dataset, published methods, and official scikit-learn examples. Nothing in these checks establishes clinical utility or transportability.

## Input-contract advancement — 2026-10-20

The input-contract work brought the historical suite from 24 to **36 passing tests**; this count includes preflight, parser and reproduction checks. The subsequent mapping work brought the current suite to 45. Checks cover exact feature names, reordered columns, invalid numeric values, strict label orientation, required metadata declarations, repeated feature vectors, and exact overlap with benchmark rows. Malformed quoting is rejected by strict CSV parsing, and a CLI regression verifies exit status 2 without a traceback or partial report. An intentionally reused benchmark vector is detected even when metadata declares independence. The three-row parser example is synthetic and supplies no new biological evidence.

A full run in a separate output directory reproduced both JSON reports and all nine aggregate CSV tables at relative tolerance `1e-8`, absolute tolerance `1e-10`. Every pre-existing data/result file remained byte-for-byte unchanged against the advancement baseline. No models, cutoffs, or historical-holdout assignments changed. The local Markdown path check found no missing linked files. The new preflight command is included in CI, but this local run does not claim a new hosted CI result.

## Feature-mapping advancement, round 2 — 2026-10-20

The mapping extension adds nine tests, bringing this checkout to **45 passing tests**. They verify all 30 template entries, missing/duplicate/unknown features, stale CSV digests, required-mode failures, complete-declaration boundaries, unchanged input data, and no-overwrite template generation. The original preflight example is unchanged; the new example remains explicitly synthetic and reports that semantic compatibility is not established.

The original source data, model results, licenses, and round-1 search log were checked against the round-2 published baseline and remain unchanged. README/document headings and local Markdown links/anchors pass. This is a second implementation scope on the same date, not a new cohort or later observation period.

A fresh complete run reproduced two JSON reports and nine aggregate CSV tables within the existing numerical tolerance. Temporary reproduction output was removed after comparison. An independent reviewer reran the 45 tests and found no blocking issues in the mapping contract or its stated limits.
