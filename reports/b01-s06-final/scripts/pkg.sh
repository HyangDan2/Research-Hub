# The packaged macOS candidate, unzipped, with a scripted model (Mock)
S=/private/tmp/claude-501/s/035365726350/scratchpad; F=$S/fin; ST=$F/state; P="$F/설치 본/HDAI-B0.1-macos-arm64"
if [ -z "$KEEP" ]; then rm -rf "$F/state"; mkdir -p "$F/state/folders" "$F/설치 본"; [ -d "$P" ] || unzip -q "$F/build/mac/HDAI-B0.1-macos-arm64.zip" -d "$F/설치 본"; fi
: > $S/stub.log
$S/venv-stack/bin/python -m uvicorn stub_model:app --app-dir $S --host 127.0.0.1 --port 18790 --log-level warning & M=$!; trap 'kill $M' EXIT
export AGCORE_WORKSPACE_ALLOWED_ROOTS="workspace:$ST/workspace:owner:rw,test:$ST/folders:global:rw,pkg:$F/설치 본:global:rw"
"$P/hdai" --state-dir $ST start --foreground --no-open --ui-port 18780 --agtools-port 18781 --agcore-port 18782 --dta-port 18767
