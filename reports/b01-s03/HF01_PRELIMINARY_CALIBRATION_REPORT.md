# WO-B01-S03-HF01 WP-03 — Preliminary Calibration Report

> **PRELIMINARY DIAGNOSTIC — NOT FOR PRODUCTION PROMOTION.**
> 70 questions, of which 8 are missing-information. Nothing here generalises or shows statistical superiority. No product default was changed. NVIDIA 0.30 stays a diagnostic candidate.

## 1. Inputs and method
- **Snapshots, read-only and SHA-verified on load.**
  - Nano: `u30/snapshot/v1`, with the C-1 instruct query template.
  - NVIDIA: `u36nv/snapshot/nv8b-v1`, with `input_type` query/passage.
- **Corpus and gold.** `u30/eval`, with file SHAs checked against `gold/manifest.json`. 70 retrieval questions; the 4 agent-only questions are excluded, as in U3.0 and U3.6.
- **Replay.** Through AGCore `feat/b01-s03-hf01`: production ingestor, indexer, retriever and evidence gate.
- **0 provider calls.** The run asserts `calls == 0` for both snapshot embedders. No corpus, gold or snapshot was modified, and no sample was duplicated or altered.
- **Script:** `evidence/b01-s03/hf01/calibrate_kfold.py`. **Output:** `evidence/b01-s03/hf01/calibration/kfold_calibration.json`.

**Cross-validation: stratified group K-fold, K = 4**
- **Groups.** Questions that share a gold anchor sentence (the same fact asked twice) are one group, so related questions are never split across folds. Linked groups have sizes 2, 2, 2, 3, 3 and 8. Missing-information questions have no anchor and are singletons.
- **Strata.** Missing-information (8) vs answerable (62): 2 missing-information questions per fold. Buckets are spread inside each stratum.
- **Selection rule, declared before the run.** Applied to the training folds only:
  - maximise mean R@10 over answerable questions − missing-information false-acceptance rate;
  - ties go to fewer false no-answers, then higher similarity, then higher coverage.
- **Grid.** Coverage {0, 0.25, 0.5, 0.75} × similarity {−1, 0.15, …, 0.65}.
- **Evaluation.** The selected point is evaluated on the held-out fold only. Out-of-fold (OOF) results are summed.
- **Abbreviations.** FNA = false no-answer: an answerable question that got no evidence. MI-FA = missing-information false acceptance: a missing-information question that got evidence. R@10 is a per-question fractional recall, summed over questions.

**Validity limits (why this is only diagnostic)**
- Each held-out fold has 2 missing-information questions, so one question moves the MI-FA rate by 50 points.
- The selection objective weights R@10 and the MI-FA rate equally. A different, equally defensible weighting would pick different points.
- With 52–53 training questions per fold, the selected point is sensitive to single questions.
- The K-fold design is valid in the sense that there is no leakage across folds. It is not powered for promotion.

## 2. Results
### Folds

| Fold | n | missing | SMALL | MEDIUM | LARGE_SINGLE | MULTI_FILE |
|---|---|---|---|---|---|---|
| 0 | 17 | 2 | 1 | 3 | 5 | 8 |
| 1 | 17 | 2 | 4 | 4 | 5 | 4 |
| 2 | 18 | 2 | 6 | 5 | 4 | 3 |
| 3 | 18 | 2 | 5 | 6 | 4 | 3 |

Linked question groups (shared gold anchor, kept in one fold): sizes [2, 2, 2, 3, 3, 8].


### nano|hybrid

Per-fold selection (training folds only) and held-out result:

| Fold | train n | test n | chosen cov | chosen sim | held-out R@10 | held-out FNA | held-out MI-FA | default gate held-out R@10 | default FNA | default MI-FA |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 53 | 17 | 0.75 | 0.6 | 7.5/15 | 6/15 | 0/2 | 9.5/15 | 3/15 | 0/2 |
| 1 | 53 | 17 | 0.75 | 0.6 | 8.5/15 | 5/15 | 0/2 | 10.5/15 | 3/15 | 1/2 |
| 2 | 52 | 18 | 0.75 | 0.6 | 8/16 | 7/16 | 1/2 | 11/16 | 4/16 | 2/2 |
| 3 | 52 | 18 | 0.5 | 0.6 | 13/16 | 2/16 | 2/2 | 13.5/16 | 1/16 | 2/2 |

