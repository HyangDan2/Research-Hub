"""Prepare and control the two frozen MCPilot fixtures inside the UAT VM."""
import argparse
import json
import os
from pathlib import Path
import secrets
import shlex
import shutil

import httpx

ROOT = Path(__file__).resolve().parent
STATE = ROOT / "state"
FIXTURES = ROOT / "mcp-fixtures"
PORT = 19444
NODE = "/usr/local/bin/node"
ROUTE = "/admin/agcore/api/v1/agent/workflows/mcp/servers"
BASE = "https://127.0.0.1:19443"


def prepare():
    from verify_reference import staged_catalogue

    source = Path.home() / "s04-qa/frozen"
    for transport in ("http", "stdio"):
        folder = FIXTURES / transport
        folder.mkdir(parents=True, exist_ok=True)
        if (folder / "launch.mjs").exists():
            continue
        if transport == "http":
            copy, _ = staged_catalogue(source, folder)
        else:
            copy = folder / "reference"
            shutil.copytree(source, copy)
        cfg = json.loads((copy / "composition.json").read_text())
        cfg["transport"] = {"kind": transport}
        cfg["modules"] = [item for item in cfg["modules"] if item["moduleId"] != "external-reference"]
        if transport == "http":
            cfg["transport"]["httpPort"] = PORT
            cfg["security"].update(managementEnabled=True, adminAuthRef="MCP_UAT_ADMIN")
            if not (STATE / "mcp-admin.key").exists():
                (STATE / "mcp-admin.key").write_text(secrets.token_urlsafe(36))
        path = folder / "composition.json"
        path.write_text(json.dumps(cfg))
        (folder / "launch.mjs").write_text(
            "process.env.MCPILOT_COMPOSITION = " + json.dumps(str(path)) + ";\n"
            "process.env.MCPILOT_LOG_LEVEL = 'silent';\n"
            "await import(" + json.dumps((copy / "dist/main.mjs").as_uri()) + ");\n"
        )


def register(remove):
    common = {"allowed_tools": ["calculator_add", "reference_echo"],
              "tool_policies": {"calculator_add": "read_only", "reference_echo": "read_only"},
              "policy_mode": "strict", "timeout_seconds": 10, "max_retries": 0}
    stdio = FIXTURES / "stdio"
    records = [
        {**common, "server_id": "uat_stdio", "transport": "stdio", "command_allowlist": ["node"],
         "working_dir": str(stdio),
         "command_or_url": shlex.join([NODE, "--disable-wasm-trap-handler", str(stdio / "launch.mjs")])},
        {**common, "server_id": "uat_http", "transport": "streamable_http", "allow_private_network": True,
         "allowed_hosts": ["127.0.0.1"], "command_or_url": f"http://127.0.0.1:{PORT}/mcp"},
    ]
    with httpx.Client(base_url=BASE, verify=str(STATE / "tls.crt"), trust_env=False,
                      headers={"Origin": BASE}, timeout=30) as client:
        challenge = client.get("/auth/session").json()["csrf"]
        client.post("/auth/login", headers={"X-CSRF-Token": challenge},
                    json={"username": "hd2service", "password": (STATE / "po-login.txt").read_text(),
                          "next": "/admin/hd2ai-beta/"}).raise_for_status()
        csrf = client.get("/auth/session").json()["csrf"]
        for record in records:
            if remove:
                result = client.delete(f"{ROUTE}/{record['server_id']}", headers={"X-CSRF-Token": csrf})
                if result.status_code != 404:
                    result.raise_for_status()
            else:
                result = client.post(ROUTE, headers={"X-CSRF-Token": csrf}, json=record)
                if result.status_code == 409:
                    print(record["server_id"], "already registered")
                    continue
                result.raise_for_status()
                report = result.json()
                if result.status_code != 201 or not report.get("registered_tools"):
                    raise RuntimeError(f"{record['server_id']} could not discover tools: {report.get('error')}")
                print(record["server_id"], ", ".join(report["registered_tools"]))
        client.post("/auth/logout", headers={"X-CSRF-Token": csrf}, json={}).raise_for_status()


def module(operation, module_id):
    token = (STATE / "mcp-admin.key").read_text()
    with httpx.Client(base_url=f"http://127.0.0.1:{PORT}", trust_env=False,
                      headers={"Authorization": f"Bearer {token}"}) as client:
        payload = {}
        if operation == "attach":
            catalogue = client.get("/api/modules/catalog")
            catalogue.raise_for_status()
            entry = next(item for item in catalogue.json()["modules"] if item["moduleId"] == module_id)
            payload = {"version": entry["version"], "artifactSha256": entry["artifactSha256"],
                       "configuration": {}}
        result = client.post(f"/api/modules/{module_id}/{operation}", json=payload)
        result.raise_for_status()
        print(module_id, operation, result.status_code)


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["prepare", "register", "disconnect", "attach", "detach"])
    parser.add_argument("module", nargs="?", default="external-reference",
                        choices=["external-reference", "hf02-schema-fixture"])
    args = parser.parse_args()
    if args.action == "prepare":
        prepare()
    elif args.action in {"register", "disconnect"}:
        register(args.action == "disconnect")
    else:
        module(args.action, args.module)
