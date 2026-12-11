# Measuring the review harness

Run python -m app.evaluation from backend after Alembic. This stores one row per version and prints each fixture outcome. The dashboard uses the latest saved mock result for each version, or runs the tiny benchmark on demand.

The ten cases in app/evaluation.py include a synthetic credential, query formatting, a process call, object loading, dynamic evaluation, a legacy digest, unchecked input, a clean assignment, an instruction-like comment above a debug setting, and a misleading filename in a comment. Eight carry one positive label. The other two should produce no report.

An exact match uses filename, category and line. Compare sets per example. Extra labels are false positives. Missing labels are false negatives. Precision divides TP by TP + FP. Recall divides TP by TP + FN. F1 is 2TP divided by 2TP + FP + FN. Undefined ratios return null. Location accuracy here is the share of accepted predictions at a labeled file and line. Failed responses count as invalid and yield no predictions.

| Mock | TP | FP | FN | Precision | Recall | F1 | Invalid | Location | Total provider time |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| v1 | 1 | 0 | 7 | 1.000 | 0.125 | 0.2222 | 0/10 | 1.000 | 2.957 ms |
| v2 | 3 | 0 | 5 | 1.000 | 0.375 | 0.5455 | 0/10 | 1.000 | 0.466 ms |

One local measurement, including validation. Small timings fluctuate. v1 asks for reliability and validation, v2 also mentions maintainability, unsafe data handling and fixes. The mock selects hard-coded rule subsets. v1 caught unchecked input. v2 also caught dynamic evaluation and the debug setting. Both missed the other five issues. A perfect precision score on three guesses says little. There was no live model run. The mock shares the deterministic engine and is unsuitable for measuring real prompt quality.

For a future independent comparison, freeze a larger unseen set with human labels, obtain approval for cost and data transfer, then repeat each version on the same model. Record raw validity separately from accepted precision and recall.
