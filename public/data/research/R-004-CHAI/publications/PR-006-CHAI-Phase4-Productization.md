# PR-006 — CHAI B0.1 Phase 4: Desktop·Server 제품화 (CHAI / CH2AI)

- Work order: WO-CHAI-B01-PHASE4 §9 (Research-Hub 갱신)
- 저장소: https://github.com/HyangDan2/QBPilot0001 · 브랜치 `beta`
- 빌드 입력 커밋: `6611e23` (feat(host): packaging fixes + UI-editable settings) · 릴리스 트리 tip: `2e13b3f`
- 검증 플랫폼: **macOS 15 (Apple Silicon, arm64) 1대**. Windows·Linux는 빌드도 실행도 하지 않았다.
- 이 보고서는 **제품화(패키징·운영·E2E)** 결과다. Phase 3의 지능 결과(PR-003, E-001/BR-001)는 변경하지 않았고,
  복합 Intelligence Score는 승인된 채점 기준이 없어 계속 **미평가**다.

## 1. 결론 (상태는 실행 결과에서 나온다)

| 항목 | 결과 | 근거 |
|---|---|---|
| CHAI Desktop — 셸이 백엔드를 스스로 기동·종료 | PASS | EV-005 UAT-01·UAT-09, `docs/RELEASE-PHASE4.md` §2 |
| CHAI Desktop — 설치 산출물(DMG) | macOS arm64에서 생성·실행 확인. **서명·notarization 미수행** | EV-006 |
| CH2AI Server — 프런트+API+healthz 단일 오리진 | PASS | EV-005 UAT-01 |
| CH2AI Server — 서비스 상주·재시작 후 세션 유지 | PASS (launchd `lab.hd2.ch2ai`) | EV-005 UAT-09 |
| 제품 E2E UAT-01..12 | **12 PASS / 0 FAIL / 0 NOT-RUN** (패키징된 제품 대상) | EV-005 |
| 신규 계층 도입 없이 | 통과 — 게이트웨이·오케스트레이터·별도 DB 없음, 셸과 데이터 위치만 다르다 | §2 |
| Windows·Linux | `[NOT-RUN: 이 환경에서 빌드 불가]` — 지원 완료로 표기하지 않는다 | EV-006 |
| 데스크톱 앱 창 픽셀 | `[NOT-RUN: Screen Recording 권한 없음]` — 창 목록 + 같은 백엔드 브라우저 렌더로 대체 | EV-009 |

## 2. 아키텍처 동결 확인

Phase 1–3에서 동결한 구현을 그대로 패키징했다: `create_deep_agent()`(Deep Agents 0.7.46) + LangGraph 1.2.25,
FastAPI `/v1/*` + SSE 7종, SQLite checkpointer/store, CompositeBackend(StateBackend, `/memories`·`/skills` →
StoreBackend), 네이티브 SkillsMiddleware, provider 직접 연결, MCP 도구. 두 제품은 같은 프런트 번들·같은 엔진
바이너리·같은 API를 쓰고, 차이는 **셸(Tauri vs 스크립트/launchd)과 데이터 폴더 위치**뿐이다.

패키징이 만들어낸 결함만 교정했다(신규 리팩터링 없음):

1. 동결 바이너리가 `apps/host/.env`를 찾지 못해 provider 0개 → 후보 탐색 순서 추가 + `ch2ai.sh`가
   `CHAI_DOTENV_FILE`을 **경로로** 전달. 클린 기동 후 providers 2개(nvidia ready)로 재검증.
2. 셸을 `kill -9`하면 사이드카가 고아로 남음 → CHAI 제품만 부모 PID 감시자. 실측: 강제 종료 후 **1초**에
   사이드카 종료·8787 해제.
3. 라이트 테마에서 투명 배경 버튼 글씨가 흰색으로 사라짐 → blanket CSS 규칙 제거, 재캡처로 확인.
4. 이전 run의 활동 수치가 화면에 남아 다음 run 결과로 오독될 수 있음 → run id 표시 + 전송 실패를
   `status=error`로 기록.
5. 공개 증거 위생 → 캡처는 `/v1/settings·/healthz` **응답 본문** 단계에서 사설 IP·홈 경로를 치환
   (DOM 수정은 React 재렌더로 무효라는 것을 실측으로 확인).

## 3. 제품 E2E (UAT-01..12)

`npx playwright test --config benchmarks/b01/product.config.ts` — 대상은 패키징된 CH2AI 단일 오리진.
live LLM 호출은 패키징이 바꾼 경로(chat·승인·중단·첨부·MCP·재시작·Ollama 폴백)에만 발생했고 mock 대체가 없다.

