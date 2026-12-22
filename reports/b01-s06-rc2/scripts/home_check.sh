# The UAT guide's folder layout under a temporary HOME, default Workspace roots, guide commands. Only the ports differ.
S=/private/tmp/claude-501/s/035365726350/scratchpad; cd $S; mode=$1
rm -rf home; mkdir -p home/S06-UAT; export HOME=$S/home; unset AGCORE_WORKSPACE_ALLOWED_ROOTS AGCORE_MCP_LOCAL_SAMPLE
(cd rc2/release && unzip -q HDAI-S06-RC2-macos-arm64.zip -d ~/HDAI-S06-RC2); xattr -dr com.apple.quarantine ~/HDAI-S06-RC2
cd ~/HDAI-S06-RC2/HDAI-B0.1-macos-arm64
[ "$mode" = formal ] && rm app/uat-profile.json
(cd $S && : > stub.log && exec venv-stack/bin/python -m uvicorn stub_model:app --host 127.0.0.1 --port 18790 --log-level warning) & P=$!
P2="--ui-port 18780 --agtools-port 18781 --agcore-port 18782 --dta-port 18767"
./hdai --state-dir ~/HDAI-S06-state start --no-open $P2; ./hdai --state-dir ~/HDAI-S06-state status | head -12
cd $S; HOME=$OLDHOME venv-stack/bin/python reg.py
echo "== mode: $mode"; HOME=$OLDHOME venv-stack/bin/python home_run.py
echo "== MCP tools offered to the model:"; tail -1 stub.log | venv-stack/bin/python -c "import json,sys; print([t for t in json.loads(sys.stdin.read())['tools'] if t.startswith('mcp')])"
cd ~/HDAI-S06-RC2/HDAI-B0.1-macos-arm64; ./hdai --state-dir ~/HDAI-S06-state stop; kill $P
