# INT-02 — Gateway / Beta Runtime Baseline (실측)

- 일시: 2026-12-08 12:30–13:00 KST · 방식: Pi ControlMaster 읽기 전용 점검
- 서비스 재시작: `hd2lab-agcore`(Beta :8200)만 2회 재시작했다. 1회차는 PO 재시작 승인, 2회차는 PYTHONPATH 교정 승인에 따른 것이다. Gateway·Public·Solver는 건드리지 않았다.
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

## 4. Runtime Configuration Drift: 해소됨 (2026-12-08, PO 승인)

- 증상: 실행 중인 AGCore 프로세스의 `PYTHONPATH`가 `/var/www/releases/agcore/r32-2120993`이었다. 1차 재시작 후에도 그대로였다.
- 원인: `92-r32.conf`의 `EnvironmentFile=/etc/hd2lab-agcore/agcore-r32.env`가 `93-b01.conf`의 `Environment=PYTHONPATH=…/b01-s01-fixed`를 덮어썼다. systemd는 같은 키에 대해 EnvironmentFile 값을 Environment 값보다 우선한다.
- 교정 방식: `agcore-r32.env`는 수정하지 않았다. 이 파일을 고치면 "93-b01.conf를 지우면 r32로 돌아간다"는 기존 Rollback이 깨지기 때문이다. 대신 B01 전용 파일을 추가했다.
  - 새 파일 `/etc/hd2lab-agcore/agcore-b01.env` (`PYTHONPATH=/var/www/releases/agcore/b01-s01-fixed` 한 줄)
  - `93-b01.conf`에 `EnvironmentFile=/etc/hd2lab-agcore/agcore-b01.env` 추가. EnvironmentFile 목록의 마지막에 오므로 r32 값보다 우선한다.
  - 원본 백업: `/root/93-b01.conf.bak-20261208-pypath`
  - 실행: `daemon-reload` 후 `hd2lab-agcore`만 재시작했다.
- 검증:
  - 3초 안에 `/api/v1/health` 200을 받았다(`gateway_connected:true`).
  - 프로세스 환경 `PYTHONPATH=/var/www/releases/agcore/b01-s01-fixed`, cwd도 같은 경로다. `AGCORE_GATEWAY_ROUTE=hd2ai-beta`와 ledger 설정은 유지됐다.
  - Public :8201 200, Gateway·AGTools active로 영향이 없다.
- Rollback: `agcore-b01.env`의 효과를 없애려면 `93-b01.conf`를 백업본으로 되돌린다. 93-b01을 통째로 지우면 r32로 돌아간다. 어느 쪽이든 `daemon-reload` 후 재시작한다.
- 잔여(Low, 미조치): agcore drop-in 16개 중 10개와 env 파일 4개가 PYTHONPATH를 각각 지정하는 누적 구조는 그대로다. 정리하려면 별도 승인이 필요하다.

## 5. Rollback 기준점

- Gateway: GW01 백업 `gw01-20261208`(root 전용), 이전 릴리스 `r32-04ca6cd`, `gateway.previous.json`(12-08 02:16)
- Beta static: `/var/www/releases/hd2ai-beta/b01-s01-5b321bf`
