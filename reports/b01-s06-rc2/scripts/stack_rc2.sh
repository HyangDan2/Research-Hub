# RC2 package, unpacked, with a scripted model. PKG and HOMEDIR may be overridden.
S=/private/tmp/claude-501/s/035365726350/scratchpad; cd $S
PKG="${PKG:-$S/rc2/설치 본/HDAI-B0.1-macos-arm64}"; ST="$S/state_a"
[ -n "$KEEP" ] || { rm -rf $ST; mkdir -p $ST/folders; }; : > stub.log
venv-stack/bin/python -m uvicorn stub_model:app --host 127.0.0.1 --port 18790 --log-level warning &
P=$!; trap 'kill $P' EXIT
[ -n "$DEFAULT_ROOTS" ] || export AGCORE_WORKSPACE_ALLOWED_ROOTS="workspace:$ST/workspace:owner:rw,test:$ST/folders:global:rw,pkg:$S/rc2/설치 본:global:rw"
"$PKG/hdai" --state-dir $ST start --foreground --no-open --ui-port 18780 --agtools-port 18781 --agcore-port 18782 --dta-port 18767
