# Muse HF03 Delta QA Handoff — `b01-s05-native-uat-hf03-qa1`

- **Work Order**: WO-B01-S05-UAT-HF03-PRODUCT-CLOSURE REV.01 FINAL
- **Candidate**: `b01-s05-native-uat-hf03-qa1`, a prerelease on `HyangDan2/AGPilot0017` with target `6fcf34d852ad44ac1a2e385258f43aa29be92a45`.
- **Audit mode**: a **single, diff-focused independent audit** of QA5 → HF03.
  - The QA5 evidence stays valid for areas HF03 did not change. Do not re-run past full QA.
  - Muse does not change product code or rebuild.
- **Claude's results are a self-audit.** Before the independent QA approves, Main merge and Production deployment are not allowed.

## 1. Exact diff scope

| Repo | QA5 | HF03 | Diff command |
|---|---|---|---|
| AGCore `AGPilot0005` | `e2e011cb7fd7e0955b5f59be9146802ba27a1ef4` | `f3783ad8a0342a09314aaeab275324e0fafff38b` | `git diff e2e011c..f3783ad` (`app/` 9 files +375/−40, 1 test file) |
| Frontend `AGPilot0011` | `5ab538048ba6232f685a488d295db548572f9666` | `8f897ed3f1081638d088d46ebcdaaf3af5f8be95` | `git diff 5ab5380..8f897ed` (17 files) |
| Desktop `AGPilot0017` | `482df4211dbd14fdbdaac6ef518bcb900fc11dfa` | `6fcf34d852ad44ac1a2e385258f43aa29be92a45` | `git diff 482df42..6fcf34d` (pins only; `src-tauri` 0) |

All three are on branch `fix/b01-s05-agentic-uat-hf03`. Gateway, DTA, inference engine, MCPilot and AGTools are unchanged from QA5.

## 2. Priority checks (P1 and new changes first)

1. **Catalogue SSoT (H01/H06/U03/U11)**:
   - `app/api/commands.py::caller_catalogue` must equal the tool set `bridge.build_tool_runtime` exposes to the model for the same scope and Workspace.
   - Every unavailable tool must carry a reason code.
   - The `/commands` command reason must come from the catalogue (X01).
   - `/agent/agents` must require `require_authenticated_caller`.
   - The FE must keep no static tool list (`toolGuide.ts`, `SlashMenu.tsx`).
2. **AGTools URL (U11)**, in `app/tools/policy.py`:
   - `resolve_managed_provider_url` must replace only the managed default, an empty value, or `base_url_source=deployment`. It must never replace an `admin` address.
   - The deployment URL must be loopback only.
   - Migration v4 must add to admin-full only, and must keep tools a user removed.
3. **Continuation (H03)**, in `conversation_state.py`:
   - A bare agreement continues reading only when the latest answer offered it.
   - An explicit "계속" still continues.
   - A legacy state without the new field must not turn every "ㅇㅇ" into `tool_choice=required`.
4. **Truthfulness (H07)**, in `truthfulness.py`:
   - Each file named in a save claim must have a verified write. Negated claims are excluded.
   - Check for false negatives and false positives on Korean particles and on paths that contain dots.
5. **Persona (H05/H10)**:
   - In `runner.py::persona_preference_block`, check the fence and control-character stripping, the 2000/4000 caps, and that the persona sits after the system rules.
   - In the FE, `persona.ts` migration must replace only the exact old default.
   - Residual: the pinned Gateway's route persona is still prepended (see the closure report §7).
6. **Approval / activation (U08/H11)**:
   - In `agentClient.ts::approveAgentRun`, the deadline must reject first and never re-send a decision.
   - `approvalDecisionSettled` must be used for both the live card and the restored card.
   - In `managed_authoring.py::activation_preview_snapshot`, the manifest must cover every file, omitted sizes must be stated, and `changed`/`unavailable` must mean "not activated".
7. **Archive (H02) / prompt rewrite (H04)**, in `provider.ts`:
   - `sync` must be passed on the main send.
   - There must be no forced "반드시 … 도구" text.
   - Long input must be replaced only when it was registered in this turn.
8. **Package**:
   - The 5 archive SHAs must equal `CHECKSUMS.sha256`.
   - `component-pins.json` must be `8109ce85…ce9b`, and equal in the SSoT, the release and the Server tarball.
   - Windows `HDAI.exe` must be the QA3 binary `9a9ed274…a693`; the reuse proof is in the closure report §5.
   - `external_provider_calls` must be 0.

## 3. Deferred to this Delta QA

- **H11: DEFERRED TO MUSE HF03 DELTA QA.** The Muse QA5 report had not arrived at freeze. Please merge any QA5 findings here.
- **U10**: duplicate `workspace.read_file`. It was not reproduced at code level. If you have a trace, compare tool call ids, revision, range and the reason for each re-call.

## 4. Evidence

All evidence is in Research-Hub `reports/b01-s05/hf03/`:

- `HF03_ENGINEERING_CLOSURE.md`
- `HF03_FINDINGS_REGISTER.md/.json`
- `HF03_CATALOGUE_RECONCILIATION.json`
- `HF03_VERIFICATION_METRICS.json` (JUnit hashes, product E2E checks, server smoke)
- `RELEASE_MANIFEST.json`
- `CHECKSUMS.sha256`
- `component-pins.json`

Tests:

- AGCore: `tests/test_b01_s05_uat_hf03.py`
- FE: `hd2ai-beta/tests/hf03-{catalogue,wpb,wpc}.test.mjs`

## 5. Known limits

- Windows GUI on real hardware and Live Provider: **NOT RUN** (environment). They are covered by `PO_HF03_UAT_CHECKLIST.md`.
- Linux runtime: BLOCKED (no host); only the archives were verified.
