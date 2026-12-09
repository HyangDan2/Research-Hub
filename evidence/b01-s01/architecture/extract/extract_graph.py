"""WO-B01-ARCH-VIZ01 extraction script (kept outside the product repo).

Imports the AGCore module, obtains the SAME process-level compiled LangGraph
singleton that LangGraphR1Runtime.execute() invokes, and dumps LangGraph's own
built-in views of it. Network is hard-blocked for the whole process; any
connection attempt is counted and fails the run.
Usage: python -I extract_graph.py <agcore_repo> <out_dir>
"""
import hashlib, inspect, json, os, socket, subprocess, sys

REPO, OUT = sys.argv[1], sys.argv[2]
NET_ATTEMPTS = []

def _blocked(*a, **k):
    NET_ATTEMPTS.append(repr(a[:2]))
    raise OSError("network blocked by VIZ01 extractor")

socket.socket.connect = _blocked
socket.socket.connect_ex = _blocked
socket.create_connection = _blocked
socket.getaddrinfo = _blocked

sys.dont_write_bytecode = True
sys.path.insert(0, REPO)

import langgraph  # noqa: E402
from importlib.metadata import version  # noqa: E402
from langgraph.graph.state import CompiledStateGraph  # noqa: E402

import app.runtime.langgraph_r1 as r1  # noqa: E402

compiled = r1._get_compiled_graph()
assert isinstance(compiled, CompiledStateGraph), type(compiled)
assert compiled is r1._get_compiled_graph(), "singleton identity"
assert r1.get_graph_compile_count() == 1

# Proof that execute() invokes exactly this singleton.
exec_src = inspect.getsource(r1.LangGraphR1Runtime.execute)
assert "compiled = _get_compiled_graph()" in exec_src and "compiled.ainvoke(" in exec_src

g = compiled.get_graph(xray=True)
mermaid = g.draw_mermaid()
gjson = g.to_json()

builder = compiled.builder
nodes_meta = {}
for name, spec in builder.nodes.items():
    fn = getattr(spec.runnable, "func", None) or getattr(spec.runnable, "afunc", None)
    fn = getattr(spec.runnable, "afunc", None) or fn
    nodes_meta[name] = {
        "callable": f"{fn.__module__}.{fn.__qualname__}" if fn else repr(spec.runnable),
        "source_line": inspect.getsourcelines(fn)[1] if fn else None,
        "metadata": spec.metadata,
    }
branches = {}
for src, bmap in builder.branches.items():
    for bname, br in bmap.items():
        path_fn = getattr(br.path, "func", None) or getattr(br.path, "afunc", None)
        branches[f"{src}:{bname}"] = {
            "source": src,
            "path_callable": f"{path_fn.__module__}.{path_fn.__qualname__}" if path_fn else repr(br.path),
            "path_source_line": inspect.getsourcelines(path_fn)[1] if path_fn else None,
            "ends": dict(br.ends or {}),
        }

edges = [{"source": e.source, "target": e.target, "conditional": e.conditional,
          "data": e.data} for e in g.edges]
mod_file = inspect.getsourcefile(r1)
sha = subprocess.check_output(["git", "-C", REPO, "rev-parse", "HEAD"], text=True).strip()
dirty = subprocess.check_output(["git", "-C", REPO, "status", "--porcelain"], text=True).strip()

doc = {
    "wo": "WO-B01-ARCH-VIZ01",
    "source": {
        "repository": "HyangDan2/AGPilot0005",
        "branch": "feat/b01-s01",
        "commit": sha,
        "worktree_clean": dirty == "",
        "module": "app.runtime.langgraph_r1",
        "module_sha256": hashlib.sha256(open(mod_file, "rb").read()).hexdigest(),
        "compiled_object": "app.runtime.langgraph_r1._get_compiled_graph()",
        "compiled_type": f"{type(compiled).__module__}.{type(compiled).__qualname__}",
        "graph_compile_count": r1.get_graph_compile_count(),
        "invoked_by": "app.runtime.langgraph_r1.LangGraphR1Runtime.execute -> compiled.ainvoke",
    },
    "tooling": {
        "python": sys.version.split()[0],
        "langgraph": version("langgraph"),
        "langchain_core": version("langchain-core"),
        "methods": ["CompiledStateGraph.get_graph(xray=True)", "Graph.draw_mermaid()",
                    "Graph.to_json()", "CompiledStateGraph.builder.nodes/branches"],
    },
    "counts": {
        "nodes_total": len(g.nodes),
        "nodes_user": len([n for n in g.nodes if not n.startswith("__")]),
        "edges_total": len(g.edges),
        "edges_conditional": sum(1 for e in g.edges if e.conditional),
        "edges_static": sum(1 for e in g.edges if not e.conditional),
        "conditional_branch_functions": len(branches),
        "subgraphs": sum(1 for n in g.nodes.values() if n.data is not None and hasattr(n.data, "get_graph") and n.id not in ("__start__", "__end__") and isinstance(n.data, CompiledStateGraph)),
    },
    "nodes": sorted(g.nodes),
    "node_impl": nodes_meta,
    "edges": edges,
    "conditional_branches": branches,
    "langgraph_to_json": gjson,
    "network_attempts": NET_ATTEMPTS,
}
os.makedirs(OUT, exist_ok=True)
with open(os.path.join(OUT, "agent_graph.raw.mmd"), "w") as f:
    f.write(mermaid)
with open(os.path.join(OUT, "agent_graph.json"), "w") as f:
    json.dump(doc, f, indent=2, ensure_ascii=False, default=repr)
    f.write("\n")
print(json.dumps(doc["counts"]), "net_attempts", len(NET_ATTEMPTS))
print(mermaid)
assert not NET_ATTEMPTS
