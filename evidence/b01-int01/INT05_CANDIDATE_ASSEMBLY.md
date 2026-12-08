# INT-05 — Candidate System Assembly

- 일시: 2026-12-08 · 원칙: 고정 SHA를 `git archive`로만 조립했다. 저장소 수정, 운영 서비스 교체·재시작, 배포는 하지 않았다.
- 판정: **Desktop Candidate, Beta Candidate 조립 완료** (LLM 호출 없는 범위)

## 1. 구성 SHA

| 구성요소 | SHA | Desktop | Beta |
| --- | --- | --- | --- |
| AGCore `AGPilot0005` | `71b737afc0ccc7fcf31b23d4d8ea1cccc7e63f8a` | ✓ | ✓ |
| AGTools `AGPilot0006` | `a3fa49a599d915537d034466668e16b3a4ea2f0f` | ✓ | ✓ |
| DTA `CDXPilot0007` (NET01) | `d3838bbf884bda04e66be828f042a0d3f20430b6` | ✓ | — |
| AI Gateway `AGPilot0010` (NET01) | `5806381939592b0ec5d2ae85fb20d381d8b4dd26` | — | ✓ |
| `hd2_inference_engine` 0.1.0 | 소스 = `AGPilot0010@5806381` (O-1 대응) | ✓ (venv) | ✓ (Gateway venv) |
| Shared Frontend `AGPilot0011` (`hd2ai-beta` + `hd2ai-shared`) | `705e8aa66d4d5052dfac041b6ba0dbb50c19b6a6` | ✓ | ✓ |
| Desktop Shell `AGPilot0017` (`hdai/`) | `1a5263f88174fd81833ced68a5a7b17e2feb69e7` | ✓ | — |

## 2. Frontend Build Contract

| 제품 | 명령 | 결과 |
| --- | --- | --- |
| Desktop | `VITE_BASE_PATH=/` + `VITE_ENABLE_WORKSPACE/CANVAS/SESSION_ATTACHMENTS=true` | `index-CqfZmfAa.js`, `index-D0MVnT8-.css`: 기존 HDAI.app 산출물과 같은 파일명(내용 해시) |
| Beta | `VITE_BASE_PATH=/admin/hd2ai-beta/` + 같은 3개 플래그 | **16개 파일 전체가 Pi 배포본 `b01-s01-hf01-705e8aa`와 sha256까지 같다**(`index-D7h9W3Bi.js`) |

- `tsc -b` 0 errors. Monochrome CSS(`index-D0MVnT8-.css`)는 두 제품이 같다.
- 관찰 O-3 (Low, 문서): 기존 S01 Closure Report의 Beta 빌드 명령에는 3개 플래그가 빠져 있다. 플래그 없이 빌드하면 배포본과 다른 JS(`index-CGszslck.js`)가 나온다. 배포본은 플래그를 넣어 빌드한 것이다.
- 관찰 O-4 (Medium, 조립 무결성): `AGPilot0017/scripts/assemble_b01.sh`에는 두 가지 문제가 있다.
  - Frontend를 고정 SHA가 아니라 **작업 트리**에서 빌드한다.
  - Python 런타임으로 공유 `.venv`를 **symlink**한다. 이 `.venv`에는 DTA가 `CDXPilot0007` checkout에서 editable로 설치되어 있고, 엔진은 출처 SHA를 알 수 없는 복사본이다.
  - 이번 Candidate는 이 스크립트를 쓰지 않고 별도 절차로 조립했다. 스크립트 수정은 S01 수정 범위에 해당하므로 PO 판단을 받는다.
  - 교정안(재현성 한정, 미적용): `cp1-audit/O-4_assemble_b01_proposal.diff`. 설명은 `cp1-audit/CP1_AUDIT_CORRECTION.md` §4에 있다.

## 3. HDAI Desktop Candidate (로컬, 격리)

- 위치: `<workspace>/.int01/cand-desktop/HDAI`
  - 상태 디렉터리 `.int01/cand-desktop/state`
  - 포트 18780/18767/18781/18782 (기본 8780~8782 미사용)
- 런타임 venv: 공유 `.venv`를 복제한 뒤 두 가지를 바꿨다.
  - editable DTA 제거
  - 엔진을 `5806381` 소스로 교체
  - 4개 프로세스 모두 이 venv의 site-packages와 고정 component cwd에서 실행되는 것을 `lsof`로 확인했다.
- 사용자 기존 상태 `~/Library/Application Support/HDAI`는 건드리지 않았다(mtime 02:19 유지).
- 기동: `start` 4/4 실행. DTA `/health` 200(`bind_address 127.0.0.1`, provider 미등록이라 `ready:false`), AGCore 200, Shell `/auth/session` 200.

## 4. HD2AI Beta Candidate (Pi, 격리)

| 구성요소 | 실행 | 격리 |
| --- | --- | --- |
| Gateway | `hd2lab-gw-int03-cand` (UDS `/run/hd2lab-gw-int03/api.sock`) | 정책·상태 사본 `/var/lib/hd2lab-gw-int03`, `IPAddressDeny=any` |
| AGTools | `hd2lab-int05-agtools` :18006 | `HD2_DATA_DIR` 빈 디렉터리. Vision·Embedding 외부 연동 env 제거. egress 차단 |
| AGCore | `hd2lab-int05-agcore` :18200 | 모든 상태 경로를 `/var/lib/hd2lab-int05-beta/state/agcore`로 옮김(운영 경로 참조 0, 운영 상태 파일 open fd 0). 새로 생성한 secret(운영 secret 재사용 안 함). Gateway token은 LoadCredential로 읽기만 함. egress 차단 |
| Frontend | `/var/lib/hd2lab-int05-beta/frontend` | 배포본과 같은 바이트. nginx 미연결(설정 변경 금지) |

- 코드 일치: `git archive`한 AGCore 579개·AGTools 144개 파일이 운영 릴리스 디렉터리와 sha256 불일치 0건이다.
- Runtime venv: 운영 `/opt/hd2lab-r32/agcore-venv`·`agtools-venv`를 읽기 전용으로 공유한다.
- 기동: AGCore health 200(`gateway_connected:true`, Candidate Gateway 경유), AGTools 200. 운영 4개 서비스는 active이고 변화가 없다.
