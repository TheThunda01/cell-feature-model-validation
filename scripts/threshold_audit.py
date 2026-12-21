"""Reconcile saved cutoffs and error counts without fitting a model."""
from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "docs" / "cutoff-comparison.md"
MODELS = {"logistic_regression": "Logistic regression", "random_forest": "Random forest"}
RATIOS = (1, 2, 5)
GRID = tuple(i / 100 for i in range(5, 100, 5))


def read_rows(directory, name):
    with (directory / name).open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        fields = reader.fieldnames
        if not fields or not all(fields) or len(fields) != len(set(fields)):
            raise ValueError(f"{name} has an invalid header")
        for row in reader:
            if None in row or None in row.values():
                raise ValueError(f"{name} line {reader.line_num} has the wrong width")
            yield row


def indexed(directory, name, cutoffs=False):
    rows = {}
    keys = {(m, r) for m in MODELS for r in RATIOS}
    if cutoffs:
        keys = {(*k, t) for k in keys for t in GRID}
    for row in read_rows(directory, name):
        key = (row["model"], float(row["cost_ratio"]))
        if cutoffs:
            key += (float(row["threshold"]),)
        if key in rows or key not in keys:
            raise ValueError(f"{name} duplicate or unexpected entry {key}")
        rows[key] = row
    if set(rows) != keys:
        raise ValueError(f"{name} is missing a model, penalty or cutoff")
    return rows


def same(row, key, value):
    if not math.isclose(float(row[key]), value, rel_tol=0, abs_tol=1e-12):
        raise ValueError(f"{row['model']} inconsistent {key}")


def errors(row, n, positives, *, history=False):
    fn, fp = int(row["false_negative"]), int(row["false_positive"])
    if not (0 <= fn <= positives and 0 <= fp <= n - positives):
        raise ValueError(f"{row['model']} counts outside class totals")
    if history:
        same(row, "true_positive", positives - fn)
        same(row, "true_negative", n - positives - fp)
    same(row, "sensitivity", 1 - fn / positives)
    same(row, "specificity", 1 - fp / (n - positives))
    return fn, fp


def weighted(counts, ratio):
    fn, fp = counts
    return ratio * fn + fp


def compare(directory):
    meta = json.loads((directory / "metrics.json").read_text(encoding="utf-8"))
    train = (meta["n_train"], meta["training_malignant_count"])
    holdout = (meta["n_test"], meta["test_malignant_count"])
    settings = meta["threshold_selection"]
    if (train != (455, 170) or holdout != (114, 42) or meta["positive_label"] != "malignant"
            or meta["fixed_threshold"] != 0.5 or tuple(settings["candidates"]) != GRID
            or tuple(settings["illustrative_fn_fp_cost_ratios"]) != RATIOS):
        raise ValueError("The dataset, positive label or cutoff plan changed")
    curves = indexed(directory, "threshold_tuning_curves.csv", cutoffs=True)
    selected = indexed(directory, "threshold_selection.csv")
    decisions = []
    for model in MODELS:
        points = {}
        for ratio in RATIOS:
            costs = {}
            for cutoff in GRID:
                row = curves[model, ratio, cutoff]
                counts = errors(row, *train)
                if points.setdefault(cutoff, counts) != counts:
                    raise ValueError(f"{model} development counts changed across penalties")
                costs[cutoff] = weighted(counts, ratio)
                same(row, "training_oof_tuning_loss", costs[cutoff] / train[0])
            lowest = min(costs.values())
            ties = [t for t in GRID if costs[t] == lowest]
            choice = min(ties, key=lambda t: (abs(round(t * 100) - 50), -t))
            saved = selected[model, ratio]
            same(saved, "threshold", choice)
            same(saved, "training_oof_tuning_loss", lowest / train[0])
            if errors(saved, *train) != points[choice]:
                raise ValueError(f"{model} development errors differ at the selected cutoff")
            decisions.append((model, ratio, choice, ties, costs[0.5], lowest))

    # Only now read the previously observed evaluation results.
    fixed = {}
    for row in read_rows(directory, "model_comparison.csv"):
        model = row["model"]
        if model == "prior_baseline":
            continue
        if model in fixed or model not in MODELS:
            raise ValueError("Unexpected or repeated model at the fixed cutoff")
        fixed[model] = errors(row, *holdout, history=True)
    if fixed.keys() != MODELS.keys():
        raise ValueError("Missing fixed-cutoff model")
    historical = indexed(directory, "holdout_thresholds.csv")
    seen = {(model, 0.5): counts for model, counts in fixed.items()}
    rows = []
    for model, ratio, cutoff, ties, standard, chosen in decisions:
        row = historical[model, ratio]
        same(row, "training_selected_threshold", cutoff)
        counts = errors(row, *holdout, history=True)
        if seen.setdefault((model, cutoff), counts) != counts:
            raise ValueError(f"{model} historical counts changed at a fixed cutoff")
        score = weighted(counts, ratio)
        same(row, "holdout_descriptive_cost", score / holdout[0])
        rows.append((MODELS[model], ratio, cutoff, ties, standard, chosen,
                     weighted(fixed[model], ratio), score, *counts))
    return rows


