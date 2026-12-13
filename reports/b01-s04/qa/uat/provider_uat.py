"""Store only operator-supplied provider configuration. No network calls."""
from getpass import getpass
import json
import os
from pathlib import Path
import sys

state = Path(__file__).resolve().parent / "state/gateway"
os.umask(0o077)
if len(sys.argv) != 2 or sys.argv[1] not in ("nvidia", "lan"):
    raise SystemExit("Usage: provider_uat.py nvidia|lan")
if sys.argv[1] == "nvidia":
    model = input("Approved NVIDIA model ID: ").strip()
    key = getpass("Candidate NVIDIA API key: ").strip()
    if not model or not key:
        raise SystemExit("Model ID and candidate key are required.")
    target = state / "nvidia.json"
    payload = json.dumps({"base_url": "https://integrate.api.nvidia.com/v1", "model": model, "api_key": key})
else:
    from engine import local_endpoint
    url = input("Approved LAN Ollama origin (port 11434): ").strip()
    local_endpoint(url)
    target = state / "ollama-url.txt"
    payload = url
temporary = target.with_suffix(".tmp")
temporary.write_text(payload)
temporary.chmod(0o600)
temporary.replace(target)
print("Saved to isolated Gateway state. Restart UAT Server, select the model, and check the existing Ledger before enabling the route.")
