"""Offline timing of the source-read, chunking and timeout paths (no external I/O)."""
import asyncio
import json
import statistics
import sys
import time
from pathlib import Path
from unittest.mock import patch

from app.core.runtime_config import compute_recommended_budget
from app.runtime.adaptive_reading import _blocks, outline, summarize
from app.runtime.delegation import Budget
from app.runtime.fence import ToolExecutionWindow, current_tool_window
from app.runtime.state import AgentState
from app.schemas.gateway import ModelReply, ModelUsage
from app.workspace.textutil import decode_text


def timed(call, loops=20):
    times = []
    result = None
    for _ in range(loops):
        before = time.perf_counter()
        result = call()
        times.append((time.perf_counter() - before) * 1000)
    return result, round(statistics.median(times), 3)


class Port:
    def __init__(self):
        self.timeouts = []

    async def execute(self, *, timeout_seconds, **kwargs):
        self.timeouts.append(timeout_seconds)
        if len(self.timeouts) > 1:
            await asyncio.sleep(1)
        return ModelReply(content="Verified fixture prefix",
                          usage=ModelUsage(prompt_tokens=100, completion_tokens=7))


async def main(source_path):
    source, io_ms = timed(source_path.read_bytes)
    text, decode_ms = timed(lambda: decode_text(source)[0])
    headings, outline_ms = timed(lambda: outline(text))
    budget = compute_recommended_budget(262144, 16384)
    spans, chunks_ms = timed(lambda: list(_blocks(text, 0, len(text), budget.batch_prompt_bytes)))
    payloads, json_ms = timed(lambda: [
        json.dumps({"source": text[start:end], "source_range": [start, end]}, ensure_ascii=False).encode()
        for start, end in spans
    ])

    async def limits(*args):
        return budget, False

    async def scheduler_gap(offload):
        delay = []
        loop = asyncio.get_running_loop()
        done = loop.create_future()
        start = loop.time()

        def probe():
            delay.append((loop.time() - start) * 1000)
            done.set_result(None)

        loop.call_soon(probe)
        if offload:
            await asyncio.to_thread(lambda: source_path.read_bytes())
        else:
            source_path.read_bytes()
        await done
        return delay[0]

    loop_compare = {}
    for offload, label in [(False, "sync"), (True, "thread")]:
        loop_compare[label] = round(statistics.median([await scheduler_gap(offload) for _ in range(20)]), 3)

    port = Port()
    state = AgentState(run_id="offline-perf", custom_client=port, delegation_budget=Budget(20, 5, 800000))
    token = current_tool_window.set(ToolExecutionWindow(asyncio.get_running_loop().time() + 0.05))
    before = time.perf_counter()
    try:
        with patch("app.core.runtime_config.get_effective_route_budget", limits):
            result = await summarize(state, text, {"file_id": "fixture", "revision": 1},
                                     "Summarize with source facts", 0, len(text))
    finally:
        current_tool_window.reset(token)
    return {"kind": "offline_local_mock", "medians_ms": {"file_read": io_ms, "text_decode": decode_ms,
             "outline_parse": outline_ms, "chunk_partition": chunks_ms, "chunk_json_encode": json_ms,
             "event_loop_next_callback": loop_compare}, "bytes": len(source), "characters": len(text),
             "headings": len(headings), "chunks": len(spans), "chunk_payload_max_bytes": max(map(len, payloads)),
             "simulated_deadline_ms": 50, "summary_elapsed_ms": round((time.perf_counter() - before) * 1000, 3),
             "observed_timeout_seconds": port.timeouts, "dispatches": len(port.timeouts),
             "kept_ranges": result["returned_char_ranges"], "stop_reason": result["partial_reason"]}


if __name__ == "__main__":
    print(json.dumps(asyncio.run(main(Path(sys.argv[1]))), indent=2))