Selected similarity range across folds: [0.6, 0.6]; coverage range: [0.5, 0.75].

| Gate (all 70 questions) | R@10 (sum/n) | P@10 | MRR@10 | False no-answer | Missing-info false acceptance |
|---|---|---|---|---|---|
| OOF (K=4 selected) | 37/62 = 0.597 | 0.071 | 0.518 | 20/62 = 0.323 | 3/8 = 0.375 |
| Product default cov 0.5 / sim 0.55 | 44.5/62 = 0.718 | 0.105 | 0.636 | 11/62 = 0.177 | 5/8 = 0.625 |
| NVIDIA candidate cov 0.5 / sim 0.30 | 52.9286/62 = 0.854 | 0.132 | 0.748 | 0/62 = 0.000 | 8/8 = 1.000 |
| Ungated (cov 0 / sim −1) | 52.9286/62 = 0.854 | 0.132 | 0.748 | 0/62 = 0.000 | 8/8 = 1.000 |

OOF by bucket:

| Bucket | R@10 (sum/n) | P@10 | MRR@10 | False no-answer | Missing-info false acceptance |
|---|---|---|---|---|---|
| SMALL | 9/14 = 0.643 | 0.093 | 0.643 | 5/14 = 0.357 | 0/2 = 0.000 |
| MEDIUM | 12/16 = 0.750 | 0.081 | 0.518 | 1/16 = 0.062 | 1/2 = 0.500 |
| LARGE_SINGLE | 7/16 = 0.438 | 0.044 | 0.396 | 7/16 = 0.438 | 0/2 = 0.000 |
| MULTI_FILE | 9/16 = 0.562 | 0.069 | 0.531 | 7/16 = 0.438 | 2/2 = 1.000 |

Default gate by bucket:

| Bucket | R@10 (sum/n) | P@10 | MRR@10 | False no-answer | Missing-info false acceptance |
|---|---|---|---|---|---|
| SMALL | 10/14 = 0.714 | 0.100 | 0.714 | 4/14 = 0.286 | 1/2 = 0.500 |
| MEDIUM | 12/16 = 0.750 | 0.081 | 0.518 | 1/16 = 0.062 | 2/2 = 1.000 |
| LARGE_SINGLE | 9.5/16 = 0.594 | 0.081 | 0.542 | 3/16 = 0.188 | 0/2 = 0.000 |
| MULTI_FILE | 13/16 = 0.812 | 0.156 | 0.781 | 3/16 = 0.188 | 2/2 = 1.000 |

Full-data sweep at coverage 0.5 (similarity varies):

| sim | R@10 (sum/n) | P@10 | MRR@10 | False no-answer | Missing-info false acceptance |
|---|---|---|---|---|---|
| -1.0 | 52.9286/62 = 0.854 | 0.132 | 0.748 | 0/62 = 0.000 | 8/8 = 1.000 |
| 0.2 | 52.9286/62 = 0.854 | 0.132 | 0.748 | 0/62 = 0.000 | 8/8 = 1.000 |
| 0.25 | 52.9286/62 = 0.854 | 0.132 | 0.748 | 0/62 = 0.000 | 8/8 = 1.000 |
| 0.3 | 52.9286/62 = 0.854 | 0.132 | 0.748 | 0/62 = 0.000 | 8/8 = 1.000 |
| 0.35 | 52.9286/62 = 0.854 | 0.132 | 0.748 | 0/62 = 0.000 | 8/8 = 1.000 |
| 0.4 | 51.9286/62 = 0.838 | 0.131 | 0.732 | 1/62 = 0.016 | 8/8 = 1.000 |
| 0.45 | 50.9286/62 = 0.821 | 0.129 | 0.716 | 2/62 = 0.032 | 6/8 = 0.750 |
| 0.5 | 49.9286/62 = 0.805 | 0.127 | 0.700 | 4/62 = 0.065 | 6/8 = 0.750 |
| 0.55 | 44.5/62 = 0.718 | 0.105 | 0.636 | 11/62 = 0.177 | 5/8 = 0.625 |
| 0.6 | 42/62 = 0.677 | 0.092 | 0.599 | 14/62 = 0.226 | 3/8 = 0.375 |
| 0.65 | 36/62 = 0.581 | 0.081 | 0.551 | 20/62 = 0.323 | 3/8 = 0.375 |

### nano|vector

