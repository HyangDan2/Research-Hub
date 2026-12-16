# HF03 CLOSE-02 — U10/Q13 duplicate reads, live measurement (2026-12-16)

Self-verification by Claude on the pi QA testbench — **not independent QA**.

- Candidate: qa3 (AGCore 2aa8f5f, AGTools 50a0225), product default tool policy (`hd2ai-beta=admin-full`) and runtime limits.
- Model: Gateway route `hd2ai-beta-qa` (rev 169, version 3, 262,144 / 16,384), NVIDIA nemotron-3.5-super-vl-120b-a12b. 12 live runs, no 429.
- Workspace: 4 md files (출장비_규정 ~2.6k chars, 긴_매뉴얼 19,559 chars, 회의록 ×2). Driver `HF03_CLOSE02_LIVE_U10/u10_live.py`; raw run snapshots in `out/`.
- Duplicate = same tool, same arguments, after an earlier successful identical read in the same run.

| Scenario | Prompt | Runs | Status | Read calls per run | Duplicate reads |
|---|---|---|---|---|---|
| S1 single file | 출장비_규정.md 요약해줘 | 3 | completed ×3 | 1, 1, 1 | 0 |
| S2 long file | 긴_매뉴얼.md 전체 내용을 요약해줘 | 3 | completed ×3 | 1, 2, 2 (2nd = `offset_chars 6000` continuation) | 0 |
| S3 follow-up | 그 파일에서 숙박비 한도만 다시 알려줘 | 3 | completed ×3 | 0 (answered from the conversation) | 0 |
| S4 generic noun | 회의록 요약해줘 | 3 | completed ×3 | list/find + 2 reads (both 회의록 files) | 0 |

**Result: U10 NOT REPRODUCED (live), 0 duplicate reads in 12 runs.** Latency 6–32 s per run.

Observations (not defects by the U10 definition):
- S4 runs both a file search and a full file listing before reading (one discovery call more than needed).
- S4 reads both 회의록 files without asking: two files match a plural generic request; the generic-stem rule (no forced scope) behaves as designed.

Limits: small corpus and 3 repetitions; long-document behaviour above ~20k chars, attachments, and multi-turn compaction were not exercised.
