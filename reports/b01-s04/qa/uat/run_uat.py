"""Launch the frozen Server UAT candidate in its own Linux VM."""
from contextlib import ExitStack
import json
import os
from pathlib import Path
import secrets
import shutil
import signal
import subprocess
import sys
import time

import httpx

BASE = Path(__file__).resolve().parent
SERVER = BASE / "server"
AUTH = BASE / "services/admin-auth"
STATE = BASE / "state"
PORT = 19443
ORIGIN = f"https://127.0.0.1:{PORT}"
ROUTE = "hd2ai-beta"
PYTHON = Path.home() / "s04-qa/HDAI-B0.1-linux-arm64/runtime/bin/python3.12"


def write_once(path, value):
    if not path.exists():
        path.write_text(value)
    return path.read_text()


def launch(stack, name, argv, cwd, config):
    with (STATE / f"{name}.log").open("ab") as log:
        process = subprocess.Popen(argv, cwd=cwd, env=config, stdout=log, stderr=log)

    def stop():
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(12)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()

    stack.callback(stop)
    return process


def nginx_config(proxy_secret, document_token):
    return f"""
pid {STATE}/nginx.pid;
error_log {STATE}/nginx.log warn;
events {{}}
http {{
    include /etc/nginx/mime.types;
    access_log off;
    client_body_temp_path {STATE}/client-body;
    proxy_temp_path {STATE}/proxy-body;
    fastcgi_temp_path {STATE}/fastcgi;
    uwsgi_temp_path {STATE}/uwsgi;
    scgi_temp_path {STATE}/scgi;
    server {{
        listen 127.0.0.1:{PORT} ssl;
        server_name 127.0.0.1;
        ssl_certificate {STATE}/tls.crt;
        ssl_certificate_key {STATE}/tls.key;
        client_max_body_size 21m;
        proxy_http_version 1.1;
        proxy_buffering off;
        proxy_read_timeout 310s;
        location = /_hd2lab_auth {{
            internal;
            proxy_pass http://unix:{STATE}/auth.sock:/auth/verify;
            proxy_pass_request_body off;
            proxy_set_header Content-Length "";
            proxy_set_header Host 127.0.0.1;
            proxy_set_header X-Original-Method $request_method;
            proxy_set_header X-Original-URI $request_uri;
            proxy_set_header X-Real-IP $remote_addr;
        }}
        location = /auth/verify {{ return 404; }}
        location ^~ /auth/ {{
            proxy_set_header Host 127.0.0.1;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_pass http://unix:{STATE}/auth.sock;
        }}
        location = /admin/hd2ai-beta {{ return 308 /admin/hd2ai-beta/; }}
        location /admin/hd2ai-beta/ {{
            auth_request /_hd2lab_auth;
            error_page 401 = @login;
            alias {SERVER}/frontend/;
            index index.html;
        }}
        location @login {{ return 302 /auth/login?next=/admin/hd2ai-beta/; }}
        location ^~ /admin/agcore/ {{
            auth_request /_hd2lab_auth;
            auth_request_set $subject $upstream_http_x_hd2lab_user;
            auth_request_set $role $upstream_http_x_hd2lab_role;
            proxy_set_header X-HD2Lab-User $subject;
            proxy_set_header X-HD2Lab-Role $role;
            proxy_set_header X-HD2Lab-Service hd2ai-beta;
            proxy_set_header X-HD2Lab-Tenant default_tenant;
            proxy_set_header X-HD2Lab-Admin-Services hd2ai-beta;
            proxy_set_header X-HD2Lab-Admin-Tenants default_tenant;
            proxy_set_header X-Trusted-Proxy-Secret {proxy_secret};
            proxy_set_header Authorization "";
            proxy_set_header Cookie "";
            proxy_set_header X-Service-Token "";
            proxy_pass http://127.0.0.1:19442/;
        }}
        location = /admin/hd2ai-beta/documents {{
            auth_request /_hd2lab_auth;
            auth_request_set $doc_subject $upstream_http_x_hd2lab_user;
            limit_except POST {{ deny all; }}
            proxy_set_header X-Owner-Id $doc_subject;
            proxy_set_header X-Tenant-Id default_tenant;
            proxy_set_header X-Access-Scope private;
            proxy_set_header X-Service-Token "";
            proxy_set_header Authorization "Bearer {document_token}";
            proxy_set_header Cookie "";
            proxy_pass http://127.0.0.1:19441/api/v1/documents;
        }}
        location ^~ /admin/hd2ai-beta/documents/ {{
            auth_request /_hd2lab_auth;
            auth_request_set $doc_subject $upstream_http_x_hd2lab_user;
            limit_except GET POST {{ deny all; }}
            proxy_set_header X-Owner-Id $doc_subject;
            proxy_set_header X-Tenant-Id default_tenant;
            proxy_set_header X-Access-Scope private;
            proxy_set_header X-Service-Token "";
            proxy_set_header Authorization "Bearer {document_token}";
            proxy_set_header Cookie "";
            proxy_pass http://127.0.0.1:19441/api/v1/documents/;
        }}
        location ^~ /admin/hd2ai-beta/api/v1/ {{
            auth_request /_hd2lab_auth;
            rewrite ^/admin/hd2ai-beta/api/v1/(.*)$ /admin/ai-gateway/api/hd2ai-beta/$1 break;
            proxy_set_header Authorization "";
            proxy_pass http://unix:{STATE}/gateway.sock;
        }}
        location ^~ /admin/ai-gateway/ {{
            auth_request /_hd2lab_auth;
            proxy_set_header Authorization "";
            proxy_pass http://unix:{STATE}/gateway.sock;
        }}
        location ~ ^/(theme-toggle\\.(?:css|js))$ {{ root {BASE}/HD2Lab; }}
        location = /favicon.svg {{ root {BASE}/HD2Lab; }}
        location / {{ return 404; }}
    }}
}}
"""


