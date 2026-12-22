import sys; sys.path.insert(0,".")
import app.workflow.isolation as iso
class O: 
    def __getattr__(s,k): return "nt" if k=="name" else getattr(__import__("os"),k)
import platform; platform.system=lambda:"Windows"
iso.os=O()
cap=iso.probe_sandbox(refresh=True); print("probe:",cap)
print("opt-in honoured:",iso.stdio_allowed_without_sandbox(allow_unsandboxed=True))
try: iso.build_sandboxed_argv(cap,"python",["x.py"],cwd=".") ; print("STARTED")
except TypeError as e: print("sig",e)
except Exception as e: print("refused:",type(e).__name__,getattr(e,"code",e))