| ID | 제목 | 상태 |
|---|---|---|
| UAT-01 | 제품 시작·백엔드 연결 | PASS |
| UAT-02 | provider CRUD·모델 선택(재기동 없이 반영) | PASS |
| UAT-03 | 실제 chat·스트리밍 | PASS |
| UAT-04 | 세션 생성·복원 | PASS |
| UAT-05 | 도구 실행·승인 | PASS |
| UAT-06 | 중단·복구 | PASS |
| UAT-07 | 첨부·산출물 다운로드 | PASS |
| UAT-08 | MCP 설정·실호출(filesystem 읽기) | PASS |
| UAT-09 | 재시작 후 데이터 유지 | PASS |
| UAT-10 | 데스크톱·모바일 UI·테마 | PASS |
| UAT-11 | 시크릿·접근 경계 | PASS |
| UAT-12 | Ollama chat 중단 내성 | PASS |

마커는 항목별로 기록된다(EV-005). UAT-02만 캡처 위생 교정 후 재실행했고(`P4-1796790740205`), 나머지 11항목은
최초 12항목 실행(`P4-1796789865768`)의 상태를 유지한다 — 라벨만 정정했고 재검증으로 위장하지 않았다.

## 4. 실제 화면

EV-007(EV-008·EV-009 포함)은 제품 백엔드가 서빙하는 production 번들을 그대로 렌더한 캡처다. 목업·재현 렌더는
없다. EV-009는 예외적으로 **앱 창이 아니라** 같은 사이드카 오리진(:8787)의 브라우저 렌더이며, 셸 IPC가 없어
제품명 라벨이 `CH2AI`로 보인다(실제 셸에서는 `isDesktop()`이 참 → `CHAI Desktop`). 이 대체 관계를 라벨로 남긴다.

## 5. 릴리스 아티팩트

- CHAI: `CHAI.app`(89.7 MB) · `CHAI_0.1.0_arm64.dmg`(51.4 MB, sha256 `22c7c993…8d3bbaa7`, hdiutil UDZO) ·
  동결 사이드카 `chai-host`(22.6 MB, sha256 `020c1706…6249e`)
- DMG 해시가 `cfe70a6d…`에서 이동한 이유는 **셸만 재빌드**했기 때문이다: Rust가 panic location으로 실행 파일에
  박아 두는 crate 소스 경로(운영자 홈 경로 342건)가 릴리스 자산 스캔에 걸렸고, `strip -S`로는 지워지지 않는다(실측).
  `--remap-path-prefix`로 셸을 다시 만들고 DMG를 재생성했으며, 그 사이 **프런트·사이드카 바이트는 그대로다**
  — 번들 내 사이드카 `020c1706…` = 검증된 빌드, 번들 내 `web/index.html` = dist 해시 동일(EV-006 `binary_hygiene`).
  코드는 그대로이므로 빌드 입력 커밋도 `6611e23`에서 바뀌지 않았다.
- CH2AI: `ch2ai.sh`(build/start/status/restart/stop/backup/restore) · `install-service.sh`(launchd) ·
  `ch2ai.env.example`
- manifest·잠금: 버전 0.1.0 4곳, `requirements.lock`(deepagents 0.7.46 · langgraph 1.2.25 · fastapi 0.165.2 ·
  Python 3.13.7 arm64), `package-lock.json` 3곳, `Cargo.lock`, `THIRD-PARTY-NOTICES.md`(python 32 · web 4 ·
  rust 471 crates; 미해결 항목은 '확인 필요'로 남김)
- 런북: `docs/RELEASE-PHASE4.md` (설치·실행·설정·제거·백업/복원·접근 경계)

### 사전 릴리스 (GitHub Release **draft**)

WO §8의 '검증된 빌드 산출물만 Draft 또는 Pre-release로 준비한다'를 실행한 결과다. **publish하지 않았고, latest가 아니며, `main` 병합도 없다**(draft 기간에는 tag ref도 생성되지 않는다). 정식 발행은 PO 실사용 검수 통과 후의 일이다.

- 릴리스 id `474698578` · tag `v0.1.0-rc.1` · `isDraft=true` · `isPrerelease=true` · `publishedAt=null` · target `beta` · 자산 표 시점의 `beta` tip `da23d79`
- 링크: **https://github.com/HyangDan2/QBPilot0001/releases** (Drafts 탭, 릴리스 id `474698578`으로 특정). 미발행 draft의 화면 주소는 `/releases/tag/untagged-<임시 slug>`이고 **draft를 수정하면 slug가 바뀐다**(실측: 생성·편집 사이에 세 번 달라졌다). 발행 후 고정 주소는 `/releases/tag/v0.1.0-rc.1`이다.

