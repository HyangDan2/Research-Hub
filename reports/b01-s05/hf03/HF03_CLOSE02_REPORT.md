# WO-B01-S05-UAT-HF03-CLOSE-02 REV.01 FINAL + ADDENDUM 01 — §10 report

Candidate: **b01-s05-native-uat-hf03-qa3** (prerelease, AGPilot0017, target ac39cb1f48ea6cdc29e5c494d12cd9eba2ce7bba)
https://github.com/HyangDan2/AGPilot0017/releases/tag/b01-s05-native-uat-hf03-qa3
Engineering verdict (Claude self-audit — **not** independent QA): **CONDITIONAL ACCEPT**

## 1. SHAs
| Component | qa2 | qa3 | Branch |
|---|---|---|---|
| AGCore | bc59460 | 2aa8f5fad9b0366ab2b5cb766d8978638c182ded | fix/b01-s05-agentic-uat-hf03 |
| FE | da712e7 | 864804eb1797b8fdb0d2639971696e518c3bf254 | fix/b01-s05-agentic-uat-hf03 |
| AGTools | 33561cd | 50a0225da9ba2e114ea204ad8e379a30f9d17da9 | fix/b01-s05-agentic-uat-hf03 (new, D1) |
| Desktop | 092fd81 | ac39cb1f48ea6cdc29e5c494d12cd9eba2ce7bba (pins only) | fix/b01-s05-agentic-uat-hf03 |
| Gateway / DTA / engine / MCPilot | unchanged | unchanged | — |

## 2. PO decisions applied
D1 AGTools change (U03-c parse-only uploads stay out of the semantic queue). D2 DTA unchanged; E03 recorded with REVISION_UNKNOWN and a fixed revision. D3 authoring Workspace-only + "Workspace 열기". D4 expiry → needs_input + "다시 요청", TTL 300 s.

## 3. Gates
- A (RED on qa2): AGCore CLOSE-02 74 FAIL / 5 PASS (the 5 are U02-e guards); FE 0/10.
- B (GREEN): AGCore 79/79, FE 10/10.
- C (regression, failing-ID fingerprint vs qa2): AGCore 76 F / 1180 P / 176 S / 63 E, 0 new; FE 55 IDs, 0 new, tsc 0, vite OK; Desktop 1 F (same); AGTools 1 F (same).
- D (package): verify_pkgs ALL_OK for 5 assets (provenance SHAs = pins, trees = git archive, FE dist = 864804e, CLOSE-02 markers), Windows exe 9a9ed274… reused (src-tauri unchanged). SHA256SUMS re-checked after download (8/8 OK). macOS smoke 58/58, packaged product E2E 33/33. Windows / Linux runtime: NOT RUN.

## 4. E2E (harness + stub DTA, HTTP/DB level, not GUI)
- Tier 1: E03u, E03f, E04, E06, E08, E09, E11, E12, E18, E22, E23, E25 — PASS (HF03_CLOSE02_E2E_TIER1.md).
- Tier 2: E01, E02, E05, E07, E10, E17, E19, E20, E21, E24 — PASS; E13 NOT RUN at E2E (54-row integration matrix covers) (HF03_CLOSE02_E2E_TIER2.md).
- Tier 3: E15, E16 PASS, WS-L 2,000 full index PASS; **E14 FAIL** (HF03_CLOSE02_E2E_TIER3.md).
- Harness-only failures are kept as evidence (E03f run 1, E10 run 1, WS-L run 1, E16 runs 1–2); none changed the product or relaxed a product check.

## 5. Open findings (not fixed in qa3)
1. **E14** — one large file shows no embedding progress until it is fully embedded (`indexer._embed_chunks` writes vectors once). Parse ≤ 120 s, answers during indexing and the final state pass.
2. `omni.py` "[공용 도구]" guidance lists document.* in Workspace runs without an attachment; the function list hides them and a call gets `reference_type_mismatch` + suggestion. Present since qa2.

## 6. Existing tests whose contract changed (by PO decision, no check removed)
s03 unknown_revision (U01-a: reindex_required instead of silent reuse), s04 approval expiry (D4 needs_input), r36 approval_required, hf03 u11 (length rule → text.measure, AD-6). Each now asserts the new contract.

## 7. UAT-DEFERRED / NOT RUN
UAT-DEFERRED: E08 summary quality; E17/E18 natural-language understanding; E20 writing-length accuracy (auto check = reported number equals text.measure, PASS); GUI-only items (Workspace 열기 button, E19 console warning, UI click latency).
NOT RUN: Windows GUI, Linux runtime, live provider, E21 15 MB docx variant, E13 at E2E.

## 8. Governance
No real provider calls; no approval bypass or TTL change; existing releases untouched (qa2 SHA256SUMS identical after qa3); single candidate; no CI; DTA / Gateway / engine unchanged; main merge, RC2, production: HOLD.

## 9. PO next action
qa3 → **Muse Delta QA (independent, qa2 → qa3)** → Human PO UAT (incl. Windows GUI). Decide whether E14 progress is fixed before UAT or in the next WO.
