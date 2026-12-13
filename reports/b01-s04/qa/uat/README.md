# HF02 Server UAT · 격리 실행 기록

이 준비는 동결 Server tarball, Linux ARM64 Desktop에 포함된 Python 3.12.16, MCPilot v0.1.0-alpha의 `multi.tgz`와 검증된 Node 22.23.4, Server-HQ Auth overlay `d362ce368832ea049c182766163ec9e26b907ecf`를 사용한다. Auth overlay는 `services/admin-auth`, `HD2Lab/theme-toggle.{css,js}`, `HD2Lab/favicon.svg`의 Git archive다. 제품 후보 ZIP과 tarball은 [Manifest](../../hf02/RELEASE_MANIFEST.json)의 SHA-256을 따른다.

운영 서버에서 이 스크립트를 실행하지 않는다. Linux ARM64 격리 VM에서 `127.0.0.1:19443`만 호스트 loopback으로 전달한다. 내부 포트 19441, 19442, 19444는 포워딩하지 않는다. 격리 VM에 nginx, OpenSSL, bwrap을 준비한다. 테스트 플랫폼은 macOS 호스트의 Lima ARM64 VM이다.

- 검증된 ARM64 Portable을 VM의 `~/s04-qa/HDAI-B0.1-linux-arm64`에, 동결 MCPilot `multi.tgz`는 `~/s04-qa/frozen`에 푼다. Node 바이너리는 게스트의 `/usr/local/bin/node`에 둔다.
- 새 `~/s04-uat`에 Server tarball과 Auth overlay를 풀어 `server/`, `services/admin-auth/`, `HD2Lab/`을 sibling으로 배치한다. 이 폴더에 본 디렉터리의 Python 스크립트와 [MCP 검증 fixture](../../hf02/verify_reference.py)를 복사한다.
- 번들 Python으로 Auth 전용 venv를 만든 뒤 Auth의 requirements를 설치하고 `venv/bin/python run_uat.py`로 처음 시작한다. 내부 Gateway 자격 증명, UAT 로그인과 TLS는 신규 `state/`의 권한이 제한된 파일에 생성된다. TLS 인증서와 로그인 파일만 PO에게 안전한 경로로 전달한다.
- `PYTHONPATH="$PWD/server/components/agcore" <번들 Python> mcp_uat.py prepare`로 격리 fixture를 만든다. Supervisor를 종료·다시 시작한 뒤 `venv/bin/python mcp_uat.py register`로 두 transport를 등록한다. 실행 중 `kill -TERM "$(cat state/supervisor.pid)"`로 일괄 종료한다.
- Provider 구성은 `PYTHONPATH="$PWD/server/components/gateway" <번들 Python> provider_uat.py nvidia` 또는 `lan`으로 진행한다. 이 구성 도구는 모델 호출을 수행하지 않는다. LAN에는 기존 허용된 Ollama 호스트의 URL을 입력한 뒤 Gateway UI에서 모델 ID를 선택한다.

증적 · 익명 Beta 접근은 로그인으로 이동했고, 위조 identity와 잘못된 CSRF 요청은 거부됐다. 인증 후 frozen assets, Workspace/Canvas, Gateway의 접근이 가능했다. Chromium의 SSO 로그인과 Beta 렌더를 검사했고, 두 MCP transport의 허용 도구 discovery와 합성 첨부 CRLF 원본 복원을 확인했다. AGTools의 소유자 및 tenant는 브라우저 입력을 제거하고 서버에서 설정한다. 포트 노출과 격리 종료·재시작을 확인했다. 검증용 SSO DB를 보존하고 PO용 신규 격리 DB와 별도 로그인 파일을 준비했다. 자격 증명과 런타임 로그는 Git에 보관하지 않는다. [UAT 체크리스트](../PO_UAT_CHECKLIST.md)
