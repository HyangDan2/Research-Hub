# WO-B01-S04-NATIVE-HF01 — S05 Forward-Port Handoff (for Codex)

> **Governance Note**: Per WO-B01-S04-NATIVE-HF01 §16, zero S05 branches (`feat/b01-s05-adaptive`) were modified during S04 maintenance. Forward-port the commits below into S05 **after Muse QA signs off on `b01-s04-native-hf01-qa1`**.

## Commits to Forward-Port (Cherry-Pick / Merge)

| Repository | Source Branch | Commit SHA | Summary of Changes | S05 Impact / Conflict Notes |
|---|---|---|---|---|
| `AGPilot0005` (AGCore) | `fix/b01-s04-native-hf01` | `1c851cd16626952a69725ac071f0985d2babd5ff` | WP-01 (JSON-body attachment ACL, `_normalize_paths`, `count_unreadable_files` / `SOURCE_ACCESS_ERROR`), WP-02 (legacy refs filter, citation check), WP-06 (`_ThinkTagStreamSplitter`, loopback `trust_env=False`, `SAFE_RESPOND` effort=`off` + dangling `tool_calls` close, validator wind-down), WP-08 (sync/store/embedding/ingest perf) | Low risk; check `langgraph_r1.py` and `validator.py` around S05 child-run orchestration |
| `AGPilot0006` (AGTools) | `fix/b01-s04-native-hf01` | `33561cd897ad87b6172cea2a35cbdd754cc6103c` | WP-01 (`session-attachment-*` admin bypass guard), WP-05 (dynamic DTA `/ready` vision probe), WP-08 (`include_content=true` on `/documents/{id}/chunks`) | Clean cherry-pick; zero Server deployment regression (dynamic probe only activates when `KNOWLEDGE_VISION_CAPABILITY_FILE` is unset and route is `provider-adapter`) |
| `CDXPilot0007` (DTA) | `fix/b01-s04-native-hf01` | `ed8dfdc880b9818fadd744ee0b49c5afca055a3d` | WP-05 (`vision` in `ROUTING_FUNCTIONS`, multimodal chat → `vision` route resolution, `/limits` `vision_ready`, DTA Console Vision slot) | Clean cherry-pick; additive to `/ready` and `/limits` (backward compatible with `AGPilot0010` network freeze) |
| `AGPilot0011` (Frontend) | `feat/b01-s04-native` | `2bde59b79d423b96a11579ef5c9811957da94089` | WP-01~04, WP-07 + WP-09 (Integrated `+` menu, Skill/Workflow Pickers, Schema Input Popover, JSON Fallback, C01~C05 Interaction Contract & 2-pane Manager) | Note: S05 `feat/b01-s05-adaptive` currently omits `fix/b01-s04-uat-hf01` (`31ba494`) and `feat/b01-s04-native`; merge `feat/b01-s04-native` into S05 after Muse QA |
| `AGPilot0017` (Desktop) | `feat/b01-s04-native` | `34a4f3834992689674491905be0607954ebfa5a2` | WP-01 (`AGCORE_WORKSPACE_STORAGE_ROOT` + `AGCORE_WORKSPACE_ALLOWED_ROOTS`), WP-04 (`async fn` Tauri commands + `capabilities/default.json` + close event), WP-05 (`KNOWLEDGE_VISION_GATEWAY_*`), QA2 pins | Merge `feat/b01-s04-native` and update `release-manifest.json` / `assemble_b01.sh` pins for S05 |
| `AGPilot0010` (Engine) | `fix/b01-uat-hf03.1` | `70eb0c3cfa58f9022e55cc5fd7899b159d7d94a7` | **No changes** (`network_freeze` preserved) | None |
