"""U3.0 call ledger (WO-B01-S03 REV.01 §5 U3.0-B). Test-bench only, never product runtime.

Every real network send made by the U3.0 bench is recorded *before* it is sent, as one JSONL row:
boundary (``lan`` = the Nano / on-premise node, ``external`` = a cloud provider), target, purpose,
input count, then the outcome. Bodies, headers and credentials are never recorded.

External cap: 100 send attempts (chat + embedding, success and failure). The cap is fixed in code;
there is no option to raise or reset it. An HTTP 429 from any target writes the ``HTTP429`` marker;
after that every further send (LAN or external) is refused and the bench stops. 429 is never retried.
"""
from __future__ import annotations

import json
import os
import threading
import time
from pathlib import Path

EXTERNAL_CAP = 100


class CallRefused(RuntimeError):
    pass


class CallLedger:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.marker = self.path.with_name("HTTP429")
        self._lock = threading.Lock()

    def rows(self):
        if not self.path.exists():
            return []
        return [json.loads(l) for l in self.path.read_text(encoding="utf-8").splitlines() if l.strip()]

    def counts(self):
        rows = [r for r in self.rows() if r.get("event") == "send"]
        return {"lan": sum(r["boundary"] == "lan" for r in rows),
                "external": sum(r["boundary"] == "external" for r in rows),
                "http429": self.marker.exists()}

    def _append(self, row):
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
            fh.flush()
            os.fsync(fh.fileno())

    def send(self, *, boundary: str, target: str, purpose: str, n_inputs: int = 1):
        """Reserve one send. Returns a callback ``done(status, latency_ms, **extra)``."""
        assert boundary in ("lan", "external")
        with self._lock:
            if self.marker.exists():
                raise CallRefused("http_429_marker_present")
            if boundary == "external" and self.counts()["external"] >= EXTERNAL_CAP:
                raise CallRefused("external_request_cap_reached")
            seq = len(self.rows()) + 1
            self._append({"event": "send", "seq": seq, "ts": time.time(), "boundary": boundary,
                          "target": target, "purpose": purpose, "n_inputs": n_inputs})

        def done(status, latency_ms=None, **extra):
            with self._lock:
                self._append({"event": "result", "seq": seq, "ts": time.time(), "status": status,
                              "latency_ms": latency_ms, **extra})
                if status == 429:
                    self.marker.write_text(json.dumps({"seq": seq, "target": target, "ts": time.time()}))
        return done
