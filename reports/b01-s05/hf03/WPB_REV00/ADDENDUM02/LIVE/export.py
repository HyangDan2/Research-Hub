"""Export read-only runtime and dispatch evidence; never submit a model request."""
import json
import re
import sqlite3
import sys
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path("/var/tmp/wpb-live-add02-7d30875")
DATA = Path("/var/lib/hd2ai-beta-qa/upstreams-wpb-resume02-7d30875/agcore-data")
descriptor = json.loads(Path("/run/hd2ai-beta-qa-upstreams/upstreams.json").read_text())

def mask(value):
    if isinstance(value, dict):
        return {
            key: ("[REDACTED]" if isinstance(item, str)
                  and key.lower() in {"authorization", "cookie", "credential", "password", "secret", "api_key", "csrf", "service_token"}
                  else mask(item))
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [mask(item) for item in value]
    if isinstance(value, str):
        for key in ("agcore_token", "agtools_token", "agcore_url", "agtools_url"):
            if descriptor.get(key):
                value = value.replace(descriptor[key], "[REDACTED]")
        value = re.sub(r"(?:/var/lib/hd2ai-beta-qa|/run/hd2ai-beta-qa-upstreams|/opt/hd2ai-beta-qa|/var/tmp/wpb-live-add02-7d30875)[^\s\"'<>]*",
                       "[QA_PATH]", value)
        value = re.sub(r"(?i)\bBearer\s+[A-Za-z0-9._~-]+|\b(?:sk|pk|rk)-[A-Za-z0-9_-]{12,}", "[REDACTED]", value)
    return value

def runtime_export(paths):
    results = {}
    with sqlite3.connect(f"file:{DATA / 'trajectory.db'}?mode=ro", uri=True) as conn:
        for path in paths:
            source = json.loads(path.read_text())
            rid = source["run_id"]
            events = [json.loads(row[0]) for row in conn.execute(
                "select payload_json from trajectory_events where run_id = ? order by seq", (rid,)
            )]
            request = Request(descriptor["agcore_url"] + f"/agent/runs/{rid}/events?conversation_id={source['_conversation_id']}",
                              headers={"X-Service-Token": descriptor["agcore_token"], "X-HD2Lab-Service": "hd2ai-beta"})
            frames = []
            transport_error = None
            try:
                with urlopen(request, timeout=10) as response:
                    event = None
                    for raw in response:
                        line = raw.decode("utf-8").rstrip("\r\n")
                        if line.startswith("event: "):
                            event = line[7:]
                        elif line.startswith("data: "):
                            frames.append({"event": event, "data": json.loads(line[6:])})
            except OSError as error:
                transport_error = {"class": type(error).__name__, "http_status": getattr(error, "code", None)}
            results[rid] = {"cohort": path.parent.name, "file": path.name, "sse": frames, "sse_read_error": transport_error, "trajectory": events}
    return results

bridge_path = "/var/lib/hd2ai-beta-qa-gateway-bridge/admission.sqlite3"
with sqlite3.connect(f"file:{bridge_path}?mode=ro", uri=True) as conn:
    conn.row_factory = sqlite3.Row
    dispatch = [dict(row) for row in conn.execute(
        "select started, wait_ms, input_estimate, prompt, completion from provider_dispatch where (started between ? and ?) or (started between ? and ?) order by started",
        tuple(map(float, sys.argv[1:5]))
    )]
    m = conn.execute("select holder, expires from slot where id=1").fetchone()
slot = {"has_holder": m["holder"] is not None, "expires_epoch": m["expires"]}
paths = [p for p in sorted(ROOT.glob("run-*/*.json")) if re.fullmatch("[BH][0-9]+(?:[-A-Za-z]+)?_[a-z0-9_]+[.]json", p.name) and not p.name.endswith("_trajectory.json")]
print(json.dumps(mask({"runtime": runtime_export(paths), "dispatch": dispatch, "slot": slot}), ensure_ascii=False, indent=2))
