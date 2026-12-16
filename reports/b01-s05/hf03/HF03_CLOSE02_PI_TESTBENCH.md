# HF03 CLOSE-02 — pi QA testbench on qa3 (setup record, 2026-12-16)

Host: raspberrypi (hyogidevrsp). Unit: `hd2ai-beta-qa-upstreams.service` (sandboxed: PrivateNetwork, ProtectSystem=strict,
production state paths inaccessible). Real model path: Gateway QA route `hd2ai-beta-qa` via `/run/hd2lab-ai-gateway-qa/api.sock`.

## Cause of the previous failure (since 2026-12-14 20:28)
The route now advertises `context_tokens 65536 / max_output_tokens 8192` (revision 168, nvidia/nemotron-3.5-super-vl-120b-a12b);
the fixture's `real_gateway.py` accepted at most 10,000 / 1,024 and failed closed ("route contract is unavailable or exceeds bounds").

## What changed (PO decision: raise the testbench bound; Gateway unchanged)
- Repos: qa3 commits fetched into the testbench bare repos as `refs/close02/qa3` (AGCore 2aa8f5f, AGTools 50a0225). Existing refs untouched.
- Code: new copy `source-staging/qa-code-close02` (from qa-code-c2c5bf9). 4 edits:
  - `run_upstreams.py`: AGCORE_REVISION 2aa8f5f…, AGTOOLS_REVISION 50a0225…; `AGCORE_STATE_DIR` = fixture data dir
    (qa3 otherwise defaults its Library overlay to `/var/lib/hd2lab-agcore`, which the sandbox blocks).
  - `real_gateway.py`: MAX_CONTEXT_TOKENS 65,536, MAX_OUTPUT_TOKENS 8,192. Other guards unchanged (protected routes, private socket,
    wire-size check, 15 s request timeout, fail-closed production config).
- Venvs: copies `venvs/agcore-close02`, `venvs/agtools-close02` + qa3 requirements (openpyxl, jsonschema, tzdata). `pip check` clean.
- Unit: drop-in `/etc/systemd/system/hd2ai-beta-qa-upstreams.service.d/zz-close02-qa3.conf` (new code, new venvs, new empty data root
  `/var/lib/hd2ai-beta-qa/upstreams-close02`). Rollback: remove the drop-in, `daemon-reload`, restart.
- Kept unchanged: qa-code-c2c5bf9, original venvs, `/var/lib/hd2ai-beta-qa/upstreams`, Gateway, production AGCore/AGTools services.

## Readiness (no model call made)
- Unit active; children run from agcore-close02 / agtools-close02; descriptor `model_mode: gateway`.
- Exported tree markers: `approval_expired_not_resumable`, `GENERIC_NAME_STEMS`, AGTools `set_semantic_exclusion` present.
- AGCore `/api/v1/health` healthy, `gateway_connected: true`; unauthenticated `/api/v1/workspaces` → 401.

## Fidelity limits of the fixture profile (decide before measuring)
Fixture tool policy = workspace list/read/retrieve + canvas only; runtime `max_tool_calls 3`, `max_agent_steps 3`, `run_timeout 30 s`;
request timeout 15 s; ≤ 25 files / 5 MiB per file; local embedding. `max_tool_calls 3` caps repeated reads, so U10 needs the product
runtime limits for a meaningful count.

## Update — PO decisions 2026-12-16 (route 256k/16k, product defaults)
- Gateway: preset `preset-92ea5fa69675ad8577105b8d` (used only by route `hd2ai-beta-qa`) set to 262,144 / 16,384 through the Gateway's own
  `Policies.edit_profiles(action=preset_save)` under its lock: revision 168 → 169, route version 3. Backup `gateway.json.bak-close02-20261216201128`.
- Bridge: drop-in `hd2ai-beta-qa-gateway-bridge.service.d/95-close02-qa3.conf` → `qa-code-close02/deploy/qa-gateway/bridge.py`
  (wo-int03 bridge, bounds 262,144 / 16,384), `QA_GATEWAY_ROUTE_VERSION=3`. 90-wo-int03-wide.conf kept.
- Fixture: bounds 262,144 / 16,384, request timeout 300 s (= bridge CALL_TIMEOUT); `CLOSE02_PRODUCT_LIMITS=1` → product tool policy
  (seeded `hd2ai-beta=admin-full` via `AGCORE_TOOL_POLICY_SERVICE_BINDINGS`, as Desktop seeds `hdai-desktop=admin-full`), default runtime
  limits, context budget from the route. Storage limits of the fixture (25 files, 5 MiB/file, 12 MiB/workspace) kept.
- Live U10 measurement: HF03_CLOSE02_LIVE_U10.md.

## Update — 입력 가드 토큰 기준 전환 (PO 결정, 2026-12-16)
- 이유: fixture(`real_gateway.py`)와 브리지(`bridge.py`)가 요청 바이트를 토큰으로 셈(1바이트=1토큰) → 한글 위주 대화가 라우트 실제 한도의 약 1/3에서 차단됨(HF03_CLOSE02_LIVE_STRESS §5: L3 ×2, L4-1).
- 변경: 새 코드 사본 `source-staging/qa-code-close02-tg` (qa-code-close02 복사 + `patch_tokenguard.py`). 두 가드 모두 `ceil(bytes/3) > context − output − 256`. 다른 계약 검사(라우트·버전·한도·보호 라우트)는 그대로.
- 배치: 새 drop-in `hd2ai-beta-qa-upstreams.service.d/zz-close02-tg.conf`(data-root `upstreams-close02-tg`), `hd2ai-beta-qa-gateway-bridge.service.d/96-close02-tg.conf`. 이전 drop-in·코드·데이터 유지. 되돌리기: 두 파일 삭제 → daemon-reload → 재시작.
- 준비 확인(모델 호출 없음): 두 유닛 active, 프로세스가 `-tg` 사본에서 실행, `/api/v1/health` 200 `gateway_connected:true`, `/api/v1/commands` 200. 운영 hd2lab-agcore/agtools/ai-gateway active(무접촉).
- 미실시: 전환 뒤 실모델 재실행(L3·L4) — PO 지시로 여기서 멈춤.
