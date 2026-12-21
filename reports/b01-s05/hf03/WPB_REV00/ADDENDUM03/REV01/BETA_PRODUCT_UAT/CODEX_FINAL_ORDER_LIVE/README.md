# WP-B B5, B6, B3 Live evidence

AGCore candidate `4e75bbb10b3d49b8635fdf48596b4c011a3b7f5b`. NVIDIA `nvidia/nemotron-3.5-super-vl-120b-a12b`, `provider-adapter`, Mac mini Chrome product UI. The workspace measurements at dispatch start were `active_vectors=0`, `missing_vectors=386` and `keyword_only=3`. B5 completed all 15 runs with no HTTP 429 signal. B6 is in progress and B3 is pending.

The existing PO disposition is WP-B REJECTED / QA4 HOLD. H01–H12 remain NOT RUN. [Final PO order](https://github.com/HyangDan2/Research-Hub/issues/10#issuecomment-7921865845)

## Cohort and evidence

- [Candidate runtime identity](runtime-identity-4e75bbb.json) records the five component SHAs, process IDs and hashes checked against the running local assembly.
- [Candidate evidence](candidate-4e75bbb/) contains the browser-run REST record, SSE completion frames, Trajectory, raw terminal OutcomeEvent where recovered and UI state screenshot. Token estimates and provider-reported usage are separate, with sample counts. R1c entries show the maximum of the two published runs per fixture, with the estimated and provider measures kept separate.
- [Reference run](reference-ffa7be8/) preserves the earlier candidate measurement. The 60k response fell back to source excerpts after proof validation. Two code substrings were present in the excerpts. They were excluded from direct answer scoring. The next case never reached product POST, so it contributed zero model runs. The follow-up candidate validates quotes against current durable source evidence when prompt projection omits the relevant slice.
- The first `4e75bbb` measurement was `run-abd9378104df4257`, FAILED after 42.288 seconds with DTA stream code `provider_error` and DTA request ID `cdx-5a62f6ad7d23dccc`. The outer HTTP stream status was 200. The provider status was absent from the error frame. The measured model call did not yield a direct answer.

Raw terminal OutcomeEvents are selected by Run ID and terminal status from a read-only SQLite snapshot after verifying that the WAL is absent or empty. SSE excludes reasoning frames. The files and prompts used by these cases are the existing synthetic benchmark fixtures.


## B5 final judgment

G5 FAIL. All 15 independent Chrome sessions have matching REST, terminal SSE and OutcomeEvent states plus a product UI capture. There were 7 PARTIAL and 8 FAILED. No direct answer passed the goal. Four Markdown fallback responses included both code strings in source excerpts. All seven PARTIAL responses returned `targeted_evidence_unverified (invalid_answer_envelope)`, so excerpt substring recall was not used as answer accuracy. The eight failed runs had seven DTA `provider_error` frames and one DTA `connection_failed` frame. The upstream HTTP status was absent from those error frames.

Four runs exceeded the highest same-fixture R1c estimated-input run while four runs exceeded the highest provider-reported input run. Counts are taken independently, and missing provider usage is tracked by dispatch count. The failed 60k runs do not substantiate improved efficiency despite low input estimates.

The Mac offline comparison found no new failing or error test IDs against `6f64043` and 66 focused tests passed. Common legacy failures and collection/runtime errors are listed in [offline regression](offline-regression.json).
