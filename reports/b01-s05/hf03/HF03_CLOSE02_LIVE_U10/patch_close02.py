from pathlib import Path

SS = "/opt/hd2ai-beta-qa/runtime-staging/source-staging"
f = Path(SS + "/qa-code-close02/services/hd2ai-beta-qa/fixtures/run_upstreams.py")
s = f.read_text()
if "_close02_product_environment" not in s:
    old = '    state.mkdir(mode=0o700, exist_ok=True)\n    policy = source.parent / "tool-policy.json"'
    new = ('    state.mkdir(mode=0o700, exist_ok=True)\n'
           '    if gateway_mode and os.environ.get("CLOSE02_PRODUCT_LIMITS") == "1":\n'
           '        # CLOSE-02 (PO): measure the candidate under its own defaults - product tool policy (managed AGTools via\n'
           '        # AGCORE_AGTOOLS_URL), default runtime limits and the context budget taken from the route contract.\n'
           '        return _close02_product_environment(state, source, token, tools_token, tools_url)\n'
           '    policy = source.parent / "tool-policy.json"')
    assert old in s
    s = s.replace(old, new, 1)
    helper = '''def _close02_product_environment(state, source, token, tools_token, tools_url):
    env = core_environment(state, source, token, tools_token, tools_url, gateway_mode=False)
    env.pop("AGCORE_CONTEXT_BUDGET_TOKENS", None)
    env["AGCORE_TOOL_POLICY_FILE"] = str(state / "tool_policy.json")
    env["AGCORE_RUNTIME_CONFIG_PATH"] = str(state / "runtime_config.json")
    env["AGCORE_ANALYSIS_MAX_MODEL_CALLS"] = "8"
    env["AGCORE_ANALYSIS_MAX_SECONDS"] = "120"
    return env


'''
    s = s.replace("def core_environment(", helper + "def core_environment(", 1)
    if "\nimport os\n" not in s:
        s = s.replace("import json\n", "import json\nimport os\n", 1)
    f.write_text(s)

g = Path(SS + "/qa-code-close02/services/hd2ai-beta-qa/fixtures/real_gateway.py")
t = g.read_text()
t = t.replace("MAX_CONTEXT_TOKENS = 65_536  # CLOSE-02 testbench: route hd2ai-beta-qa rev 168 (PO-approved bound raise)",
              "MAX_CONTEXT_TOKENS = 262_144  # CLOSE-02 testbench: route hd2ai-beta-qa rev 169 (PO: 256k/16k)")
t = t.replace("MAX_OUTPUT_TOKENS = 8_192  # CLOSE-02 testbench (PO-approved bound raise)",
              "MAX_OUTPUT_TOKENS = 16_384  # CLOSE-02 testbench (PO: 256k/16k)")
t = t.replace("REQUEST_TIMEOUT_SECONDS = 15.0",
              "REQUEST_TIMEOUT_SECONDS = 300.0  # CLOSE-02: same as the QA bridge CALL_TIMEOUT (tool-calling turns)")
g.write_text(t)

b = Path(SS + "/qa-code-close02/services/hd2ai-beta-qa/deploy/qa-gateway/bridge.py")
w = Path(SS + "/qa-code-wo-int03/services/hd2ai-beta-qa/deploy/qa-gateway/bridge.py").read_text()
w = w.replace("MAX_CONTEXT_TOKENS = 65_536  # WO-INT-03 live UAT: agent requests carry tool schemas",
              "MAX_CONTEXT_TOKENS = 262_144  # CLOSE-02 (PO): route hd2ai-beta-qa 256k")
w = w.replace("MAX_OUTPUT_TOKENS = 8_192", "MAX_OUTPUT_TOKENS = 16_384  # CLOSE-02 (PO)", 1)
b.write_text(w)
print("patched")
