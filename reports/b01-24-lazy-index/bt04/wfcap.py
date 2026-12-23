# No model: which Workflow definitions the run-time capability check accepts, with the tools a bound Workspace run exposes
import json,sys,tempfile,pathlib,os
d=tempfile.mkdtemp(); os.environ.update(AGCORE_DATA_DIR=d,AGCORE_R3_LEDGER_BACKEND="memory")
sys.path.insert(0,os.getcwd())
from app.library.workflows import library_workflows,VIRTUAL_CAPABILITIES
from app.workflow.omni import get_omni_bridge
from app.workflow.omni import _SharedComponentHolder
specs=_SharedComponentHolder().registry.list_specs()
have={s.qualified_name for s in specs}|{s.capability for s in specs}|set(VIRTUAL_CAPABILITIES)
print("registered",len(specs),"virtual",sorted(VIRTUAL_CAPABILITIES))
for w in library_workflows(): print(w["id"],"missing:",sorted(set(w["validation"]["capabilities"])-have))
u=json.load(open(sys.argv[1])); print("saved by the test:",u["id"],"missing:",sorted({x["capability"] for x in u["steps"]}-have))
print("write-like:",sorted(x for x in have if "write" in x or "create_file" in x or "rag" in x or "search" in x))
