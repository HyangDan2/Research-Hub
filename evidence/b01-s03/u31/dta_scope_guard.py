"""WO-B01-S03 §2.1 / Contract Lock §8 — DTA scope guard.

Compares the DTA working tree (or a given ref) with the frozen d3838bb at the AST level:
  * every changed file must be in ALLOWED_FILES;
  * protected files must be byte-identical;
  * inside allowed files, every changed top-level/nested definition must be in ALLOWED_NODES —
    every chat / credential / routing / model-test handler stays AST-identical.
Exit 1 (STOP) on any violation.

    python dta_scope_guard.py <dta_repo> [<ref>]   (default: working tree)
"""
from __future__ import annotations

import ast
import json
import subprocess
import sys
from pathlib import Path

BASE = "d3838bb"
PROTECTED_FILES = ["provider_adapter/security.py", "provider_adapter/redaction.py", "provider_adapter/network.py",
                   "provider_adapter/inference.py", "provider_adapter/routing.py", "provider_adapter/contracts.py",
                   "provider_adapter/execution.py", "provider_adapter/service.py", "provider_adapter/embedding.py",
                   "provider_adapter/protocols/__init__.py", "provider_adapter/protocols/base.py",
                   "provider_adapter/protocols/openai_compatible.py", "provider_adapter/protocols/ollama_native.py",
                   "provider_adapter/protocols/nvidia.py"]
ALLOWED_FILES = {"provider_adapter/api.py", "provider_adapter/configuration.py",
                 "tests/contract/test_s03_embedding_profile.py", "provider_adapter/web/index.html"}
# definitions that may change (qualified by enclosing function/class)
ALLOWED_NODES = {
    "provider_adapter/api.py": {"register_routes", "register_routes.embeddings", "register_routes.embedding_profile",
                                "ModelCreateBody", "ModelPatchBody", "<module-imports>"},
    "provider_adapter/configuration.py": {"ModelConfig", "ModelConfig.public_view", "MODEL_UPDATABLE"},
}
# handlers that must be AST-identical (chat, credential, routing, model test, limits, capabilities)
MUST_KEEP = ["register_routes.chat_completions", "register_routes.limits", "register_routes.capabilities_endpoint",
             "register_routes.api_put_credential", "register_routes.api_create_model", "register_routes.api_patch_model",
             "register_routes.api_delete_model", "register_routes.api_put_routing", "register_routes.rerank"]


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=True).stdout


def defs(source: str):
    out = {}
    tree = ast.parse(source)
    imports = [ast.dump(n) for n in tree.body if isinstance(n, (ast.Import, ast.ImportFrom))]
    out["<module-imports>"] = "\n".join(imports)

    def walk(node, prefix):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                name = f"{prefix}.{child.name}" if prefix else child.name
                out[name] = ast.dump(child)
                walk(child, name)
            elif isinstance(child, (ast.Assign, ast.AnnAssign)) and not prefix:
                targets = child.targets if isinstance(child, ast.Assign) else [child.target]
                for t in targets:
                    if isinstance(t, ast.Name):
                        out[t.id] = ast.dump(child)
    walk(tree, "")
    return out


def main(repo: Path, ref: str | None):
    changed = git(repo, "diff", "--name-only", BASE, *( [ref] if ref else [] )).split()
    untracked = [] if ref else git(repo, "ls-files", "--others", "--exclude-standard").split()
    files = sorted(set(changed + untracked))
    report = {"base": BASE, "target": ref or "working tree", "changed_files": files, "violations": []}
    for f in files:
        if f not in ALLOWED_FILES:
            report["violations"].append(f"file not allowed: {f}")
    for f in PROTECTED_FILES:
        new = (repo / f).read_bytes() if not ref else git(repo, "show", f"{ref}:{f}").encode()
        if new != git(repo, "show", f"{BASE}:{f}").encode():
            report["violations"].append(f"protected file changed: {f}")
    report["changed_nodes"] = {}
    for f, allowed in ALLOWED_NODES.items():
        old = defs(git(repo, "show", f"{BASE}:{f}"))
        new = defs((repo / f).read_text() if not ref else git(repo, "show", f"{ref}:{f}"))
        diff = sorted(k for k in set(old) | set(new) if old.get(k) != new.get(k))
        report["changed_nodes"][f] = diff
        for k in diff:
            if k not in allowed:
                report["violations"].append(f"{f}: changed definition not allowed: {k}")
        for k in MUST_KEEP:
            if k.split(".")[0] in old and k in old and old.get(k) != new.get(k):
                report["violations"].append(f"{f}: protected handler changed: {k}")
    report["must_keep_present"] = {k: k in defs(git(repo, "show", f"{BASE}:provider_adapter/api.py")) for k in MUST_KEEP}
    report["verdict"] = "PASS" if not report["violations"] else "STOP"
    print(json.dumps(report, indent=1))
    sys.exit(0 if not report["violations"] else 1)


if __name__ == "__main__":
    main(Path(sys.argv[1]), sys.argv[2] if len(sys.argv) > 2 else None)
