# HF03 CLOSE-02 — E2E Tier 1 results (candidate, before packaging)

Environment: candidate source over HTTP — AGCore `2aa8f5f`, AGTools `fix/b01-s05-agentic-uat-hf03` (50a0225), stub DTA
(deterministic OpenAI-compatible Mock LLM + stub embeddings, `context_tokens` 131072), WS-S corpus (all name traps +
30 md/txt, 10 pdf, 5 docx; `harness/gen_corpus.py`). **Not the packaged GUI; no real provider call.** Harness-only
injections: approval TTL 60 s for E23, read-declared probe tool for E25 (`harness/boot_agcore.py`).
Self-verification by Claude — not independent QA.

| ID | Scenario | Verdict | Checks | Measurements |
|---|---|---|---|---|
| E03u | restart, reopen unchanged WS-S (revision unknown) | **PASS** | 5/5 | scan 0.01 s |
| E03f | restart, reopen unchanged WS-S8 (revision fixed) | **PASS** | 5/5 | scan 0.01 s |
| E04 | after restart, add 5 new files (revision unknown) | **PASS** | 5/5 | embed inputs after adding 5 files: 5 |
| E06 | 10 questions while indexing (~30%), stub embedding delay 2 s | **PASS** | 3/3 | p95 2.59 s, start at 0.364 indexed, latencies [2.59, 2.56, 2.56, 2.57, 2.57, 2.56, 2.58, 2.55, 2.56, 2.57] |
| E08 | "A 보고서 요약해줘" with only A_보고서.pdf matching (WS-S8) | **PASS** | 4/4 |  |
| E09 | "A 보고서" with several candidates (WS-S): ask, never widen | **PASS** | 3/3 |  |
| E11 | Workspace run without attachment: '목차 보여줘' | **PASS** | 3/3 |  |
| E12 | attachment + Workspace: document.* by attachment id only | **PASS** | 3/3 |  |
| E18 | Workspace chat: skill draft -> approve -> activate -> approve -> /skills -> /skill | **PASS** | 6/6 |  |
| E22 | approval card left 60 s, then approved (TTL 300 s) | **PASS** | 8/8 |  |
| E23 | approval left past TTL (60 s test TTL): needs_input, renew, approve | **PASS** | 8/8 |  |
| E25 | a tool answers approval_required mid-execution (harness probe tool) | **PASS** | 6/6 |  |

Notes
- E03 is recorded for both revision cases (D2): `E03u` unknown revision (reindex_required, keyword search, 0 re-embed,
  0 re-parse) and `E03f` fixed revision (index active, 0 re-embed). `E03f` run 1 failed only because the harness counted
  the search's own query embedding (1 input) as re-embedding; kept as `E03f_run1_harness_order_bug.json`. Run 2 measures
  before the search (query embedding = 1 input, recorded separately) and passes.
- UAT-DEFERRED (AD-1.1): E08 summary quality, E18 natural-language understanding.
- E23 conversation-archive status is covered by unit tests (`archive_status_for`); this HTTP run has no FE sync.
- With the stub's earlier 32K context the product switched to progressive tool discovery (`catalog.discover`); Tier 1
  uses 131072 so direct exposure is exercised. Discovery mode itself is not judged here.
