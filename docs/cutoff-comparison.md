# Which cutoffs tied?

Two models and three illustrative penalty ratios give six decisions. A missed malignant record is a false negative (FN). A benign record called malignant is a false positive (FP). For a ratio of **r:1**, the weighted error count is **r × FN + FP**. These are teaching weights with no clinical interpretation.

## Choose on development records

Each row compares 19 cutoffs from 0.05 to 0.95 on the same 455 development records. The [selection rule](../cell_validation/analysis.py) picks the minimum weighted count. When several cutoffs tie, it picks the one nearest 0.50, then the higher one if still tied.

| Model | FN:FP | All minimizing cutoffs | Selected |
| --- | ---: | --- | ---: |
| Logistic regression | 1:1 | 0.50, 0.55, 0.60 | **0.50** |
| Logistic regression | 2:1 | 0.35 | **0.35** |
| Logistic regression | 5:1 | 0.25, 0.35 | **0.35** |
| Random forest | 1:1 | 0.55 | **0.55** |
| Random forest | 2:1 | 0.40 | **0.40** |
| Random forest | 5:1 | 0.30 | **0.30** |

## Follow the choices to the historical holdout

Each arrow goes from the fixed **0.50** cutoff to the **development choice** above, using the same penalty on both sides. Compare values within each arrow. The groups have different sizes, and changing penalties changes the unit. To recover the mean loss, divide the weighted count by 455 for development or 114 for the holdout.

| Model | FN:FP | Development | Holdout | FN of 42 at selected cutoff | FP of 72 at selected cutoff |
| --- | ---: | ---: | ---: | ---: | ---: |
| Logistic regression | 1:1 | 12 → 12 | 2 → 2 | 1 | 1 |
| Logistic regression | 2:1 | 21 → 19 | 3 → 4 | 1 | 2 |
| Logistic regression | 5:1 | 48 → 34 | 6 → 7 | 1 | 2 |
| Random forest | 1:1 | 20 → 19 | 4 → 5 | 3 | 2 |
| Random forest | 2:1 | 31 → 28 | 6 → 5 | 1 | 3 |
| Random forest | 5:1 | 64 → 48 | 12 → 9 | 1 | 4 |

The development counts use cross-fitted predictions. The same labels informed cutoff selection, so the minimum describes tuning. The holdout was examined in version 0.1. Its results describe this historical split and cannot establish performance on new patients.

## Verify the calculation

- Compare the [development grid](../results/threshold_tuning_curves.csv) with the [selected rows](../results/threshold_selection.csv).
- Compare [fixed-cutoff counts](../results/model_comparison.csv) with [historical results at the selected cutoffs](../results/holdout_thresholds.csv). The [run metadata](../results/metrics.json) identifies the split and positive label.
- Run `python scripts/threshold_audit.py --check` from the repository root to recompute these tables. The script reads aggregate counts and selects the development minima before loading either holdout table.

[Findings](findings.md) · [Analysis plan](analysis-plan.md) · [Dataset](https://archive.ics.uci.edu/dataset/17/breast+cancer+wisconsin+diagnostic) · [scikit-learn threshold guidance](https://scikit-learn.org/stable/modules/classification_threshold.html)
