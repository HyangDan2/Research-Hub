"""CLOSE-03 Phase 0 instrumentation launcher (harness only; product code unchanged).
Per HTTP request: recursive / non-recursive WorkspaceManager.list_files calls and time, response-start latency,
first body chunk and first SSE data event latency, max event-loop lag observed while the request was open.
Rows go to PHASE0_LOG (JSONL). No file bytes, tokens or headers are logged."""
import asyncio, contextvars, functools, json, os, sys, threading, time

REQ = contextvars.ContextVar("phase0_req", default=None)
LOG = os.environ["PHASE0_LOG"]
LOCK = threading.Lock()
LAG = []  # (monotonic ts, lag seconds)

from app.workspace.manager import WorkspaceManager
_orig_list = WorkspaceManager.list_files


def list_files(self, workspace_id, scope, parent_id=None, recursive=False, include_deleted=False):
    t = time.perf_counter()
    try:
        return _orig_list(self, workspace_id, scope, parent_id, recursive, include_deleted)
    finally:
        rec = REQ.get()
        if rec is not None:
            with LOCK:
                key = "recursive" if recursive else "shallow"
                rec[key + "_calls"] = rec.get(key + "_calls", 0) + 1
                rec[key + "_s"] = rec.get(key + "_s", 0.0) + time.perf_counter() - t
WorkspaceManager.list_files = list_files
WorkspaceManager.list_workspace_files = list_files


# --- REV.01 A0: per-request call counters (only calls made under this request's context; indexer threads excluded)
def _counted(owner, attr, label):
    fn = getattr(owner, attr, None)
    if fn is None:
        return

    @functools.wraps(fn)
    def f(*args, **kw):
        rec = REQ.get()
        if rec is None:
            return fn(*args, **kw)
        t = time.perf_counter()
        try:
            return fn(*args, **kw)
        finally:
            dt = time.perf_counter() - t
            with LOCK:
                c = rec.setdefault("counts", {})
                n, s0 = c.get(label, (0, 0.0))
                c[label] = (n + 1, round(s0 + dt, 5))
    setattr(owner, attr, f)


def _install_counters():
    if not os.environ.get("PHASE0_COUNT"):
        return
    from app.workspace import store as st, manager as mg
    from app.library import project as pj
    for attr in ("file_identity", "get_file_metadata", "_file_record", "_workspace_record", "_require_open", "read_file",
                 "read_file_bytes", "_read_content", "_display_path", "list_subtree", "scan_status"):
        _counted(mg.WorkspaceManager, attr, "mgr." + attr)
    for attr in ("_connect", "get_file", "get_workspace", "get_revision", "list_files", "list_subtree", "get_watch_state",
                 "status_counts"):
        _counted(st.WorkspaceStore, attr, "store." + attr)
    for attr in ("read", "_files", "_files_uncached", "items", "skill_files", "item_enabled"):
        _counted(pj.ProjectCustomizations, attr, "proj." + attr)


# --- F04 stage timing (harness only): time each pre-stream stage of POST /agent/runs
import functools, inspect


def _stage(name, fn):
    if inspect.iscoroutinefunction(fn):
        @functools.wraps(fn)
        async def a(*args, **kw):
            t = time.perf_counter()
            try:
                return await fn(*args, **kw)
            finally:
                rec = REQ.get()
                if rec is not None:
                    rec.setdefault("stages", {})[name] = round(rec.get("stages", {}).get(name, 0) + time.perf_counter() - t, 4)
        return a

    @functools.wraps(fn)
    def f(*args, **kw):
        t = time.perf_counter()
        try:
            return fn(*args, **kw)
        finally:
            rec = REQ.get()
            if rec is not None:
                with LOCK:
                    rec.setdefault("stages", {})[name] = round(rec.get("stages", {}).get(name, 0) + time.perf_counter() - t, 4)
    return f


_PROFILE_N = [0]


def _profiled(fn):
    out = os.environ.get("PHASE0_PROFILE")
    if not out:
        return fn

    @functools.wraps(fn)
    def f(*args, **kw):
        import cProfile, pstats
        _PROFILE_N[0] += 1
        prof = cProfile.Profile(); prof.enable()
        try:
            return fn(*args, **kw)
        finally:
            prof.disable()
            with open(out, "a") as fh:
                fh.write(f"\n===== call {_PROFILE_N[0]} =====\n")
                pstats.Stats(prof, stream=fh).sort_stats(os.environ.get("PHASE0_PROFILE_SORT", "cumulative")).print_stats(35)
                for pat in [x for x in os.environ.get("PHASE0_PROFILE_CALLERS", "").split(",") if x]:
                    pstats.Stats(prof, stream=fh).sort_stats("cumulative").print_callers(pat)
                if os.environ.get("PHASE0_PROFILE_DUMP"):
                    prof.dump_stats(f"{os.environ['PHASE0_PROFILE_DUMP']}.{fn.__name__}.{_PROFILE_N[0]}.prof")
    return f


