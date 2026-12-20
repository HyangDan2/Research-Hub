# HDAI B0.1 S05 HF03 — WP-B Engineering Handoff
- Date: 2026-12-20 (KST)
- PO decision: **FREEZE CURRENT CHECKPOINT / WP-B REJECTED / QA4 HOLD**
- Outgoing engineer: Codex
- Incoming engineer: Antigravity
- SSoT: [Research-Hub #10](https://github.com/HyangDan2/Research-Hub/issues/10), [#12](https://github.com/HyangDan2/Research-Hub/issues/12)
- Independent review: Muse / Duet (기존 역할 유지)

## 1. 동결 형상 및 사실
| Component | Pin / state |
|---|---|
| AGCore 실제 Beta 실행 (마지막 제출 증적) | 2368d38e9f44a10c06eef9d3d2c701350448db5c |
| AGCore 작업 브랜치 | fix/b01-s05-hf03-wpb-addendum03-rev01; 문서 정책 추가 0e77cdc3b4b65396a15751a3cbb266a5e4775127 |
| 이전 WP-A rollback | 9c0bad0 |
| AGTools/FE WP-A pin (재인수 시 실제 배치 대조) | 520d895 / ce070d4 (2026.12.17.5) |
| Server-HQ QA Bridge 이전 코드 후보 (보존 참고 전용) | 2ea344b87ffceefbeb7d12f1fc226c50467a064a; 가이드 교정 ba508d31e5db3c00fd4f8e934fdb41d2e0bcdf53 (fix/wpb-add03-rev01-qa-identity) |
| Research-Hub 작업 브랜치 | fix/b01-s05-hf03-wpb-addendum03-rev01 |
| Beta Live FAIL 증적 | a9939cc, [REPORT.md](https://github.com/HyangDan2/Research-Hub/blob/a9939cc/reports/b01-s05/hf03/WPB_REV00/ADDENDUM03/REV01/BETA_PRODUCT_UAT/LIVE/REPORT.md) |
| 기존 모델 (마지막 Live) | nvidia/nemotron-3.5-super-vl-120b-a12b, 실제 Beta 제품 route |

마지막 실측 B1 0/3, 동일 revision 149,590자 전 구간 읽기 100% / 코드 0/80 / 180.01초 INTERRUPTED 3회. 추정 입력 320,208 / 207,309 / 219,334; Provider 관측 287,166 / 186,288 / 197,066(마지막 호출 결측). 429 관측 0, 허위 완료 0. B2–B6/H01–H12 미실행. Engineering 회귀 신규 실패 0은 이전 후보의 오프라인 보고이며 제품 PASS가 아니다.

## 2. Codex 종료 지시
- 즉시 현행 구현·실모델 실행·배포를 중단한다. Main 병합, 후보 태그/릴리스 발행, 운영 Beta 교체/롤백, 계정·route 변경 금지.
- 기존 작업 브랜치의 git status, HEAD, 원격 pin, unpushed 변경/미완료 작업, 증적 위치, 마지막 배포 및 rollback 상태를 정리해 #10에 HANDOFF ACK를 남긴다. 미커밋 변경은 삭제/reset/stash 유실하지 말고 안전한 checkpoint로 보존; 비밀 제거 후 필요 증적만 push(force-push 금지). 기존 변경을 새 기능 구현으로 확대하지 않는다.
- 현 상태 동결은 실패한 후보를 정식 릴리스로 승인한다는 뜻이 아니다. Beta는 마지막 배치 그대로 보존. Codex 개발 세션 종료.

## 3. Antigravity 인수 지시
- #10/#12, Child Issues AGPilot0005 #15/#16/#17, Server-HQ #12(기존 증적만), Research-Hub #11을 읽고 위 pin 및 outgoing ACK를 대조한다. 이전 코드/증적과 운영 상태를 덮어쓰지 않는다. 독립 작업 브랜치에서 인수하며 동결 기준선은 유지한다.
- [PO 통합 개선 설계](https://github.com/HyangDan2/Research-Hub/issues/10#issuecomment-7886102321)의 원인 검증을 우선한다. 기존 Trace 재생과 실제 요청 직렬화 경로에 기반하여 compaction 미발동, 중복 원문 및 tool schema, cursor·상한 오류/재조회, 최종 종합 예산 소진, Gateway queue vs provider 처리 지연을 구분. 과잉 설계 금지.
- Full/Targeted Coverage, Evidence fidelity, bounded projection/compaction, 최종 종합 예산 및 부분 근거 보존을 기존 Sole AgentRunner/UnifiedToolRegistry/OmniToolRuntime/Delivery Gate 내에서 검토한다. 새로운 Runtime/DB/Gateway/Bridge, fixture 특화 하드코딩, 단순 timeout/limit 증설, 승인/무결성 우회 금지.
- 첫 산출물: 원인별 코드 위치 및 증적, 최소 구조 개선안, 기존 Architecture 대비 영향도, deterministic RED→GREEN 및 동일 작업 Live 검증계획. Muse/Duet 검토 의견과 수렴시킨 뒤 #10에 보고하고 PO의 차기 구현·Live 지시를 대기한다. 이번 인수만으로 실모델 호출·배포·후보 동결 해제가 승인되지 않는다.

## 4. 강제 UAT 정책
- [AGCore AGENTS.md](https://github.com/HyangDan2/AGPilot0005/blob/0e77cdc3b4b65396a15751a3cbb266a5e4775127/AGENTS.md), [Server-HQ HARNESS_GUIDE.md](https://github.com/HyangDan2/Server-HQ/blob/ba508d31e5db3c00fd4f8e934fdb41d2e0bcdf53/docs/HARNESS_GUIDE.md) 준수.
- 별도 QA Bridge 신설·증설·개편 금지. 실제 HD2AI Beta 제품 경로에서 Mac mini Chrome, 기존 Gateway/NVIDIA 연결로 검증. 세션 만료 시 Human Officer에게 기존 Beta 계정으로 로그인 요청하고 이어서 테스트. 별도 인증/권한 테스트·계정 변경 금지; Public/Production 및 승인 외 공유 서비스 보호. 429 즉시 중단.
- 차기 Live 승인 시 B1 3/3: 600초 내 80/80 유효 완료, 근거 일치, 허위 완료 0(PO 개정 오더: 시간·토큰·161K 기준은 측정·기록만 하며 1단계 합격 판정에 미사용). 실제 provider usage와 결측 별도 표시. B1 통과 후 잔여 B/H 평가. Mock을 Live PASS로 대체하지 않는다.
- PPTX 생성/승인 오류, Artifact Explorer, 메모리 경량화는 별도 backlog로 유지한다.

## 5. 관리 상태
FREEZE는 이 인계 시점의 기준선 보존이며 릴리스 동결/인수 완료 확인이 아님. Codex ACK 및 Antigravity 인수 보고는 별도 기록한다.