Per-fold selection (training folds only) and held-out result:

| Fold | train n | test n | chosen cov | chosen sim | held-out R@10 | held-out FNA | held-out MI-FA | default gate held-out R@10 | default FNA | default MI-FA |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 53 | 17 | 0.75 | 0.6 | 7.8333/15 | 6/15 | 1/2 | 9.8333/15 | 3/15 | 1/2 |
| 1 | 53 | 17 | 0.75 | 0.6 | 9.5/15 | 5/15 | 0/2 | 10.5833/15 | 3/15 | 1/2 |
| 2 | 52 | 18 | 0.75 | 0.65 | 5/16 | 10/16 | 1/2 | 11/16 | 4/16 | 2/2 |
| 3 | 52 | 18 | 0.5 | 0.65 | 11/16 | 5/16 | 2/2 | 13/16 | 2/16 | 2/2 |

Selected similarity range across folds: [0.6, 0.65]; coverage range: [0.5, 0.75].

| Gate (all 70 questions) | R@10 (sum/n) | P@10 | MRR@10 | False no-answer | Missing-info false acceptance |
|---|---|---|---|---|---|
| OOF (K=4 selected) | 33.3333/62 = 0.538 | 0.066 | 0.430 | 26/62 = 0.419 | 4/8 = 0.500 |
| Product default cov 0.5 / sim 0.55 | 44.4166/62 = 0.716 | 0.103 | 0.597 | 12/62 = 0.194 | 6/8 = 0.750 |
| NVIDIA candidate cov 0.5 / sim 0.30 | 54.988/62 = 0.887 | 0.136 | 0.695 | 0/62 = 0.000 | 8/8 = 1.000 |
| Ungated (cov 0 / sim −1) | 54.988/62 = 0.887 | 0.136 | 0.695 | 0/62 = 0.000 | 8/8 = 1.000 |

OOF by bucket:

| Bucket | R@10 (sum/n) | P@10 | MRR@10 | False no-answer | Missing-info false acceptance |
|---|---|---|---|---|---|
| SMALL | 8/14 = 0.571 | 0.079 | 0.509 | 6/14 = 0.429 | 1/2 = 0.500 |
| MEDIUM | 10.3333/16 = 0.646 | 0.075 | 0.464 | 4/16 = 0.250 | 1/2 = 0.500 |
| LARGE_SINGLE | 7/16 = 0.438 | 0.050 | 0.340 | 8/16 = 0.500 | 0/2 = 0.000 |
| MULTI_FILE | 8/16 = 0.500 | 0.062 | 0.417 | 8/16 = 0.500 | 2/2 = 1.000 |

Default gate by bucket:

| Bucket | R@10 (sum/n) | P@10 | MRR@10 | False no-answer | Missing-info false acceptance |
|---|---|---|---|---|---|
| SMALL | 10/14 = 0.714 | 0.100 | 0.652 | 4/14 = 0.286 | 2/2 = 1.000 |
| MEDIUM | 13.3333/16 = 0.833 | 0.094 | 0.547 | 1/16 = 0.062 | 2/2 = 1.000 |
| LARGE_SINGLE | 8.75/16 = 0.547 | 0.087 | 0.465 | 4/16 = 0.250 | 0/2 = 0.000 |
| MULTI_FILE | 12.3333/16 = 0.771 | 0.131 | 0.729 | 3/16 = 0.188 | 2/2 = 1.000 |

Full-data sweep at coverage 0.5 (similarity varies):

| sim | R@10 (sum/n) | P@10 | MRR@10 | False no-answer | Missing-info false acceptance |
|---|---|---|---|---|---|
| -1.0 | 54.988/62 = 0.887 | 0.136 | 0.695 | 0/62 = 0.000 | 8/8 = 1.000 |
| 0.2 | 54.988/62 = 0.887 | 0.136 | 0.695 | 0/62 = 0.000 | 8/8 = 1.000 |
| 0.25 | 54.988/62 = 0.887 | 0.136 | 0.695 | 0/62 = 0.000 | 8/8 = 1.000 |
| 0.3 | 54.988/62 = 0.887 | 0.136 | 0.695 | 0/62 = 0.000 | 8/8 = 1.000 |
| 0.35 | 54.988/62 = 0.887 | 0.136 | 0.695 | 0/62 = 0.000 | 8/8 = 1.000 |
| 0.4 | 53.988/62 = 0.871 | 0.134 | 0.679 | 1/62 = 0.016 | 8/8 = 1.000 |
| 0.45 | 52.988/62 = 0.855 | 0.132 | 0.663 | 2/62 = 0.032 | 7/8 = 0.875 |
| 0.5 | 50.988/62 = 0.822 | 0.129 | 0.655 | 4/62 = 0.065 | 7/8 = 0.875 |
| 0.55 | 44.4166/62 = 0.716 | 0.103 | 0.597 | 12/62 = 0.194 | 6/8 = 0.750 |
| 0.6 | 42.4166/62 = 0.684 | 0.092 | 0.564 | 15/62 = 0.242 | 4/8 = 0.500 |
| 0.65 | 36.4166/62 = 0.587 | 0.081 | 0.503 | 21/62 = 0.339 | 3/8 = 0.375 |

