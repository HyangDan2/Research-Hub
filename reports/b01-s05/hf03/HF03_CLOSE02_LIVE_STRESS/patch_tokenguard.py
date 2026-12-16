"""CLOSE-02 TG: count the QA input guard in estimated tokens (UTF-8 bytes / 3, rounded up — AGCore's own estimator)
instead of bytes. Applies to a NEW code copy only. Usage: python3 patch_tokenguard.py <qa-code-dir>"""
import sys
from pathlib import Path

root = Path(sys.argv[1]) / "services" / "hd2ai-beta-qa"

fx = root / "fixtures" / "real_gateway.py"
s = fx.read_text()
old = '''            if len(request.content) > self.max_input_wire_bytes:
                raise RuntimeError("QA Gateway input context overflow")'''
new = '''            # CLOSE-02 TG: estimated tokens (UTF-8 bytes / 3, rounded up), the AGCore runtime estimator. Counting one
            # byte as one token blocked Hangul conversations ~3x below the route's real token limit.
            if -(-len(request.content) // 3) > self.max_input_wire_bytes:
                raise RuntimeError("QA Gateway input context overflow")'''
assert s.count(old) == 1, "fixture guard not found"
fx.write_text(s.replace(old, new))

br = root / "deploy" / "qa-gateway" / "bridge.py"
s = br.read_text()
old = '''        if len(body) > MAX_CONTEXT_TOKENS - max_tokens - PROMPT_HEADROOM:'''
new = '''        # CLOSE-02 TG: estimated tokens (UTF-8 bytes / 3, rounded up), not bytes.
        if -(-len(body) // 3) > MAX_CONTEXT_TOKENS - max_tokens - PROMPT_HEADROOM:'''
assert s.count(old) == 1, "bridge guard not found"
br.write_text(s.replace(old, new))
print("patched", fx, br)
