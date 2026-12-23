# which statements/files make the disk writes of a registration (in process, no model)
import sys,os,pathlib,tempfile,ctypes,time,collections,sqlite3
R="<repos>/wt-23-agcore"; sys.path.insert(0,R); os.chdir(R)
from dataclasses import replace
from app.workspace import runtime as RT
from app.workspace.config import WorkspaceSettings
from app.core.auth import ExecutionScope
class RU(ctypes.Structure): _fields_=[("uuid",ctypes.c_uint8*16)]+[(n,ctypes.c_uint64) for n in "utime stime pkg_wk int_wk pageins wired resident phys start exit cu cs cpk cint cpg cel dr dw".split()]
lib=ctypes.CDLL("/usr/lib/libproc.dylib")
def dw(): r=RU(); lib.proc_pid_rusage(os.getpid(),2,ctypes.byref(r)); return r.dw/1e6
w=pathlib.Path(tempfile.mkdtemp()); rt=RT.WorkspaceRuntime.build(replace(WorkspaceSettings.for_testing(w),max_files_per_workspace=5000,scan_max_entries=20000)); RT._RUNTIME=rt
import subprocess; f=w/"allowed"/"f"; f.parent.mkdir(exist_ok=True); subprocess.run(["cp","-cR",str(pathlib.Path.home()/"HDAI-UAT-24/files1000"),str(f)],check=True)
db=next(w.rglob("*.db")); n=collections.Counter(); real=type(rt.store).write
import contextlib
@contextlib.contextmanager
def write(self,*a,**k):
    b=dw(); t=time.perf_counter()
    with real(self,*a,**k) as c: yield c
    fr=sys._getframe(2); key=fr.f_code.co_name; n[key+" calls"]+=1; n[key+" MB"]+=dw()-b; n[key+" ms"]+=(time.perf_counter()-t)*1000
type(rt.store).write=write
a=dw(); s=ExecutionScope(authenticated=True,auth_source="trusted_proxy",tenant_id="t",owner_id="o",service_id="x",role="user"); ws=rt.manager.open_folder(s,str(f)).workspace_id
print("total MB",round(dw()-a,1),"db MB",db.stat().st_size/1e6,"files",rt.store.status_counts(ws)); print({k:round(v,1) for k,v in n.items()})
c=sqlite3.connect(db); print("page",c.execute("pragma page_size").fetchone(),"journal",c.execute("pragma journal_mode").fetchone())
