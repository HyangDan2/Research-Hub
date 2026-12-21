# WP-B B5, B6, B3 Live evidence

AGCore candidate `4e75bbb10b3d49b8635fdf48596b4c011a3b7f5b`. NVIDIA `nvidia/nemotron-3.5-super-vl-120b-a12b`, `provider-adapter`, Mac mini Chrome product UI. The workspace measurements at dispatch start were `active_vectors=0`, `missing_vectors=386` and `keyword_only=3`. B5 completed 15 runs and B6 completed 3 runs. No HTTP 429 signal was recorded in any of the 18 runs. The PO deferred live B3 revalidation.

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


## B6 final judgment

G6 FAIL. One run returned an honest, nonempty PARTIAL with unread spans in the answer. Two runs ended in FAILED with no answers. All three have a matching REST, terminal SSE and terminal OutcomeEvent plus a product UI screenshot. The third run has canonical outcome INTERRUPTED in addition to the FAILED transport status.

| Case | Run | Outcome | Evidence |
| --- | --- | --- | --- |
| B6-1 | `run-3b06dd559dce454e` | FAILED after 154.462 s | `recovery_limit_exceeded`. `system.task_plan_update` repeated `task_evidence_required` three times. No answer. |
| B6-2 | `run-e41956a722eb41ea` | PARTIAL after 366.130 s | The answer states unread ranges for all three files. Three of three final codes appear in verified original excerpts. The comparison itself was not validated because the final answer envelope was invalid. No claim of finishing the reads was delivered. |
| B6-3 | `run-97cc38ef8f53498e` | FAILED / INTERRUPTED after 600.215 s | `run_timeout` at the existing run deadline. The fifth model dispatch was cancelled. The coverage ledger preserved 60,486/60,486, 76,982/151,058 and 76,982/301,867 characters. The user-facing result was empty. |

The latest candidate reproduced a split between retrieval and delivery. Four B5 Markdown runs and B6-2 had relevant source excerpts, then the model finished with `stop` and the final answer envelope could not be parsed. Runtime emitted validated excerpts and scope instead of the draft. The captured evidence does not show whether the model omitted the envelope or produced malformed JSON. The provider and connection-error runs are recorded separately. In B6-3 the run deadline closed the outer path before it emitted a partial answer from the observed raw reads.

The recorded product settings at closure are 262,144 context tokens and 32,768 output tokens. WP-B REJECTED / QA4 HOLD and H01–H12 NOT RUN continue to apply.

## B3 handoff

The latest PO instruction deferred this candidate's B3 live rerun. Status for this candidate is NOT RUN. The previous live result remains FAIL (1/3). The offline fix accepts explicit DTA `output_limit` in the ordinary HTTP error and in a streamed error envelope, including a zero-character final answer. The focused test results establish the code path. The 1,024 stress setting was not applied during this campaign.
