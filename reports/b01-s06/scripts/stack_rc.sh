cd /private/tmp/claude-501/s/035365726350/scratchpad; rm -rf state_a; mkdir -p state_a/folders; : > stub.log
/private/tmp/claude-501/s/035365726350/scratchpad/venv-stack/bin/python -m uvicorn stub_model:app --host 127.0.0.1 --port 18790 --log-level warning &
P=$!; trap 'kill $P' EXIT
export AGCORE_WORKSPACE_ALLOWED_ROOTS="workspace:/private/tmp/claude-501/s/035365726350/scratchpad/state_a/workspace:owner:rw,test:/private/tmp/claude-501/s/035365726350/scratchpad/state_a/folders:global:rw"
"/private/tmp/claude-501/s/035365726350/scratchpad/rc/설치 본/HDAI-B0.1-macos-arm64/hdai" --state-dir /private/tmp/claude-501/s/035365726350/scratchpad/state_a start --foreground --no-open --ui-port 18780 --agtools-port 18781 --agcore-port 18782 --dta-port 18767
