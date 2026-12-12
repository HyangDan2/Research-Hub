"""U3.5 GC dry-run evidence on a synthetic registry + AGTools document set (the S02 UAT state is
never read or touched). Runs the report twice and checks idempotency and that nothing changed."""
import hashlib
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, "/Users/jaehyukshim/AGWS/HDAI-R36-PRE/AGPilot0005")
from tests.test_b01_s03_u35_attachment_gc import NOW, _state  # noqa: E402
from app.core import attachment_gc as gc  # noqa: E402

out = Path(sys.argv[1])
tmp = Path(tempfile.mkdtemp())
reg, docs, refs = _state(tmp)
db = Path(reg.path)
before = hashlib.sha256(db.read_bytes()).hexdigest()
grace = gc.grace_seconds({})["grace_seconds"]
runs = [gc.report(now=NOW, grace=grace, registry=gc.registry_rows(str(db)), agtools_documents=docs,
                  agtools_referenced=refs, active_document_ids={"doc_in_run"}) for _ in range(2)]
after = hashlib.sha256(db.read_bytes()).hexdigest()
evidence = {"report": runs[0], "idempotent": json.dumps(runs[0], sort_keys=True) == json.dumps(runs[1], sort_keys=True),
            "registry_sha256_before": before, "registry_sha256_after": after, "registry_unchanged": before == after,
            "agtools_documents_input": docs, "agtools_referenced_input": refs, "grace": gc.grace_seconds({}),
            "note": "synthetic state; S02 UAT state not read"}
out.write_text(json.dumps(evidence, ensure_ascii=False, indent=1, sort_keys=True))
print(json.dumps({k: evidence[k] for k in ("idempotent", "registry_unchanged")} | {"counts": runs[0]["counts"],
      "candidates": [c["document_id"] for c in runs[0]["candidates"]]}, indent=1))
