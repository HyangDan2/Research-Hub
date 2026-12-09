"""WO-B01-ARCH-VIZ01: check Mermaid/SVG structure == compiled-graph metadata (agent_graph.json)."""
import json, re, sys
d = sys.argv[1]
meta = json.load(open(f"{d}/agent_graph.json"))
want_nodes = set(meta["nodes"])
want_edges = {(e["source"], e["target"], e["conditional"]) for e in meta["edges"]}
lj = meta["langgraph_to_json"]
assert {n["id"] for n in lj["nodes"]} == want_nodes
assert {(e["source"], e["target"], bool(e.get("conditional"))) for e in lj["edges"]} == want_edges
EDGE = re.compile(r"^\s*(\w+)\s+(-->|-\.(?:.*?)\.->|-\.->)\s*(\w+);", re.M)
NODE = re.compile(r"^\s*(\w+)[\(\[]", re.M)
res = {}
for mmd in ("agent_graph.raw.mmd", "agent_graph.mmd"):
    t = open(f"{d}/{mmd}").read()
    edges = {(a, b, op != "-->") for a, op, b in EDGE.findall(t)}
    nodes = {n for n in NODE.findall(t) if n not in ("graph", "classDef")}
    assert nodes == want_nodes, (mmd, nodes)
    assert edges == want_edges, (mmd, edges ^ want_edges)
    res[mmd] = {"nodes": len(nodes), "edges": len(edges), "conditional": sum(c for *_, c in edges)}
for svg in ("agent_graph.raw.svg", "agent_graph.svg"):
    s = open(f"{d}/{svg}").read()
    assert s.lstrip().startswith("<svg"), svg
    ids = set(re.findall(r'id="[^"]*flowchart-(\w+?)-\d+"', s))
    links = len(re.findall(r'<path[^>]*class="[^"]*flowchart-link', s))
    assert ids == want_nodes, (svg, ids)
    assert links == len(want_edges), (svg, links)
    res[svg] = {"nodes": len(ids), "edge_paths": links}
print(json.dumps({"verified": True, "counts": meta["counts"], **res}, indent=1))
