# INT-03 (1/2) — Candidate Gateway 격리 기동과 오프라인 검증

- 일시: 2026-12-08 14:17 KST · 대상: Gateway `AGPilot0010 @ 5806381939592b0ec5d2ae85fb20d381d8b4dd26`
- 판정: **오프라인 범위 PASS**. Real Provider E2E는 **NOT VERIFIED**이며, 유료 호출 승인을 기다리는 중이다.

## 1. 격리 구성 (운영 Gateway 무변경)

| 항목 | 운영 | Candidate |
| --- | --- | --- |
| 실행 | `hd2lab-ai-gateway.service` | transient unit `hd2lab-gw-int03-cand.service` |
| 코드 | `releases/r36-3b94659` | `/var/lib/hd2lab-int03-cand/rel-5806381` (`git archive 5806381`) |
| venv | `runtimes/r36-3b94659/venv` | 운영 venv 복제본에서 `hd2_inference_engine`만 5806381 소스로 교체. 운영 대비 차이는 `engine.py` 1개 |
| 소켓 | `/run/hd2lab-ai-gateway/api.sock` | `/run/hd2lab-gw-int03/api.sock` |
| 정책·상태 | `/home/pi/webserver/HD2chatbot/gateway/` | `/var/lib/hd2lab-gw-int03/` (gateway.json·model-checks.json 복사본, usage DB는 빈 상태에서 시작) |
| 자격증명 | LoadCredential | 같은 원본을 LoadCredential로 읽기만 한다. 복사하지 않는다. custom-keys는 제공하지 않는다. |
| 네트워크 | 제한 없음 | `IPAddressDeny=any`, `IPAddressAllow=localhost` |

- 정책 복사본 sha256 `2214f5a7…`은 운영 rev 141과 같다.
- 기동 후에도 운영 `gateway.json`·`model-checks.json`·`usage.sqlite3`의 해시와 mtime이 그대로다.

## 2. 자동 Model Check 위험 (관찰 O-2)

- `model_checks.loop`는 기동 10초 뒤부터 15초 주기로 돈다. 검사 결과가 없거나 24시간이 지난 모델이 있으면 text·tools·reasoning·image 4종 프로브를 **실제 Provider에 호출**한다.
- 운영 정책 기준 대상은 NVIDIA 1개, custom 5개(EXAONE·NVIDIA·Gemini ×3), Ollama 1개다. 모델당 최대 4회이므로 기동만으로 최대 약 28회 호출이 나갈 수 있다.
- 이 동작은 운영 Gateway에도 있다(3b94659 → 5806381 사이 `model_checks.py` 변경 0줄). 운영 결과의 갱신 예정 시각은 12-08 16:50과 21:13이다.
- 대응:
  - 운영 결과 파일을 복사해 fingerprint가 같은 모델은 재검사 대상에서 빠지게 했다.
  - 외부 egress를 커널 수준에서 차단했다. 사전 시험에서 외부 curl은 exit 6, loopback은 200이었다.
  - 실측: 기동 후 Candidate의 model-checks.json이 변하지 않았다.

## 3. 오프라인 검증 결과

| 검증 | 기대 | 결과 |
| --- | --- | --- |
| `/health` | 200 | 200 `{"ready":true}` |
| Beta 토큰 → `/internal/hd2ai-beta/limits` | 200 | 200 (rev 141, ctx 131072) |
| Beta 토큰 → `/internal/hd2ai-public/limits` | 403 | 403 |
| 토큰 없음 → beta limits | 403 | 403 |
| 약 1.4M 토큰 입력 (overflow=reject) | 422 거부, upstream 호출 없음 | 422 `context_exceeded` (max_input 131056) |
| `include_persona=true` (passthrough) | 422 | 422 `prompt_mode_conflict` |
| 일반 요청 (egress 차단 상태) | upstream 연결 실패 | 503 `connection_failed`. 호출이 Provider에 도달하지 않아 비용이 없다. |

유형: Real Candidate 코드, 운영 정책 복사본, 실제 UDS 경로를 쓴 **Integration (Provider 제외)** 검증이다.

## 4. 남은 항목

- PO 정정 지시(2026-12-08): 실제 Provider 호출, Probe, 자동 Model Check를 금지했다. payload는 Outbound Capture와 Contract Test로 검증했다 → `INT03_PAYLOAD_CONTRACT.md`. Real Provider는 NOT VERIFIED로 둔다.
- Candidate의 socket 권한은 0666이다. 운영은 `socket_mode.py`를 ExecStartPost로 실행한다. 상위 RuntimeDirectory가 0750이라 접근 범위는 제한된다.
- 정리: `systemctl stop hd2lab-gw-int03-cand`, 이후 `/var/lib/hd2lab-int03-cand`와 `/var/lib/hd2lab-gw-int03` 삭제.
