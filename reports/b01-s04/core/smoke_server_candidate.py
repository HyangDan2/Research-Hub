"""Local startup and fail-closed smoke for the assembled Server candidate."""
import argparse
import json
import os
import secrets
import shutil
import socket
import subprocess
import tempfile
import time
from contextlib import ExitStack
from pathlib import Path

import httpx


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def launch(stack, client, python, cwd, target, env, health):
    port = free_port()
    process = subprocess.Popen(
        [str(python), "-m", "uvicorn", target, "--factory" if target.endswith(":create_app") else "--no-access-log",
         "--host", "127.0.0.1", "--port", str(port)],
        cwd=cwd, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True,
    )

    def cleanup():
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
        process.stderr.close()

    stack.callback(cleanup)
    endpoint = f"http://127.0.0.1:{port}"
    deadline = time.monotonic() + 45
    last_status = None
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"{target} exited: {process.stderr.read()[-1800:]}")
        try:
            result = client.get(endpoint + health)
            last_status = result.status_code
            if result.status_code == 200:
                return endpoint
        except httpx.HTTPError:
            pass
        time.sleep(0.15)
    raise RuntimeError(f"{cwd.name} did not become ready (last HTTP status: {last_status})")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--python", required=True, type=Path)
    parser.add_argument("--gateway-python", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    components = args.candidate.resolve() / "components"
    clean_env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "PYTHONDONTWRITEBYTECODE": "1"}
    with tempfile.TemporaryDirectory(prefix="hdai-s04-server-") as temp, ExitStack() as stack:
        scratch = Path(temp)
        policy = scratch / "gateway-policy.json"
        callers = scratch / "gateway-callers.json"
        policy.write_text("{}\n")
        callers.write_text("{}\n")
        client = stack.enter_context(httpx.Client(timeout=2, trust_env=False))
        gateway = launch(stack, client, args.gateway_python.absolute(), components / "gateway",
                         "gateway:create_app", {**clean_env, "GATEWAY_POLICY": str(policy),
                                                "GATEWAY_CALLERS": str(callers),
                                                "GATEWAY_AUTO_MODEL_CHECKS": "false"}, "/health")
        agtools = launch(stack, client, args.python.absolute(), components / "agtools", "app.main:app",
                         {**clean_env, "HD2_DATA_DIR": str(scratch / "agtools")}, "/")
        state = scratch / "agcore"
        state.mkdir()
        config = state / "runtime_config.json"
        shutil.copyfile(components / "agcore/data/runtime_config.json", config)
        agcore = launch(stack, client, args.python.absolute(), components / "agcore", "app.main:app",
                        {**clean_env, "AGCORE_STATE_DIR": str(state), "AGCORE_GATEWAY_URL": gateway,
                         "AGCORE_GATEWAY_SOCKET": str(state / "not-mounted.sock"),
                         "AGCORE_AGTOOLS_URL": f"{agtools}/api/v1",
                         "AGCORE_WORKSPACE_AGTOOLS_URL": f"{agtools}/api/v1",
                         "AGCORE_RUNTIME_CONFIG_PATH": str(config),
                         "AGCORE_TRAJECTORY_DB_PATH": str(state / "trajectory.db"),
                         "AGCORE_WORKSPACE_DB_PATH": str(state / "workspace.db"),
                         "AGCORE_WORKSPACE_STORAGE_ROOT": str(state / "workspace"),
                         "AGCORE_CANVAS_DATA_DIR": str(state / "canvas"),
                         "AGCORE_TOOL_POLICY_FILE": str(state / "tool-policy.json"),
                         "AGCORE_TRUSTED_PROXY_SECRET": secrets.token_urlsafe(32),
                         "AGCORE_AGTOOLS_TOKEN": secrets.token_urlsafe(32),
                         "AGCORE_ENV": "production"}, "/api/v1/health")
        manifest = client.get(f"{agtools}/api/v1/tools/manifest")
        admission = client.post(f"{agcore}/api/v1/agent/runs", json={"message": "must fail closed"})
        checks = {"gateway_health": True, "agtools_dashboard": True, "agcore_health": True,
                  "agtools_unauthorized_manifest": manifest.status_code in (401, 403),
                  "agcore_unauthorized_run_refused": admission.status_code in (401, 403)}
        assert all(checks.values()), checks
    checks["local_services_stopped"] = True
    args.out.write_text(json.dumps({"profile": "local candidate smoke", "checks": checks,
                                   "provider_requests": 0}, indent=2) + "\n")


if __name__ == "__main__":
    main()
