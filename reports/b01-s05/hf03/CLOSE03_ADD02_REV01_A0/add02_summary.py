import json, sys
from pathlib import Path
H = Path(__file__).parent
out = {"basis": "Mock LLM (stub DTA) / deterministic stack — not a live provider result; engineering self-audit",
       "agcore": "3708d13", "agtools": "50a0225", "corpus": "WS-L 3,038 files (same harness as ADD01)"}
for name in ("add02_final20", "add02_u04"):
    p = H / name / "phase0_result.json"
    if not p.exists():
        out[name] = "NOT AVAILABLE"; continue
    d = json.loads(p.read_text())
    rss = [s["rss_kib"] for s in d.get("proc_samples", [])]
    keep = {k: v for k, v in d.items() if k not in ("proc_samples", "authoring", "workspaces")}
    keep["rss_peak_mib"] = round(max(rss) / 1024, 1) if rss else None
    keep["cpu_s_total"] = d["proc_samples"][-1]["cpu_s"] if d.get("proc_samples") else None
    out[name] = keep
print(json.dumps(out, ensure_ascii=False, indent=1))
