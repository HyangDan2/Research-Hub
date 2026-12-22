cd /private/tmp/claude-501/s/035365726350/scratchpad; rm -rf state_a; mkdir -p state_a; : > stub.log
/private/tmp/claude-501/s/035365726350/scratchpad/venv-stack/bin/python -m uvicorn stub_model:app --host 127.0.0.1 --port 18790 --log-level warning --reload --reload-include stub_model.py &
P=$!; trap 'kill $P' EXIT
/private/tmp/claude-501/s/035365726350/scratchpad/venv-stack/bin/python /private/tmp/claude-501/s/035365726350/scratchpad/run_stack.py /private/tmp/claude-501/s/035365726350/scratchpad/state_a
