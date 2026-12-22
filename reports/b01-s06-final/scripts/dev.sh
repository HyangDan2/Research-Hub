# Development stack on the candidate worktrees with a scripted model (Mock). RC=1 runs the untouched RC2 package instead.
S=/private/tmp/claude-501/s/035365726350/scratchpad; F=/private/tmp/claude-501/s/035365726350/scratchpad/fin; ST=${ST:-$F/state}
[ -n "$KEEP" ] || { rm -rf "$F/state"; mkdir -p "$F/state/folders"; }
: > $S/stub.log
$S/venv-stack/bin/python -m uvicorn stub_model:app --app-dir $S --host 127.0.0.1 --port 18790 --log-level warning & P=$!; trap 'kill $P' EXIT
export AGCORE_WORKSPACE_ALLOWED_ROOTS="workspace:$ST/workspace:owner:rw,test:$ST/folders:global:rw" PYTHONDONTWRITEBYTECODE=1
if [ -n "$RC" ]; then "$S/rc2/설치 본/HDAI-B0.1-macos-arm64/hdai" --state-dir $ST start --foreground --no-open --ui-port 18780 --agtools-port 18781 --agcore-port 18782 --dta-port 18767
else rsync -a --delete --exclude __pycache__ /Volumes/Storage/CLDWS/wt-s06-hdai/hdai/ $F/dev/app/hdai/; cd $F/dev/app; PYTHONPATH=$F/dev/app $F/dev/runtime/bin/python3.12 -P -m hdai.cli --state-dir $ST start --foreground --no-open --ui-port 18780 --agtools-port 18781 --agcore-port 18782 --dta-port 18767; fi