### nv|hybrid

Per-fold selection (training folds only) and held-out result:

| Fold | train n | test n | chosen cov | chosen sim | held-out R@10 | held-out FNA | held-out MI-FA | default gate held-out R@10 | default FNA | default MI-FA |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 53 | 17 | 0.75 | 0.3 | 7.5/15 | 6/15 | 0/2 | 7/15 | 6/15 | 0/2 |
| 1 | 53 | 17 | 0.75 | 0.3 | 9/15 | 4/15 | 0/2 | 9/15 | 6/15 | 0/2 |
| 2 | 52 | 18 | 0.75 | 0.3 | 12/16 | 4/16 | 0/2 | 10/16 | 6/16 | 0/2 |
| 3 | 52 | 18 | 0.5 | 0.3 | 15/16 | 1/16 | 2/2 | 12/16 | 4/16 | 2/2 |

Selected similarity range across folds: [0.3, 0.3]; coverage range: [0.5, 0.75].

| Gate (all 70 questions) | R@10 (sum/n) | P@10 | MRR@10 | False no-answer | Missing-info false acceptance |
|---|---|---|---|---|---|
| OOF (K=4 selected) | 43.5/62 = 0.702 | 0.090 | 0.636 | 15/62 = 0.242 | 2/8 = 0.250 |
| Product default cov 0.5 / sim 0.55 | 38/62 = 0.613 | 0.084 | 0.575 | 22/62 = 0.355 | 2/8 = 0.250 |
| NVIDIA candidate cov 0.5 / sim 0.30 | 47.5/62 = 0.766 | 0.103 | 0.701 | 10/62 = 0.161 | 2/8 = 0.250 |
| Ungated (cov 0 / sim −1) | 55.7143/62 = 0.899 | 0.142 | 0.830 | 0/62 = 0.000 | 8/8 = 1.000 |

OOF by bucket:

| Bucket | R@10 (sum/n) | P@10 | MRR@10 | False no-answer | Missing-info false acceptance |
|---|---|---|---|---|---|
| SMALL | 12/14 = 0.857 | 0.114 | 0.857 | 2/14 = 0.143 | 0/2 = 0.000 |
| MEDIUM | 11.5/16 = 0.719 | 0.081 | 0.549 | 1/16 = 0.062 | 1/2 = 0.500 |
| LARGE_SINGLE | 10/16 = 0.625 | 0.069 | 0.542 | 6/16 = 0.375 | 0/2 = 0.000 |
| MULTI_FILE | 10/16 = 0.625 | 0.100 | 0.625 | 6/16 = 0.375 | 1/2 = 0.500 |

Default gate by bucket:

| Bucket | R@10 (sum/n) | P@10 | MRR@10 | False no-answer | Missing-info false acceptance |
|---|---|---|---|---|---|
| SMALL | 8/14 = 0.571 | 0.071 | 0.571 | 6/14 = 0.429 | 0/2 = 0.000 |
| MEDIUM | 8/16 = 0.500 | 0.056 | 0.438 | 7/16 = 0.438 | 1/2 = 0.500 |
| LARGE_SINGLE | 12/16 = 0.750 | 0.100 | 0.667 | 3/16 = 0.188 | 0/2 = 0.000 |
| MULTI_FILE | 10/16 = 0.625 | 0.106 | 0.625 | 6/16 = 0.375 | 1/2 = 0.500 |

Full-data sweep at coverage 0.5 (similarity varies):