def main():
    os.umask(0o077)
    STATE.mkdir(exist_ok=True)
    status = STATE / "supervisor.pid"
    if status.exists():
        try:
            os.kill(int(status.read_text()), 0)
        except ProcessLookupError:
            pass
        else:
            raise SystemExit("UAT supervisor is already running")
    status.write_text(str(os.getpid()))
    for directory in ("gateway", "agcore", "agtools", "workspace-roots"):
        (STATE / directory).mkdir(exist_ok=True)
    config = {"PATH": "/usr/local/bin:/usr/bin:/bin:/usr/sbin", "HOME": str(Path.home()),
              "PYTHONDONTWRITEBYTECODE": "1"}
    proxy_secret = write_once(STATE / "proxy.key", secrets.token_urlsafe(36))
    document_token = write_once(STATE / "agtools.key", secrets.token_urlsafe(36))
    gateway_token = write_once(STATE / "gateway.key", secrets.token_urlsafe(36))
    password = write_once(STATE / "po-login.txt", secrets.token_urlsafe(28))
    auth_config = {**config, "ADMIN_DATABASE": str(STATE / "po-auth.sqlite3"), "ADMIN_ORIGIN": ORIGIN}
    init = "from admin_auth.store import Store;import os,sys;Store(os.environ['ADMIN_DATABASE']).set_password('hd2service',sys.stdin.read())"
    if not (STATE / "po-auth.sqlite3").exists():
        subprocess.run([sys.executable, "-c", init], input=password, text=True,
                       cwd=AUTH, env=auth_config, check=True)
    if not (STATE / "tls.crt").exists():
        subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes",
                        "-days", "30", "-subj", "/CN=127.0.0.1",
                        "-addext", "subjectAltName=IP:127.0.0.1",
                        "-keyout", str(STATE / "tls.key"), "-out", str(STATE / "tls.crt")],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    (STATE / "nginx.conf").write_text(nginx_config(proxy_secret, document_token))
    gw_cwd = SERVER / "components/gateway"
    gw_state = STATE / "gateway"
    policy = gw_state / "policy.json"
    if not policy.exists():
        seed = "from policy import DEFAULT;import json; DEFAULT['routes']['hd2ai-beta']['enabled']=False;print(json.dumps(DEFAULT))"
        policy.write_bytes(subprocess.check_output([str(PYTHON), "-c", seed], cwd=gw_cwd, env=config))
    (gw_state / "callers.json").write_text(json.dumps({ROUTE: gateway_token}))
    # The production factory accepts an auth transport. The UAT transport reaches the isolated
    # Admin Auth service and uses its configured Host. Session, role and CSRF checks stay in SSO.
    gateway_app = """
import httpx
import uvicorn
from gateway import create_app

class IsolatedAuthTransport(httpx.AsyncHTTPTransport):
    async def handle_async_request(self, request):
        request.url = request.url.copy_with(host="127.0.0.1")
        request.headers["host"] = "127.0.0.1"
        return await super().handle_async_request(request)

import os
uvicorn.run(create_app(auth_transport=IsolatedAuthTransport(uds=os.environ["UAT_AUTH_SOCKET"])),
            uds=os.environ["UAT_GATEWAY_SOCKET"], access_log=False)
"""
    gw_config = {**config, "GATEWAY_POLICY": str(policy), "GATEWAY_CALLERS": str(gw_state / "callers.json"),
                 "GATEWAY_NVIDIA_CONFIG": str(gw_state / "nvidia.json"),
                 "GATEWAY_AUTO_MODEL_CHECKS": "false",
                 "UAT_AUTH_SOCKET": str(STATE / "auth.sock"), "UAT_GATEWAY_SOCKET": str(STATE / "gateway.sock")}
    lan = gw_state / "ollama-url.txt"
    if lan.exists():
        gw_config["GATEWAY_OLLAMA_URL"] = lan.read_text().strip()
    core_cwd = SERVER / "components/agcore"
    core_state = STATE / "agcore"
    runtime = core_state / "runtime_config.json"
    if not runtime.exists():
        shutil.copyfile(core_cwd / "data/runtime_config.json", runtime)
    core_config = {**config, "AGCORE_ENV": "production", "AGCORE_STATE_DIR": str(core_state),
                   "AGCORE_GATEWAY_ROUTE": ROUTE, "AGCORE_GATEWAY_SOCKET": str(STATE / "gateway.sock"),
                   "AGCORE_GATEWAY_TOKEN": gateway_token, "AGCORE_TRUSTED_PROXY_SECRET": proxy_secret,
                   "AGCORE_CORS_ALLOW_ORIGINS": ORIGIN,
                   "AGCORE_RUNTIME_CONFIG_PATH": str(runtime),
                   "AGCORE_WORKSPACE_ENABLED": "true", "AGCORE_CANVAS_ENABLED": "true",
                   "AGCORE_CANVAS_TOOLS_ENABLED": "true",
                   "AGCORE_WORKSPACE_DB_PATH": str(core_state / "workspace/workspace.db"),
                   "AGCORE_WORKSPACE_STORAGE_ROOT": str(core_state / "workspace/storage"),
                   "AGCORE_TRAJECTORY_DB_PATH": str(core_state / "trajectory.db"),
                   "AGCORE_CANVAS_DATA_DIR": str(core_state / "canvas"),
                   "AGCORE_TOOL_POLICY_FILE": str(core_state / "tool-policy.json"),
                   "AGCORE_WORKSPACE_ALLOWED_ROOTS": str(STATE / "workspace-roots"),
                   "AGCORE_AGTOOLS_URL": "http://127.0.0.1:19441/api/v1",
                   "AGCORE_WORKSPACE_AGTOOLS_URL": "http://127.0.0.1:19441/api/v1",
                   "AGCORE_AGTOOLS_TOKEN": document_token, "AGCORE_WORKSPACE_AGTOOLS_TOKEN": document_token,
                   "AGCORE_TOOL_POLICY_SERVICE_BINDINGS": f"{ROUTE}=admin-full"}
    tools_config = {**config, "HD2_DATA_DIR": str(STATE / "agtools"), "APP_ENV": "production",
                    "DOCUMENT_SERVICE_TOKEN": document_token}

    def stop(signum, frame):
        raise SystemExit(0)

    signal.signal(signal.SIGTERM, stop)
    try:
        with ExitStack() as stack:
            children = [
                launch(stack, "auth", [sys.executable, "-m", "uvicorn", "admin_auth.app:create_app",
                    "--factory", "--uds", str(STATE / "auth.sock"), "--no-access-log"], AUTH, auth_config),
                launch(stack, "gateway", [str(PYTHON), "-c", gateway_app], gw_cwd, gw_config),
                launch(stack, "agtools", [str(PYTHON), "-m", "uvicorn", "app.main:app", "--host",
                    "127.0.0.1", "--port", "19441", "--no-access-log"], SERVER / "components/agtools", tools_config),
                launch(stack, "agcore", [str(PYTHON), "-m", "uvicorn", "app.main:app", "--host",
                    "127.0.0.1", "--port", "19442", "--no-access-log"], core_cwd, core_config),
                launch(stack, "proxy", ["/usr/sbin/nginx", "-c", str(STATE / "nginx.conf"),
                    "-p", str(STATE), "-g", "daemon off;"], BASE, config),
            ]
            mcp_launcher = BASE / "mcp-fixtures/http/launch.mjs"
            if mcp_launcher.exists():
                children.append(launch(stack, "mcpilot", ["/usr/local/bin/node", str(mcp_launcher)],
                                       mcp_launcher.parent, {**config, "MCP_UAT_ADMIN": (STATE / "mcp-admin.key").read_text()}))
            while all(child.poll() is None for child in children):
                time.sleep(0.5)
            raise SystemExit("A UAT service exited. See private state logs.")
    finally:
        status.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