def _install_stage_timers():
    import app.api.agent as agent_api
    import app.workflow.omni as omni
    from app.runtime.runner import AgentRunner
    for attr in ("resolve_run_binding", "_apply_conversation_sync", "_validate_reference_pins", "_bind_conversation_execution"):
        if hasattr(agent_api, attr):
            setattr(agent_api, attr, _stage(attr, getattr(agent_api, attr)))
    omni.get_omni_bridge = _stage("get_omni_bridge", omni.get_omni_bridge)
    omni.OmniRuntimeBridge.shared_services = _stage("shared_services", _profiled(omni.OmniRuntimeBridge.shared_services))
    import app.api.commands as commands_api
    if os.environ.get("PHASE0_PROFILE_COMMANDS") and hasattr(commands_api, "_list_commands_sync"):
        commands_api._list_commands_sync = _profiled(commands_api._list_commands_sync)
    omni.OmniRuntimeBridge.dispatch_session_start = _stage("dispatch_session_start", omni.OmniRuntimeBridge.dispatch_session_start)
    omni.OmniSharedServices.prepare = _stage("prepare", omni.OmniSharedServices.prepare)
    AgentRunner.create_run = _stage("create_run", AgentRunner.create_run)
    AgentRunner.start_run = _stage("start_run", AgentRunner.start_run)

_lag_started = False


async def _lag_monitor():
    while True:
        t = time.monotonic()
        await asyncio.sleep(0.005)
        LAG.append((time.monotonic(), max(0.0, time.monotonic() - t - 0.005)))
        if len(LAG) > 200_000:
            del LAG[:100_000]


def _write(row):
    with LOCK, open(LOG, "a") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def wrap(app):
    async def middleware(scope, receive, send):
        global _lag_started
        if scope["type"] != "http":
            return await app(scope, receive, send)
        if not _lag_started:
            _lag_started = True
            asyncio.get_running_loop().create_task(_lag_monitor())
        t0 = time.monotonic()
        rec = {"method": scope["method"], "path": scope["path"], "query": scope.get("query_string", b"").decode()[:200]}
        token = REQ.set(rec)
        marks = {}

        async def send_wrapper(message):
            now = time.monotonic() - t0
            if message["type"] == "http.response.start":
                marks.setdefault("start_s", now); rec["status"] = message["status"]
            elif message["type"] == "http.response.body":
                body = message.get("body") or b""
                if body:
                    marks.setdefault("first_body_s", now)
                    if b"data:" in body or b"event:" in body:
                        marks.setdefault("first_sse_s", now)
                        if b"preparing" in body:
                            marks.setdefault("first_preparing_s", now)
            await send(message)
        try:
            await app(scope, receive, send_wrapper)
        finally:
            end = time.monotonic()
            rec.update(marks, total_s=round(end - t0, 4))
            window = [lag for ts, lag in LAG if t0 <= ts <= end + 0.01]
            rec["loop_lag_max_s"] = round(max(window), 4) if window else None
            for k in list(rec):
                if isinstance(rec[k], float):
                    rec[k] = round(rec[k], 4)
            REQ.reset(token)
            _write(rec)
    return middleware


# keep the harness behaviours of boot_agcore (TTL/probe) but do not let it start uvicorn
sys.argv_port = sys.argv[1]
import uvicorn
_run = uvicorn.run
uvicorn.run = lambda *a, **k: None
exec(open(os.path.join(os.path.dirname(__file__), "boot_agcore.py")).read())
uvicorn.run = _run
from app.main import app as _app
try:
    _install_stage_timers()
    _install_counters()
    if os.environ.get("PHASE0_TRACEMALLOC"):
        import tracemalloc
        tracemalloc.start(int(os.environ.get("PHASE0_TRACEMALLOC_FRAMES", "12")))

        def _tm_loop():
            base = tracemalloc.take_snapshot()
            n = 0
            while True:
                time.sleep(float(os.environ.get("PHASE0_TRACEMALLOC_EVERY", "20")))
                n += 1
                snap = tracemalloc.take_snapshot()
                cur, peak = tracemalloc.get_traced_memory()
                with open(os.environ["PHASE0_TRACEMALLOC"], "a") as fh:
                    fh.write(f"\n===== snapshot {n} t={time.monotonic():.1f} traced={cur/2**20:.1f}MiB peak={peak/2**20:.1f}MiB =====\n")
                    for stat in snap.compare_to(base, "filename")[:15]:
                        fh.write(f"{stat}\n")
                    fh.write("-- top by traceback (lineno) --\n")
                    for stat in snap.compare_to(base, "lineno")[:12]:
                        fh.write(f"{stat}\n")
        threading.Thread(target=_tm_loop, daemon=True).start()
except Exception as exc:  # noqa: BLE001
    print('stage timers not installed', exc, file=sys.stderr)
uvicorn.run(wrap(_app), host="127.0.0.1", port=int(sys.argv_port), log_level="warning")
