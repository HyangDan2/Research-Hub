# INT-02 — Gateway / Beta Runtime Baseline (실측)

- 일시: 2026-12-08 12:30–13:00 KST · 방식: Pi ControlMaster 읽기 전용 점검
- 서비스 재시작: `hd2lab-agcore`(Beta :8200) 1회만 수행했다(PO 승인). Gateway·Public·Solver는 건드리지 않았다.
- 판정: 운영 기준선 확정. **운영 Gateway = `3b94659`, NET01 `5806381` = 미배포 Candidate**

## 1. 실행 버전 (Git tree ↔ 릴리스 파일 SHA-256 전수 대조)

| 구성요소 | systemd / 실행 위치 | SHA | 대조 |
| --- | --- | --- | --- |
| AI Gateway | `hd2lab-ai-gateway.service`, cwd `/opt/hd2lab-ai-gateway/current` → `releases/r36-3b94659`, runtime venv `runtimes/r36-3b94659` (drop-in `98-gw01-r36-runtime.conf`), UDS `/run/hd2lab-ai-gateway/api.sock`, 전환 12-08 02:16:42 | `3b94659` | 48/48 일치 |
| AGCore Beta :8200 | `hd2lab-agcore.service`, cwd `/var/www/releases/agcore/b01-s01-fixed` | `71b737a` | 579/579 일치 |
| AGTools :8006 | `hd2lab-agtools.service`, cwd `/var/www/releases/agtools/b01-a3fa49a` | `a3fa49a` | 144/144 일치 |
| HD2AI Beta static | `/var/www/HD2Lab/hd2ai-beta` → `b01-s01-hf01-705e8aa` | `705e8aa` | symlink 일치 |
| AGCore Public :8201 | `dynamic-compaction-20261124-r1`, 2026-11-27 이후 무변경 | — | 대상 외 |

## 2. Gateway 정책

- 파일: `GATEWAY_POLICY=/home/pi/webserver/HD2chatbot/gateway/gateway.json`
- schema 7, **revision 141**, sha256 `2214f5a795ad61fc43306c06ff23608dea6ddc9915822646935fb810f2716f07`. `reports/WO-B01-GW01_DEPLOYMENT_REPORT.md`의 값과 같다.

| Route | system_prompt_mode | history_overflow | allow_task_instructions |
| --- | --- | --- | --- |
| hd2ai-beta | passthrough | reject | true |
| hd2ai-beta-qa | passthrough | reject | true |
| hd2ai-public | override | trim | false |
| hd2ai-solver | merge | reject | true |

`hd2ai-beta`에는 `no_think_suffix` 값이 남아 있다. 하지만 엔진(`engine.py`)은 passthrough일 때 persona를 빈 문자열로 만들고 suffix를 persona에만 덧붙이므로 실제로 주입되지 않는다. 설정 잔존(Low)으로 기록한다.

## 3. Beta Caller Token 경로

- AGCore 연결: `AI_GATEWAY_SOCKET=/run/hd2lab-ai-gateway/api.sock`, `AGCORE_GATEWAY_ROUTE=hd2ai-beta`
- 토큰: `LoadCredential=agcore_beta_gateway_token:/etc/hd2lab-ai-gateway/hd2ai-beta.token` (값은 열람·기록하지 않음)
- Gateway caller 목록에는 10개 route가 등록돼 있다.

| 요청 | 결과 |
| --- | --- |
| Gateway `/health` (UDS) | 200 |
| Beta 토큰으로 `/internal/hd2ai-beta/limits` | 200 (rev 141, ctx 131072, nemotron-3.5-super) |
| Beta 토큰으로 `/internal/hd2ai-public/limits` | 403 |
| 토큰 없이 `/internal/hd2ai-beta/limits` | 403 |
| 재시작 후 AGCore `/api/v1/health` | 200, `runtime_engine: langgraph_r1`, `gateway_connected: true` |

## 4. Runtime Configuration Drift (미해결, 설정 변경 승인 필요)

- 실행 중인 AGCore 프로세스 환경은 `PYTHONPATH=/var/www/releases/agcore/r32-2120993`이다. 재시작 후에도 같다.
- 원인: `EnvironmentFile=/etc/hd2lab-agcore/agcore-r32.env`의 `PYTHONPATH`가 drop-in `93-b01.conf`의 `Environment=PYTHONPATH=…/b01-s01-fixed`를 덮어쓴다. systemd는 EnvironmentFile을 Environment보다 우선한다.
- 영향: uvicorn이 `app_dir`(cwd = b01-s01-fixed)을 `sys.path[0]`에 넣으므로 `app` 패키지는 b01-s01-fixed에서 로드된다. 다만 r32 경로가 sys.path에 남아 있어, cwd에 없는 최상위 모듈은 r32 릴리스에서 로드될 수 있다.
- 부가: agcore drop-in 16개 중 10개, env 파일 4개가 PYTHONPATH를 각각 지정한다.
- 교정안(미실행): `agcore-r32.env`의 PYTHONPATH를 b01-s01-fixed로 바꾸거나, 새 drop-in의 EnvironmentFile로 덮어쓴 뒤 재시작한다. **설정 변경이므로 PO 승인 대상이다.**

## 5. Rollback 기준점

- Gateway: GW01 백업 `gw01-20261208`(root 전용), 이전 릴리스 `r32-04ca6cd`, `gateway.previous.json`(12-08 02:16)
- Beta static: `/var/www/releases/hd2ai-beta/b01-s01-5b321bf`
