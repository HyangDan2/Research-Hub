"""Exercise HF02 with the frozen MCPilot multi.tgz and an independent official SDK client."""
import argparse
import hashlib
import asyncio
import json
import os
import platform
from pathlib import Path
import secrets
import shlex
import shutil
import socket
import sys
import tempfile

import httpx

from app.workflow.mcp import CredentialStore, MCPClientManager, MCPServerConfig, MCPToolDenied, default_client_factory
from app.workflow.omni_tools import OmniToolError, OmniToolRuntime
from app.core.auth import ExecutionScope
from app.runtime.runner import AgentRunner, AgentRunSession
from app.runtime.state import AgentState
from app.workflow.registry import UnifiedToolRegistry, register_native_builtins
from app.workflow.safety import ExecutionContext


async def until(predicate):
    async with asyncio.timeout(10):
        while not predicate():
            await asyncio.sleep(0.04)


def staged_catalogue(frozen, scratch):
    """Install a QA-only alternate schema through the frozen module manifest."""
    target = scratch / "reference"
    shutil.copytree(frozen, target)
    assets = target / "dist/platform-assets"
    catalogue_file = assets / "catalog.json"
    catalogue = json.loads(catalogue_file.read_text())
    base = next(item for item in catalogue["entries"] if item["moduleId"] == "external-reference")
    module_id = "hf02-schema-fixture"
    tree_name = f"modules/{module_id}"
    tree = assets / tree_name
    shutil.copytree(assets / base["tree"], tree)
    module = tree / "index.mjs"
    module.write_text(module.read_text().replace('id: "external-reference"', f'id: "{module_id}"')
                      .replace('maxLength: 512', 'maxLength: 128')
                      .replace('properties: { message: { type: "string" } },',
                               'properties: { message: { type: "string", minLength: 1 } },'))
    index = [{"path": path.name, "bytes": path.stat().st_size, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
             for path in sorted(tree.iterdir())]
    digest = hashlib.sha256(json.dumps(index, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    manifest = json.loads((assets / base["manifest"]).read_text())
    manifest.update(moduleId=module_id, artifact={"id": module_id, "format": "indexed-directory", "sha256": digest})
    manifest_name = f"modules/{module_id}.json"
    manifest_path = assets / manifest_name
    manifest_path.write_text(json.dumps(manifest) + "\n")
    catalogue["entries"].append({
        "moduleId": module_id, "version": manifest["version"], "artifactSha256": digest,
        "manifest": manifest_name, "manifestSha256": hashlib.sha256(manifest_path.read_bytes()).hexdigest(),
        "tree": tree_name, "capabilities": base["capabilities"],
    })
    catalogue_file.write_text(json.dumps(catalogue) + "\n")
    return target, module_id


async def exercise(frozen, sdk, scratch, fixture_unsandboxed, node_inline_wasm_bounds=False):
    frozen, variant_id = staged_catalogue(frozen, scratch)
    node = Path(shutil.which("node")).resolve()
    # Inline Wasm bounds checks avoid V8's large virtual reservation under RLIMIT_AS.
    node_options = ("--disable-wasm-trap-handler",) if node_inline_wasm_bounds else ()
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    root = f"http://127.0.0.1:{port}"
    data_token, admin_token = secrets.token_hex(32), secrets.token_hex(32)
    composition = json.loads((frozen / "composition.json").read_text())
    composition["transport"]["httpPort"] = port
    composition["security"].update(managementEnabled=True, adminAuthRef="MCPILOT_ADMIN_TOKEN",
                                   dataAuthRef="MCPILOT_AUTH_TOKEN")
    composition["modules"] = [module for module in composition["modules"] if module["moduleId"] != "external-reference"]
    composition_path = scratch / "composition.json"
    composition_path.write_text(json.dumps(composition))
    # Confine ephemeral reference-server credentials to this QA launcher. The AGCore
    # environment allowlist keeps its existing behavior.
    launcher = scratch / "reference.mjs"
    env = {"MCPILOT_AUTH_TOKEN": data_token, "MCPILOT_ADMIN_TOKEN": admin_token,
           "MCPILOT_COMPOSITION": str(composition_path), "MCPILOT_LOG_LEVEL": "silent"}
    launcher.write_text("Object.assign(process.env, " + json.dumps(env) + ");\n"
                        "await import(" + json.dumps((frozen / "dist/main.mjs").as_uri()) + ");\n")
    os.chmod(launcher, 0o600)
    registry = UnifiedToolRegistry()
    register_native_builtins(registry)
    credentials = CredentialStore()
    credentials.put("fixture-data", data_token)
    clients = {}

    def factory(config, secret):
        client = default_client_factory(config, secret)
        if config.transport == "stdio" and fixture_unsandboxed:
            from app.workflow.isolation import SandboxCapability

            client._sandbox = SandboxCapability(platform.system(), detail="isolated QA fixture")
        clients[config.server_id] = client
        return client

    manager = MCPClientManager(registry, credentials=credentials, client_factory=factory)
    scope = ExecutionContext(tenant_id="qa", owner_id="fixture", service_id="qa")
    shared = dict(tenant_id="qa", owner_id="fixture", service_id="qa",
                  allowed_tools=("calculator_add", "reference_echo"), policy_mode="strict",
                  tool_policies={"calculator_add": "read_only", "reference_echo": "read_only"},
                  timeout_seconds=6, max_retries=0)
    manager.register_server(MCPServerConfig(
        server_id="stdio", transport="stdio", command_or_url=shlex.join((str(node), *node_options, str(launcher))),
        command_allowlist=(node.name,), trusted_bin_dirs=(str(node.parent),), script_roots=(str(scratch),),
        working_dir=str(scratch), allow_unsandboxed_stdio=fixture_unsandboxed,
        sandbox_allow_network=True, **shared,
    ))
    manager.register_server(MCPServerConfig(
        server_id="http", command_or_url=f"{root}/mcp", allowed_hosts=("127.0.0.1",), allow_private_network=True,
        credential_ref="fixture-data", **shared,
    ))
    runtime = OmniToolRuntime(registry=registry, mcp=manager, context=scope, progressive_discovery=True)
    async with httpx.AsyncClient(trust_env=False, headers={"Authorization": f"Bearer {admin_token}"}) as control:
        try:
            try:
                await manager.ensure_tools("stdio")
            except Exception as exc:
                diagnostic = "\n".join(clients["stdio"].stderr_tail)
                diagnostic = diagnostic.replace(admin_token, "[redacted]").replace(data_token, "[redacted]")
                raise RuntimeError(diagnostic[-1500:]) from exc
            async with asyncio.timeout(8):
                while True:
                    try:
                        catalog = await control.get(f"{root}/api/modules/catalog")
                        catalog.raise_for_status()
                        break
                    except httpx.ConnectError:
                        await asyncio.sleep(.04)
            await manager.ensure_tools("http")
            before = runtime.tool_names()
            assert all(f"mcp.{server}.calculator_add" in before for server in clients)
            assert not any(name.endswith("reference_echo") for name in before)
            try:
                await manager.call_tool("stdio", "calculator_multiply", {"a": 2, "b": 3}, context=scope)
            except MCPToolDenied as exc:
                assert exc.code == "mcp_tool_not_allowlisted"
            else:
                raise AssertionError("an MCP tool outside the allowlist dispatched")
            original_pid = clients["stdio"].pid
            original_session = clients["http"].session_id
            assert original_session
            received = {server: 0 for server in clients}

            def count_notifications(server, callback):
                def on_list_changed():
                    received[server] += 1
                    callback()
                return on_list_changed

            for server, client in clients.items():
                callback = client.session.on_list_changed
                assert callback is not None
                client.session.on_list_changed = count_notifications(server, callback)
            tool_name = "mcp.stdio.calculator_add"
            inputs = runtime.discover_catalog({"name": tool_name})
            assert inputs["output_schema"] is not None
            assert (await runtime.execute(tool_name, {"a": 2, "b": 3}))["mcp_result"]["structuredContent"]
            item = next(item for item in catalog.json()["modules"] if item["moduleId"] == "external-reference")
            pin = {key: item[key] for key in ("version", "artifactSha256")}
            (await control.post(f"{root}/api/modules/external-reference/attach", json={**pin, "configuration": {}})).raise_for_status()
            await until(lambda: all(manager.catalogue_current(server) and registry.get(f"mcp.{server}.reference_echo")
                                   for server in clients))
            assert all(count > 0 for count in received.values())
            attached = runtime.tool_names()
            proof = {}
            for server in clients:
                name = f"mcp.{server}.reference_echo"
                tool = runtime.discover_catalog({"name": name})
                result = await runtime.execute(name, {"message": "HF02 fixture"})
                assert result["mcp_result"]["structuredContent"] == {"message": "Reference: HF02 fixture"}
                proof[server] = {"protocol": clients[server].session.protocol_version, "inputSchema": tool["parameters"],
                                 "outputSchema": tool["output_schema"], "wire": result["mcp_result"]}
            if sdk:
                # Inside the SDK checkout, modular imports resolve from the frozen lock's node_modules.
                sdk_probe = """
import {Client} from '@modelcontextprotocol/sdk/client/index.js';
import {StreamableHTTPClientTransport} from '@modelcontextprotocol/sdk/client/streamableHttp.js';
const client = new Client({name:'hf02-independent', version:'1.0.0'});
try {
  await client.connect(new StreamableHTTPClientTransport(new URL(process.env.QA_URL), {
    requestInit:{headers:{authorization:'Bearer '+process.env.QA_DATA}}
  }));
  const tool = (await client.listTools()).tools.find(tool => tool.name === 'reference_echo');
  const result = await client.callTool({name:'reference_echo', arguments:{message:'HF02 fixture'}});
  console.log(JSON.stringify({inputSchema:tool.inputSchema, outputSchema:tool.outputSchema, structured:result.structuredContent}));
} finally { await client.close(); }
"""
                child = await asyncio.create_subprocess_exec(str(node), "--input-type=module", "-e", sdk_probe, cwd=sdk,
                    env={"PATH":os.defpath, "QA_URL":root + "/mcp", "QA_DATA":data_token}, stdout=asyncio.subprocess.PIPE)
                stdout, _ = await child.communicate()
                assert child.returncode == 0
                independent = json.loads(stdout)
                assert independent["inputSchema"] == proof["http"]["inputSchema"]
                assert independent["outputSchema"] == proof["http"]["outputSchema"]
                assert independent["structured"] == proof["http"]["wire"]["structuredContent"]
            approval_tool = "mcp.http.reference_echo"
            paused_runtime = OmniToolRuntime(registry=registry, mcp=manager, context=scope,
                                            execution_id="hf02-approved-fixture",
                                            approval_required_tools=(approval_tool,))
            try:
                await paused_runtime.execute(approval_tool, {"message": "old approval"})
            except OmniToolError as exc:
                assert exc.code == "approval_required"
            else:
                raise AssertionError("approval-required tool dispatched")
            paused = paused_runtime.pending_approval
            runner = AgentRunner()
            session = AgentRunSession(AgentState(run_id=paused.run_id, tenant_id="qa", owner_id="fixture",
                                                service_id="qa", status="awaiting_approval",
                                                shared_runtime=paused_runtime))
            session.approval_tool_contract = paused.tool_contract
            runner.sessions[paused.run_id] = session
            (await control.post(f"{root}/api/modules/external-reference/detach", json={})).raise_for_status()
            await until(lambda: all(manager.catalogue_current(server) and not registry.get(f"mcp.{server}.reference_echo")
                                   for server in clients))
            detached = runtime.tool_names()
            previous = {server: proof[server]["outputSchema"] for server in clients}
            variant = next(record for record in catalog.json()["modules"] if record["moduleId"] == variant_id)
            variant_pin = {key: variant[key] for key in ("version", "artifactSha256")}
            (await control.post(f"{root}/api/modules/{variant_id}/attach",
                                json={**variant_pin, "configuration": {}})).raise_for_status()
            await until(lambda: all(manager.catalogue_current(server) and registry.get(f"mcp.{server}.reference_echo")
                                   for server in clients))
            for server in clients:
                name = f"mcp.{server}.reference_echo"
                try:
                    await runtime.execute(name, {"message": "old schema"})
                except OmniToolError as exc:
                    assert exc.code == "capability_contract_stale"
                else:
                    raise AssertionError("an already loaded schema survived the change")
                changed = runtime.discover_catalog({"name": name})
                assert changed["parameters"]["properties"]["message"]["maxLength"] == 128
                assert changed["output_schema"] != previous[server]
                assert (await runtime.execute(name, {"message": "new schema"}))["mcp_result"]["structuredContent"]
                proof[server]["updatedInputSchema"] = changed["parameters"]
                proof[server]["updatedOutputSchema"] = changed["output_schema"]
            try:
                await runner.resume_run(paused.run_id, approval_tokens={}, expected_approval_id=paused.approval_id,
                                        caller_scope=ExecutionScope("qa", "fixture", "qa", "user", True, "dev_local"))
            except ValueError as exc:
                assert str(exc) == "contract_revision_changed"
            else:
                raise AssertionError("a stale MCP approval was accepted")
            assert not paused_runtime.dispatched_calls
            (await control.post(f"{root}/api/modules/{variant_id}/detach", json={})).raise_for_status()
            await until(lambda: all(manager.catalogue_current(server) and not registry.get(f"mcp.{server}.reference_echo")
                                   for server in clients))
            for server in clients:
                try:
                    await manager.call_tool(server, "reference_echo", {"message": "blocked"}, context=scope)
                except MCPToolDenied as exc:
                    assert exc.code == "mcp_tool_not_discovered"
                else:
                    raise AssertionError("detached MCP tool ran")
                name = f"mcp.{server}.calculator_add"
                runtime.discover_catalog({"name": name})
                assert (await runtime.execute(name, {"a": 4, "b": 2}))["mcp_result"]["structuredContent"]
            assert clients["stdio"].pid == original_pid and clients["http"].session_id == original_session
            assert not manager.servers(ExecutionContext(tenant_id="other", owner_id="fixture", service_id="qa"))
            assert all(result["protocol"] == "2025-11-25" for result in proof.values())
            await manager.close("http")
            assert clients["http"].session_id is None
            http_health = await manager.health_check("http")
            assert not http_health.healthy and http_health.detail == "closed"
            await manager.close("stdio")
            stdio_health = await manager.health_check("stdio")
            assert not stdio_health.healthy and stdio_health.detail == "closed"
            assert clients["stdio"].pid is None and not clients["stdio"].running
            assert clients["stdio"].returncode is not None
            try:
                _, writer = await asyncio.wait_for(asyncio.open_connection("127.0.0.1", port), timeout=2)
            except ConnectionRefusedError:
                pass
            else:
                writer.close()
                await writer.wait_closed()
                raise AssertionError("the fixture HTTP listener survived stdio teardown")
            assert not any(name.startswith(("mcp.stdio.", "mcp.http.")) for name in runtime.tool_names())
            return {"transports": proof, "before": before, "attach": attached, "detach": detached,
                    "list_changed_notifications_observed": received,
                    "disconnect": {"http_session_cleared": True, "stdio_process_stopped": True,
                                   "catalogue_hidden": True, "loopback_listener_closed": True},
                    "notification_refresh": True, "schema_update": True, "stale_loaded_schema_blocked": True,
                    "stale_approval_blocked": True, "stdio_process_preserved": True, "http_session_preserved": True,
                    "removed_call_blocked": True, "allowlist_call_blocked": True,
                    "cross_tenant_hidden": True, "official_sdk": bool(sdk),
                    "stdio_sandbox_applied": clients["stdio"].applied_sandbox,
                    "node_inline_wasm_bounds": node_inline_wasm_bounds}
        finally:
            await manager.close_all()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("frozen", type=Path, help="extracted MCPilot release multi.tgz")
    parser.add_argument("--sdk", type=Path, help="frozen source checkout with npm ci complete")
    parser.add_argument("--legacy-fixture", type=Path, help="AGCore tests/fixtures/mcp_stdio_server.py")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--fixture-unsandboxed", action="store_true", help="opt in on the isolated QA host")
    parser.add_argument("--node-inline-wasm-bounds", action="store_true",
                        help="use inline Wasm bounds checks with a constrained Node address space")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="mcp-hf02-") as path:
        scratch = Path(path).resolve()
        result = asyncio.run(exercise(args.frozen.resolve(), args.sdk, scratch, args.fixture_unsandboxed,
                                      node_inline_wasm_bounds=args.node_inline_wasm_bounds))
        if args.legacy_fixture:
            result["legacy_server"] = asyncio.run(legacy(args.legacy_fixture, scratch, args.fixture_unsandboxed))
    args.out.write_text(json.dumps(result, indent=2) + "\n")


async def legacy(fixture, scratch, fixture_unsandboxed):
    from app.workflow.isolation import SandboxCapability
    from app.workflow.transport import StdioMCPClient

    launcher = scratch / "legacy.py"
    shutil.copyfile(fixture, launcher)
    python = Path(sys.executable).resolve()
    client = StdioMCPClient(
        shlex.join((str(python), str(launcher))), cwd=str(scratch), script_roots=(str(scratch),),
        trusted_bin_dirs=(str(python.parent),), command_allowlist=(python.name,),
        sandbox=SandboxCapability(platform.system(), detail="isolated QA fixture") if fixture_unsandboxed else None,
        allow_unsandboxed_stdio=fixture_unsandboxed,
    )
    try:
        await client.initialize()
        assert not client.session.tool_notifications
        assert any(tool["name"] == "echo" for tool in await client.list_tools())
        assert await client.call_tool("echo", {"text": "legacy-fixture"}) == {"echo": "legacy-fixture"}
        return {"listChanged": False, "echo": "PASS"}
    finally:
        await client.close()


if __name__ == "__main__":
    main()
