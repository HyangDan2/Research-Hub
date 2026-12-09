# GW-01 Gateway Unavailable — 원인 분석 (WO-B01-UAT-HF03)

## 증상 (PO UAT)
모델 등록 → 모델 상세의 기능 체크박스(채팅 등)를 선택하고 저장하면 `Gateway unavailable` Toast가 뜬다.

## 재현 (운영 Pi, 운영 데이터의 격리 사본. 운영 서비스·데이터는 변경하지 않음)
- 운영 release(`b01-eb65ebc`) 코드와 venv를 사용했다.
- policy, credential, callers는 임시 디렉터리 사본을 썼다. 파일 소유자와 권한도 운영과 같게 맞췄다.
- 서비스와 같은 자격으로 실행했다: `setpriv --reuid=<service uid> --regid=www-data --groups=www-data`.
  - systemd unit의 `User=hd2lab-ai-gateway`, `Group=www-data`와 같고, 보조 그룹은 없다.
  - `sudo -u ... -g www-data`로 실행하면 서비스 기본 그룹이 보조 그룹으로 붙는다. 그러면 버그가 가려지므로 재현에 쓰면 안 된다.
- 결과:
  - `PUT /admin/ai-gateway/api/registry/<ref>` 등 gateway.json에 쓰는 요청 49건이 모두 `503 gateway_unavailable`.
  - 내부 예외는 `PermissionError: [Errno 1] Operation not permitted`.
  - 위치는 `policy.atomic` → `os.chown(tmp, uid, gid)`.

## 원인
1. `policy.atomic()`는 파일을 교체할 때 기존 파일의 uid:gid를 `os.chown`으로 그대로 복사한다.
2. 운영 `gateway.json`과 `gateway.previous.json`은 그룹이 `hd2lab-ai-gateway`(서비스 기본 그룹)다. 2026-12-08 서비스 밖의 경로에서 기록된 것으로 보인다.
3. 서비스 프로세스는 `www-data` 그룹으로만 실행된다. 소유자라도 자신이 속하지 않은 그룹으로 chown하면 EPERM이 난다.
4. 이 예외는 라우트의 `(KeyError, TypeError, ValueError)` 처리에 걸리지 않는다. Starlette catch-all 미들웨어가 받아 `503 {"code":"gateway_unavailable"}`로 바꾼다. 로그 출력은 없었다.
5. 따라서 운영 Gateway에서는 gateway.json에 쓰는 모든 저장이 실패한다. 기능 선언, 프리셋, 프로파일, 서비스 할당, 로컬 모델 추가가 모두 해당한다.
   - Model Check 결과는 `model-checks.json`(그룹 `www-data`)에 저장되므로 정상 동작했다. 그래서 일부 기능만 고장 난 것처럼 보였다.

## 교정 (`AGPilot0010` `39a55b5`)
- `policy.preserve_owner()`를 추가했다.
  - 허용하는 경우: 비root 프로세스가 자기 소유 파일을 다른 그룹으로 chown하지 못하는 경우 하나뿐이다. 이때 파일은 프로세스 자신의 uid:gid로 남는다. 권한 비트(0600 등)는 그대로 유지된다.
  - root나 다른 소유자의 파일에서 chown이 실패하면 지금처럼 예외를 낸다.
- catch-all 미들웨어는 503 응답 형식과 Toast를 그대로 두고, 변환한 예외를 `LOG.exception`으로 남긴다.
- 테스트: `tests/test_b01_uat_hf03.py`의 GW-01 4건(EPERM 상황의 저장 성공, root에서는 실패 유지, PO 시나리오 PUT 200, 503 로깅).

## 운영 반영 (PO 승인 필요 · 미수행)
- 교정본을 배포하면 해결된다. 배포 후 첫 저장부터 파일 그룹은 `www-data`로 바뀐다.
- 배포 전에 임시로 해결하려면 운영 state 파일 2개의 그룹을 `www-data`로 바꾸면 된다(chgrp). 운영 설정 변경이므로 PO 승인이 필요하다.
- 재현에 쓴 임시 사본(credential 사본 포함)은 Pi에서 모두 삭제했다.