| sim | R@10 (sum/n) | P@10 | MRR@10 | False no-answer | Missing-info false acceptance |
|---|---|---|---|---|---|
| -1.0 | 55.7143/62 = 0.899 | 0.142 | 0.830 | 0/62 = 0.000 | 8/8 = 1.000 |
| 0.2 | 54.7143/62 = 0.882 | 0.132 | 0.814 | 1/62 = 0.016 | 7/8 = 0.875 |
| 0.25 | 51.7143/62 = 0.834 | 0.116 | 0.765 | 4/62 = 0.065 | 5/8 = 0.625 |
| 0.3 | 47.5/62 = 0.766 | 0.103 | 0.701 | 10/62 = 0.161 | 2/8 = 0.250 |
| 0.35 | 41.5/62 = 0.669 | 0.093 | 0.627 | 17/62 = 0.274 | 2/8 = 0.250 |
| 0.4 | 38.5/62 = 0.621 | 0.086 | 0.591 | 21/62 = 0.339 | 2/8 = 0.250 |
| 0.45 | 38/62 = 0.613 | 0.084 | 0.575 | 22/62 = 0.355 | 2/8 = 0.250 |
| 0.5 | 38/62 = 0.613 | 0.084 | 0.575 | 22/62 = 0.355 | 2/8 = 0.250 |
| 0.55 | 38/62 = 0.613 | 0.084 | 0.575 | 22/62 = 0.355 | 2/8 = 0.250 |
| 0.6 | 38/62 = 0.613 | 0.084 | 0.575 | 22/62 = 0.355 | 2/8 = 0.250 |
| 0.65 | 38/62 = 0.613 | 0.084 | 0.575 | 22/62 = 0.355 | 2/8 = 0.250 |

### nv|vector

Per-fold selection (training folds only) and held-out result:

| Fold | train n | test n | chosen cov | chosen sim | held-out R@10 | held-out FNA | held-out MI-FA | default gate held-out R@10 | default FNA | default MI-FA |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 53 | 17 | 0.75 | 0.3 | 7.8333/15 | 6/15 | 0/2 | 7.8333/15 | 6/15 | 0/2 |
| 1 | 53 | 17 | 0.75 | 0.3 | 10/15 | 5/15 | 0/2 | 8/15 | 7/15 | 0/2 |
| 2 | 52 | 18 | 0.75 | 0.3 | 13/16 | 3/16 | 0/2 | 10/16 | 6/16 | 0/2 |
| 3 | 52 | 18 | 0.5 | 0.3 | 15/16 | 1/16 | 2/2 | 12/16 | 4/16 | 2/2 |

Selected similarity range across folds: [0.3, 0.3]; coverage range: [0.5, 0.75].

| Gate (all 70 questions) | R@10 (sum/n) | P@10 | MRR@10 | False no-answer | Missing-info false acceptance |
|---|---|---|---|---|---|
| OOF (K=4 selected) | 45.8333/62 = 0.739 | 0.103 | 0.696 | 15/62 = 0.242 | 2/8 = 0.250 |
| Product default cov 0.5 / sim 0.55 | 37.8333/62 = 0.610 | 0.092 | 0.574 | 23/62 = 0.371 | 2/8 = 0.250 |
| NVIDIA candidate cov 0.5 / sim 0.30 | 49.3333/62 = 0.796 | 0.119 | 0.736 | 11/62 = 0.177 | 2/8 = 0.250 |
| Ungated (cov 0 / sim −1) | 59.5476/62 = 0.960 | 0.163 | 0.881 | 0/62 = 0.000 | 8/8 = 1.000 |

OOF by bucket:

| Bucket | R@10 (sum/n) | P@10 | MRR@10 | False no-answer | Missing-info false acceptance |
|---|---|---|---|---|---|
| SMALL | 12/14 = 0.857 | 0.114 | 0.857 | 2/14 = 0.143 | 0/2 = 0.000 |
| MEDIUM | 12.8333/16 = 0.802 | 0.113 | 0.708 | 2/16 = 0.125 | 1/2 = 0.500 |
| LARGE_SINGLE | 11/16 = 0.688 | 0.087 | 0.615 | 5/16 = 0.312 | 0/2 = 0.000 |
| MULTI_FILE | 10/16 = 0.625 | 0.100 | 0.625 | 6/16 = 0.375 | 1/2 = 0.500 |

Default gate by bucket:

