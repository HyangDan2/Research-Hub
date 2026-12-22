"""Run the real desktop stack from the S06 worktrees with a throw-away state folder (no model provider registered)."""
import json, os, signal, sys, threading
from pathlib import Path
W = Path("/Volumes/Storage/CLDWS"); S = Path("/private/tmp/claude-501/s/035365726350/scratchpad")
sys.path.insert(0, str(W / "wt-s06-hdai"))
from hdai.supervisor import ComponentPaths, HDAISupervisor
state = Path(sys.argv[1]); roots = state / "folders"; roots.mkdir(parents=True, exist_ok=True)
os.environ["AGCORE_WORKSPACE_ALLOWED_ROOTS"] = f"workspace:{state/'workspace'}:owner:rw,test:{roots}:global:rw"
sup = HDAISupervisor(state_dir=state, ui_port=18780, agtools_port=18781, agcore_port=18782, dta_port=18767, components=ComponentPaths(
    root=W / "wt-s06-hdai", agcore=W / "wt-s06-agcore", agtools=S / "stack/agtools", dta=S / "stack/dta",
    frontend=S / "stack/frontend", python_bin=Path(sys.executable)))
print(json.dumps(sup.start()["urls"]), flush=True)
done = threading.Event()
for s in (signal.SIGTERM, signal.SIGINT): signal.signal(s, lambda *_: done.set())
try: done.wait()
finally: sup.stop_owned()