def render(directory):
    rows = compare(directory)
    cutoffs = []
    losses = []
    for model, ratio, cutoff, ties, standard, chosen, base, score, fn, fp in rows:
        tied = ", ".join(f"{t:.2f}" for t in ties)
        cutoffs.append(f"| {model} | {ratio}:1 | {tied} | **{cutoff:.2f}** |")
        losses.append(f"| {model} | {ratio}:1 | {standard} → {chosen} | {base} → {score} | {fn} | {fp} |")
    return """# Which cutoffs tied?

Two models and three illustrative penalty ratios give six decisions. A missed malignant record is a false negative (FN). A benign record called malignant is a false positive (FP). For a ratio of **r:1**, the weighted error count is **r × FN + FP**. These are teaching weights with no clinical interpretation.

## Choose on development records

Each row compares 19 cutoffs from 0.05 to 0.95 on the same 455 development records. The [selection rule](../cell_validation/analysis.py) picks the minimum weighted count. When several cutoffs tie, it picks the one nearest 0.50, then the higher one if still tied.

| Model | FN:FP | All minimizing cutoffs | Selected |
| --- | ---: | --- | ---: |
""" + "\n".join(cutoffs) + """

## Follow the choices to the historical holdout

Each arrow goes from the fixed **0.50** cutoff to the **development choice** above, using the same penalty on both sides. Compare values within each arrow. The groups have different sizes, and changing penalties changes the unit. To recover the mean loss, divide the weighted count by 455 for development or 114 for the holdout.

| Model | FN:FP | Development | Holdout | FN of 42 at selected cutoff | FP of 72 at selected cutoff |
| --- | ---: | ---: | ---: | ---: | ---: |
""" + "\n".join(losses) + """

The development counts use cross-fitted predictions. The same labels informed cutoff selection, so the minimum describes tuning. The holdout was examined in version 0.1. Its results describe this historical split and cannot establish performance on new patients.

## Verify the calculation

- Compare the [development grid](../results/threshold_tuning_curves.csv) with the [selected rows](../results/threshold_selection.csv).
- Compare [fixed-cutoff counts](../results/model_comparison.csv) with [historical results at the selected cutoffs](../results/holdout_thresholds.csv). The [run metadata](../results/metrics.json) identifies the split and positive label.
- Run `python scripts/threshold_audit.py --check` from the repository root to recompute these tables. The script reads aggregate counts and selects the development minima before loading either holdout table.

[Findings](findings.md) · [Analysis plan](analysis-plan.md) · [Dataset](https://archive.ics.uci.edu/dataset/17/breast+cancer+wisconsin+diagnostic) · [scikit-learn threshold guidance](https://scikit-learn.org/stable/modules/classification_threshold.html)
"""


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=ROOT / "results")
    parser.add_argument("--check", action="store_true", help="compare with the published guide")
    args = parser.parse_args()
    text = render(args.results)
    if args.check:
        if text != PAGE.read_text(encoding="utf-8"):
            raise SystemExit("The cutoff guide differs from the aggregate tables.")
        print("Checked 114 development rows and six decisions against the cutoff guide.")
    else:
        print(text, end="")