| 자산 | MB | sha256 |
|---|---|---|
| `CH2AI-server-bundle-0.1.0-macos-arm64.tar.gz` | 43.33 | `33e6c3e99e85e4e97ae82ce0756b604e8714e67c422515df43bd7f93a508be35` |
| `CHAI-0.1.0-arm64.app.zip` | 45.54 | `d6a2e069475e92f90242a6aa4becffedc641ffebf022d4d5d32834a34dfae0fe` |
| `CHAI_0.1.0_arm64.dmg` | 51.42 | `22c7c993adcb762c7ed1f2017ce8f35c58e939405b3bc530d58072238d3bbaa7` |
| `KNOWN-ISSUES.md` | 0.0 | `1e4932363e257974f68721f34b024f35306848f4c541e1f5d800a19b88365f7c` |
| `RELEASE-PHASE4.md` | 0.02 | `522cd457f3c91dea3f3270fc30f1439234163005e7042361379f11ec437af859` |
| `THIRD-PARTY-NOTICES.md` | 0.01 | `4057c522b242ed11d421fd158f1ee1b7f018e0046a660838d8248af52f1fd57b` |
| `chai-host-sidecar-0.1.0-macos-arm64.zip` | 41.44 | `5f9612057518bc830c1c2441291f2eaeeadce8e23c0f9dfab8c54c6cc997de93` |
| `dependency-locks.tar.gz` | 0.06 | `6a0456b23705520feb880a8b266956ebbaa3c541ce0aa5884c7dd3fc43204f00` |
| `phase4-notes-sanitized.json` | 0.01 | `7be36df35c822b5e348becc79f72d43fce98468a00db6f85624cf28821d5b868` |
| `phase4-release-sanitized.json` | 0.0 | `5d8e4010fa39ccc44793156a497e2dd90a44332ba297c4af3c41bafe0262f709` |
| `phase4-report.html` | 4.64 | `532a38c584ae8052d84aaa824b2728718e958b9fc4a997ac21cd350794573bd1` |
| `phase4-uat-sanitized.json` | 0.0 | `64fff51d5b644c445e23ca9bf7739b2528b3a148b32bb0adba01794150e880c6` |
| `server-bundle-extract-test.txt` | 0.0 | `991ad1b8b8d3a7db155d14b0b4ca940df557a479d25b93dc50a3c02d798cef96` |
| `release-manifest.json` | 0.01 | 자기 항목이라 매니페스트 표에 없음 — GitHub digest로 대조 |

GitHub가 계산한 asset digest(sha256) 14종 전부를 로컬 `shasum -a 256`과 대조해 **일치**를 확인했다(총 186.5 MB, 단일 파일 최대 51.42 MB). 본문 표는 `benchmarks/b01/build_release_notes.py`가 매니페스트에서 렌더링한다. 업로드 전 시크릿·LAN 주소·홈 경로 스캔은 차단 0건, 보고 9건(모두 wheel 동봉 SBOM의 업스트림 CI 경로)이었다. 서버 번들은 추출 → 기동 → healthz/프런트/`/v1/sessions` → 정상 종료·포트 해제 검증을 자산 생성 시점에 매번 다시 돈다.

## 6. 남은 한계 (삭제하지 않고 남긴다)

- **인증은 단일 공유 토큰**: `CHAI_ACCESS_TOKEN`은 사용자별 격리가 아니라 모든 요청을 같은 값으로 통과시킨다.
  그래서 기본 바인딩은 `127.0.0.1`이고, WO §4에 따라 외부 네트워크 공개는 세션 격리 검증 이후로 미뤘다.
  → 여러 사람이 쓰는 서버 배포는 아직 **미지원**.
- **플랫폼 커버리지**: macOS arm64 1대. Windows·Linux는 빌드하지 않았다.
- **서명·notarization 미수행**: 내부 배포만 가능, 첫 실행에 우회 절차가 필요하다.
- **창 캡처 부재**: Screen Recording 권한이 없어 앱 창 픽셀 증거가 없다(대체 증거 §4).
- **MCP + 8192 창 조합**: Phase 3에서 `[NOT-RUN]`이던 항목을 패키징 단계에서 확장하지 않았다(WO §10 범위 밖).
- **비교군(pure-llm·basic-agent)·ablation**: 계속 미실행. E-004의 '미검증 항목' 중 **desktop packaging 부분은
  Phase 4로 해소**됐고, MCP+8192 제약과 비교군·ablation은 그대로 남아 있다.
- **Intelligence Score**: 정의(가중치)가 승인되지 않아 미공개·미평가. Phase 3 카테고리 값을 대체하지 않는다.

## 7. 재현

```bash
# 프런트 + 제품 E2E
npm --prefix apps/web ci && npm --prefix apps/web run build
npx playwright test --config benchmarks/b01/product.config.ts

# 데스크톱 제품
bash apps/desktop/build/build-sidecar.sh && bash apps/desktop/build/prep-bundle.sh
npm --prefix apps/desktop run build:app && bash apps/desktop/build/make-dmg.sh

# 서버 제품
bash apps/server/ch2ai.sh build && bash apps/server/ch2ai.sh start

# 증거 → 허브 산출물
python3 benchmarks/b01/collect_phase4_artifacts.py
python3 benchmarks/b01/build_hub_phase4_artifacts.py --release-commit <tip> --build-commit 6611e23
```
