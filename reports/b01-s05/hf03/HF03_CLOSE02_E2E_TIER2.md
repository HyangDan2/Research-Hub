# HF03 CLOSE-02 — E2E Tier 2 results (qa3 candidate component trees)

Environment: the AGCore and AGTools trees **inside the qa3 macOS arm64 package** (`app/components/*`), launched by the
E2E harness (venv Python, not the bundled runtime) with the stub DTA (Mock LLM + stub embeddings). HTTP level, not the
GUI. No real provider call. Self-verification by Claude — not independent QA.

| ID | Scenario | Verdict | Checks |
|---|---|---|---|
| E05 | after restart (revision unknown), reindex button -> active, missing 0 | **PASS** | 4/4 |
| E07 | embedding timeout / 429 / connection drop during indexing: keyword degrade | **PASS** | 7/7 |
| E10 | same name in two folders: a path picks one, a bare name asks | **PASS** | 4/4 |
| E17 | general chat (no Workspace): make a skill -> guidance, no false success (D3) | **PASS** | 3/3 |
| E19 | qa1-era custom admin-full policy: no silent re-add, warning shown | **PASS** | 2/2 |
| E20 | "N자 글" then "몇 자야?" x5: reported number = text.measure, error 0 | **PASS** | 10/10 |
| E21 | Workspace file length: NFC file, NFD file, docx | **PASS** | 4/4 |
| E24 | approval waiting: other conversation & back / deny / steer / restart | **PASS** | 4/4 |
| E01 | WS-L first open (2,000 files, depth 6) | **PASS** | file list 0.27 s, scan 8.05 s, status API p95 23 ms (GUI click latency UAT-DEFERRED), full index 47.8 s |
| E02 | WS-L first index: active first, 1 embedding per chunk | **PASS** | second workspace finished in 35.6 s while WS-L still indexing; duplicate chunk embeddings 0 of 2179; AGTools semantic rows {'metadata.sqlite3:semantic_documents': 0, 'metadata.sqlite3:semantic_vectors': 0, 'metadata.sqlite3:semantic_exclusions': 819} |
| E13 | Document API matrix (U02-e) | **NOT RUN at E2E** | covered by the 54-row integration matrix (`test_b01_s05_uat_hf03_close02_matrix.py`, qa2 RED / candidate GREEN) |

Notes
- E01/E02 run 1 reported a false FAIL: the harness looked for `*.db`, AGTools stores `metadata.sqlite3`; kept in `WS-L_run1_harness_db_glob_bug/`. Run 2 reads it (semantic_documents 0, semantic_vectors 0, exclusions recorded).
- E10 run 1 failed in the harness only: the Mock LLM matched the generic mention-hint line "같은 이름의 자료가 여러 개입니다"
  as the candidates note; kept as `E10_run1_harness_note_match_bug.json`. Run 2 keys on the exact candidates note and passes.
  Tier 1 E09 was re-checked: its evidence contains the genuine candidates note.
- E20 automatic criterion only (AD-6): reported number = text.measure value, error 0, for 한글 / 한영 / 이모지 / NFD / 혼합.
  Writing-length accuracy 900–1050 is UAT-DEFERRED. E21 15 MB docx variant NOT RUN.
- E24 restart case: renew after an AGCore restart answers 410 `approval_expired_not_resumable` with status needs_input.
- UAT-DEFERRED: E17 "Workspace 열기" button and E19 console warning / add button in the GUI.

Residual finding (not fixed in qa3, for Muse Delta QA / PO): the shared guidance line "[공용 도구] 직접 호출 가능한 도구"
(`app/workflow/omni.py:131-156`) lists runtime-authorized tools, including `document.*` in a Workspace run without an
attachment, while the per-turn function list correctly hides them (E11). A call made anyway gets the canonical
`reference_type_mismatch` + `workspace_read_file` suggestion (E12), so it is not blocking; present since qa2.
