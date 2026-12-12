"""Build the U3.6 KPI table + C-6 sweep digest from final_v1 and the U3.0 baseline (no measurement)."""
import json, statistics, sys
from pathlib import Path
H = Path(__file__).resolve().parent
new = json.load(open(H / "final_v1/summary.json")); old = json.load(open(H.parent / "u30/baseline_v1/summary.json"))
TARGET = {"SMALL": 0.714, "MEDIUM": 0.750, "LARGE_SINGLE": 0.594, "MULTI_FILE": 0.813}
out = {"retrieval": {}, "sweep": {}}
for b, B in new["buckets"].items():
    c = B["configs"]; sem = c["semantic_hybrid_instruct|gated"]; kw = c["keyword|gated"]
    o = old["buckets"][b]["configs"]["semantic_hybrid_instruct|gated"]
    out["retrieval"][b] = {
        "semantic_hybrid_R@10": sem["recall@10"], "u30_baseline_R@10": o["recall@10"], "target": TARGET[b],
        "meets_target(equal_to_baseline_or_better)": sem["recall@10"] >= o["recall@10"],
        "keyword_R@10": kw["recall@10"], "not_below_keyword": sem["recall@10"] >= kw["recall@10"],
        "P@10": sem["precision@10"], "MRR@10": sem["mrr@10"], "false_no_answer": sem["false_no_answer"],
        "false_no_answer_rate": sem["false_no_answer_rate"], "missing_n": sem["missing_n"],
        "missing_correct_no_answer": sem["missing_no_answer_correct"],
        "missing_false_acceptance": sem["missing_false_acceptance"], "stale_hits": sem["stale_hits"],
        "cached_retrieval_ms_p50": sem["latency_ms_p50"], "cached_retrieval_ms_p95": sem["latency_ms_p95"],
        "ctx_tokens_top8_mean": sem["ctx_tokens_top8_mean"],
        "cross_fingerprint_reads": B["cross_fingerprint"]["cross_fingerprint_reads"],
        "vector_reads": B["cross_fingerprint"]["vector_reads"], "index_state": B["index_state_after"],
        "ungated_R@10": c["semantic_hybrid_instruct|ungated"]["recall@10"],
        "ungated_false_no_answer": c["semantic_hybrid_instruct|ungated"]["false_no_answer"],
    }
for key, grid in new["sweep"].items():
    def score(m):  # recall first, then fewer false no-answers, then fewer missing false acceptances
        return (m["recall@10"] or 0, -(m["false_no_answer"]), -(m["missing_false_acceptance"]))
    best = max(grid, key=lambda g: score(grid[g]["calibration"]))
    d = "cov=0.5|sim=0.55"
    out["sweep"][key] = {"default": grid[d], "ungated_grid_point": grid["cov=0.0|sim=-1.0"],
                         "best_on_calibration": best, "best_on_held_out_eval": grid[best]["held_out"]}
json.dump(out, open(H / "kpi_table.json", "w"), ensure_ascii=False, indent=1)
for b, r in out["retrieval"].items():
    print(b, {k: r[k] for k in ("semantic_hybrid_R@10", "u30_baseline_R@10", "keyword_R@10", "false_no_answer", "missing_correct_no_answer", "missing_n", "stale_hits", "cross_fingerprint_reads", "cached_retrieval_ms_p50", "cached_retrieval_ms_p95")})
for k, s in out["sweep"].items():
    print(k, "default ho:", s["default"]["held_out"]["recall@10"], s["default"]["held_out"]["false_no_answer"], "| best", s["best_on_calibration"], "ho:", s["best_on_held_out_eval"]["recall@10"], s["best_on_held_out_eval"]["false_no_answer"], s["best_on_held_out_eval"]["missing_false_acceptance"])
