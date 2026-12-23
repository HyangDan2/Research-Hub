"""In-process measurement of one AGCore version on the 1,000-file fixture. No model, no AGTools, no UI."""
from dataclasses import replace
import json, os, shutil, sys, tempfile, time, pathlib, statistics
repo, label = sys.argv[1], sys.argv[2]
os.chdir(repo); sys.path.insert(0, repo)
S = pathlib.Path(__file__).parent
work = pathlib.Path(tempfile.mkdtemp(dir=S)); os.environ["HOME"] = str(work)
os.environ["AGCORE_CONVERSATION_ARCHIVE_DB"] = str(work/"a.sqlite3")
os.environ["AGCORE_WORKSPACE_ENABLED"]="true"; os.environ["AGCORE_WORKSPACE_ALLOWED_SERVICES"]="*"
from app.config import settings as _s
_s.WORKSPACE_ENABLED=True; _s.WORKSPACE_ALLOWED_SERVICES="*"
from app.core.auth import ExecutionScope
from app.knowledge.references import ReferenceScope
import app.runtime.runner
runner = sys.modules['app.runtime.runner']
from app.runtime import tool_evidence
from app.runtime.state import AgentState
from app.workspace import folder as F, runtime as R
from app.workspace.binding import bind_conversation_workspace
from app.workspace.config import WorkspaceSettings
from app.workspace.tools import ToolInvocationContext
from tests.test_r2_workspace_am01_folder import ParagraphIngestor
SC = ExecutionScope(authenticated=True, auth_source="trusted_proxy", tenant_id="t", owner_id="o", service_id="agcore-test", role="user")
n = {"hash": 0, "scan": 0, "list": 0, "parse": 0}
def count(obj, name, key):
    real = getattr(obj, name)
    def w(*a, **k): n[key] += 1; return real(*a, **k)
    setattr(obj, name, w)
count(F, "hash_relative", "hash"); count(F, "scan_root", "scan")
class Ing(ParagraphIngestor):
    def extract(self, *a, **k): n["parse"] += 1; return super().extract(*a, **k)
rt = R.WorkspaceRuntime.build(replace(WorkspaceSettings.for_testing(work), max_files_per_workspace=5000, scan_max_entries=20000)); rt.indexer.ingestor = Ing(); R._RUNTIME = rt
count(rt.store, "list_files", "list")
root = work/"allowed"/"f"; shutil.copytree(pathlib.Path.home()/"HDAI-UAT-24/files1000", root)
out = {"label": label}
def timed(name, fn):
    b = dict(n); t = time.perf_counter(); r = fn(); out[name] = {"ms": round((time.perf_counter()-t)*1000, 1), **{k: n[k]-b[k] for k in n}}; return r
ws = timed("register_1000", lambda: rt.manager.open_folder(SC, str(root))).workspace_id
bind_conversation_workspace(SC, "c", ws)
out["jobs_or_waiting_after_register"] = len(rt.store.files_awaiting_index(ws, limit=5000)) + len(rt.store.list_jobs(ws))
st = AgentState(run_id="r", conversation_id="c", workspace_id=ws, execution_scope=SC)
rs = ReferenceScope(conversation_id="c")
def turn(msg):
    if hasattr(runner, "_workspace_references"): return runner._workspace_references(rt, ws, SC, rs, [], msg)
    rt.manager.refresh_changed_files(ws, SC); return runner._workspace_inventory(rt, ws, SC, rs)
turn("warm"); timed("turn_hello", lambda: turn("안녕")); timed("turn_calc", lambda: turn("12*7은?"))
timed("evidence_snapshot_per_batch", lambda: tool_evidence.snapshot(st, []))
rows = {r["rel_path"]: r for r in rt.store.list_files(ws, recursive=True) if r["kind"] == "file"}
for ext in ("xlsx", "docx", "pptx", "pdf", "md", "txt"):
    r = next(v for k, v in sorted(rows.items()) if k.endswith("."+ext))
    timed(f"read_first_{ext}", lambda: rt.manager.read_file(ws, r["file_id"], SC)); timed(f"read_again_{ext}", lambda: rt.manager.read_file(ws, r["file_id"], SC))
ctx = ToolInvocationContext(scope=SC, context_budget=32000)
text = [v["file_id"] for k, v in rows.items() if k.endswith((".md", ".txt"))]
def call(tool, **a):
    r = rt.tools.invoke(tool, {"workspace_id": ws, **a}, ctx); assert r["status"] == "ok", r; return r["result"]
for w in ("first", "warm"):
    r = timed(f"name_search_{w}", lambda: call("workspace_find_files", query="synthetic_xlsx_0007")); assert r["total"] >= 1
    r = timed(f"text_search_100_{w}", lambda: call("workspace_search_text", query="MARK-MD-0007", file_ids=text)); assert r["result"] == "matches"
sync = lambda: rt.manager.sync_workspace(ws, SC)
timed("rescan_unchanged", sync)
md = next(k for k in sorted(rows) if k.endswith(".md"))
(root/"added.md").write_text("added"); timed("rescan_1_added", sync)
(root/md).write_text("modified content"); timed("rescan_1_modified_used", sync)
(root/"added.md").unlink(); timed("rescan_1_deleted", sync)
out["jobs_or_waiting_end"] = len(rt.store.files_awaiting_index(ws, limit=5000)) + len(rt.store.list_jobs(ws))
print(json.dumps(out)); shutil.rmtree(work)
