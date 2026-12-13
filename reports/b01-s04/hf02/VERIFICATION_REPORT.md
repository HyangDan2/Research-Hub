# HF02 Verification and Reproduction

The official release's `multi.tgz` was verified against `SHA256SUMS.txt` with SHA256 `d8e71dd6573f7396f0a87f57ad79085cd8742966a2684a23b429fe33a4db0ec8`. The E2E executed its frozen server bundle with a temporary loopback configuration. The schema-update fixture adds a manifest-pinned data module to an isolated copy of the catalogue. The frozen server bundle and original module artefacts retain their release bytes. The independent official TypeScript SDK client resolved version 1.32.2 from the frozen source checkout's lock. [Reference Release](https://github.com/HyangDan2/MCPilot0001/releases/tag/v0.1.0-alpha)

```sh
PYTHONPATH=<pinned-AGCore> AGCORE_ENV=development \
  AGCORE_MCP_STDIO_ALLOW_UNSANDBOXED=true \
  <python-3.12> verify_reference.py <extracted-multi> \
  --fixture-unsandboxed --sdk <frozen-source-with-npm-ci> \
  --legacy-fixture <pinned-AGCore>/tests/fixtures/mcp_stdio_server.py \
  --out mcpilot-full-e2e.json
```

The loopback interoperability test uses the existing fixture-only stdio opt-in because the local sandbox blocks the Homebrew Node dynamic loader. This setting belongs to the isolated test launcher. Product sandbox settings and egress allowlists remain in force. Compare both protocol versions, full schema, raw blocks, prior/later catalogue snapshots, effect gating, and stale approval rejection using the sanitized evidence. [E2E Evidence](mcpilot-full-e2e.json)

## Candidate smoke

Results are recorded against the HF02 candidate pins. HF01 platform evidence remains attributed to HF01. Linux ARM64 is built for static validation unless executed separately. Runtime checks use loopback and make zero provider requests.

## Real Provider

Desktop and Server remain BLOCKED. No approved free model and candidate credential with a confirmed remaining ledger were available. No provider request was made. Existing 429 stop and no-retry rules apply to a separately authorized trial.