| Bucket | R@10 (sum/n) | P@10 | MRR@10 | False no-answer | Missing-info false acceptance |
|---|---|---|---|---|---|
| SMALL | 8/14 = 0.571 | 0.071 | 0.571 | 6/14 = 0.429 | 0/2 = 0.000 |
| MEDIUM | 7.3333/16 = 0.458 | 0.056 | 0.458 | 8/16 = 0.500 | 1/2 = 0.500 |
| LARGE_SINGLE | 12.5/16 = 0.781 | 0.131 | 0.684 | 3/16 = 0.188 | 0/2 = 0.000 |
| MULTI_FILE | 10/16 = 0.625 | 0.106 | 0.583 | 6/16 = 0.375 | 1/2 = 0.500 |

Full-data sweep at coverage 0.5 (similarity varies):

| sim | R@10 (sum/n) | P@10 | MRR@10 | False no-answer | Missing-info false acceptance |
|---|---|---|---|---|---|
| -1.0 | 59.5476/62 = 0.960 | 0.163 | 0.881 | 0/62 = 0.000 | 8/8 = 1.000 |
| 0.2 | 58.5476/62 = 0.944 | 0.153 | 0.865 | 1/62 = 0.016 | 7/8 = 0.875 |
| 0.25 | 55.5476/62 = 0.896 | 0.137 | 0.817 | 4/62 = 0.065 | 5/8 = 0.625 |
| 0.3 | 49.3333/62 = 0.796 | 0.119 | 0.736 | 11/62 = 0.177 | 2/8 = 0.250 |
| 0.35 | 42.3333/62 = 0.683 | 0.105 | 0.631 | 18/62 = 0.290 | 2/8 = 0.250 |
| 0.4 | 38.3333/62 = 0.618 | 0.093 | 0.591 | 22/62 = 0.355 | 2/8 = 0.250 |
| 0.45 | 37.8333/62 = 0.610 | 0.092 | 0.574 | 23/62 = 0.371 | 2/8 = 0.250 |
| 0.5 | 37.8333/62 = 0.610 | 0.092 | 0.574 | 23/62 = 0.371 | 2/8 = 0.250 |
| 0.55 | 37.8333/62 = 0.610 | 0.092 | 0.574 | 23/62 = 0.371 | 2/8 = 0.250 |
| 0.6 | 37.8333/62 = 0.610 | 0.092 | 0.574 | 23/62 = 0.371 | 2/8 = 0.250 |
| 0.65 | 37.8333/62 = 0.610 | 0.092 | 0.574 | 23/62 = 0.371 | 2/8 = 0.250 |

## 3. Reading (diagnostic, no promotion)
1. **NVIDIA, both modes: fold-stable.**
   - Every fold selects similarity 0.30. Coverage is 0.75 in 3 folds and 0.5 in 1.
   - Under cross-validation the 0.30 candidate behaves as in the U3.6 sweep:
     - hybrid OOF: R@10 43.5/62, FNA 15/62, MI-FA 2/8;
     - default gate (full set): R@10 38/62, FNA 22/62, MI-FA 2/8.
   - The full-set candidate point (cov 0.5 / sim 0.30) reproduces the U3.6 record exactly: FNA 10/62, MI-FA 2/8.
2. **Nano: the selected similarity is 0.60–0.65, above the product default of 0.55.**
   - The cause is the declared objective. It weights 1 missing-information question (12.5 points of the full-set rate, 50 points per fold) against fractional recall.
   - The resulting OOF trades recall for MI-FA:
     - hybrid OOF: R@10 37/62, FNA 20/62, MI-FA 3/8;
     - default: 44.5/62, 11/62, 5/8.
   - This is not a recommendation to raise the Nano gate. The Nano product default stays as it is.
3. **No single common threshold fits both models.**
   - Nano's useful similarity region (≥ 0.55) passes every NVIDIA answer as unsupported.
   - NVIDIA's region (0.30) lets every Nano missing-information question through: Nano at sim 0.30 equals ungated, MI-FA 8/8.
   - This supports WP-02's per-fingerprint policy binding.
4. **Status: not promoted.** The NVIDIA candidate stays `diagnostic_candidate` in `retrieval_policies.json`. Its `evidence_ref` still names the U3.6 record (RH `c2902a5`). This report is the cross-validated follow-up and was not written into the product file.
   - Promotion would need independent verification: a new or extended corpus, held-out missing-information questions in larger numbers, and a PO decision.
