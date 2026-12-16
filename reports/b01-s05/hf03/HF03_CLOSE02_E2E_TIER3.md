# HF03 CLOSE-02 — E2E Tier 3 results (qa3 candidate component trees)

Same environment as Tier 2 (harness + stub DTA, HTTP + workspace.db level, not the GUI). Self-verification — not independent QA.

| ID | Scenario | Verdict | Measured |
|---|---|---|---|
| E14 | 40 MB PDF index | **FAIL** | PDF 41.4 MB; parse+chunk 9.7 s (≤ 120 s PASS); query during indexing answered in 0.51 s (PASS); done in 18.0 s READY; **embedding batch progress not shown: active_vectors [0, 400] (jumps 0 → 400 at the end)** |
| E15 | switch A (WS-L 2,000) → B while A indexes | **PASS** | B done in 128.5 s while A unfinished; A resumed and completed in 14.4 s; duplicate (file, revision) jobs 0 |
| E16 | file rewritten 3× during its indexing | **PASS** | jobs [(1, 'READY', None), (2, 'CANCELLED', 'file_changed'), (3, 'CANCELLED', 'file_changed'), (4, 'READY', None)]; chunks {'total': 20, 'rev3': 20, 'older': 0}; vectors on older text 0, orphan vectors 0 |
| WS-L full | 2,000 files | **PASS** | see E01/E02 in HF03_CLOSE02_E2E_TIER2.md (full index 47.8 s with the stub embedder) |

## E14 FAIL — product finding (not fixed in qa3)
`app/workspace/indexer.py` `_embed_chunks` (lines 476–543) embeds all batches of one file and writes the vectors once
(`upsert_vectors_if_current`) at the end. The status API (`active_vectors` / `missing_vectors`) and the FE progress therefore
stay at 0 until the whole file is embedded; there is no per-batch progress for a single large file. The remaining E14
criteria pass. Not fixed here: qa3 was packaged before Tier 3 per ADDENDUM 01 order, and a further rebuild is out of scope
(§8: no endless rebuilds / multiple candidates). Proposed for the next WO: write vectors per batch (still revision-guarded)
or expose `embedded_chunks` per indexing file.

## Harness-only failures (kept, not product defects)
- E16 run 1: SQL used column `text`; the table column is `content` (error).
- E16 run 2: job states compared in lower case; AGCore stores `CANCELLED` / `READY`. The data already met the contract.
Both kept under `HF03_CLOSE02_E2E_T3/harness_bug_runs/`.
