# CI 워크플로 등록 (1회, GitHub 웹)

Pickle(GitHub App) 연결에는 `workflows` 권한이 없어 ``.github/workflows/`` 경로를 API·git으로 쓸 수 없습니다.
실제 오류: `refusing to allow a GitHub App to create or update workflow '.github/workflows/deploy.yml' without 'workflows' permission`.
그래서 이 한 파일만 저장소 소유자(웹 로그인) 세션에서 만들어 주셔야 합니다. 나머지 파일·커밋은 모두 이미 푸시되어 있습니다.

## 단계

1. 워크플로 내용 복사 — https://raw.githubusercontent.com/HyangDan2/Research-Hub/main/docs/ci/deploy-workflow.yml.txt
   (같은 내용이 이 폴더의 `deploy-workflow.yml.txt`에도 있습니다.)
2. 새 파일 만들기 — https://github.com/HyangDan2/Research-Hub/new/main/.github/workflows/deploy.yml
   파일명이 `.github/workflows/deploy.yml`인지 확인하고, 1에서 복사한 내용을 그대로 붙여넣은 뒤 `Commit changes`.
   (커밋 메시지 예: `ci: add Build & Deploy Research Hub workflow`)
3. Pages 활성화 — https://github.com/HyangDan2/Research-Hub/settings/pages
   `Build and deployment` → `Source`를 **GitHub Actions**로 선택.
4. 저장소 기본 브랜치 정리 — https://github.com/HyangDan2/Research-Hub/settings
   `Default branch`를 **main**으로 변경한 뒤 임시 브랜치 `probe-no-workflow` 삭제.

## 이후

- 3번을 마치면 `main` 푸시(또는 `Actions → Build & Deploy Research Hub → Run workflow`)로 8단계가 돌고 `https://hyangdan2.github.io/Research-Hub/`에 배포됩니다.
- 배포가 끝나면 Web-HQ `PR #104`를 머지해 랜딩 내비 `Research` 링크를 켭니다.
- 배포 직후 라이브 검증: `node scripts/verify-live.mjs --url=https://hyangdan2.github.io/Research-Hub/` (HTTP 200, 딥링크 6종, 1440×900·390×844 콘솔/페이지 오류 0, 문서 스크롤·가로 오버플로 0, 테마 전환·유지. 스크린샷은 `--shots` 경로에 저장)
