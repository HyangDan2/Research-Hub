# NET01 PO-review fix — Gateway `eb65ebc` (Claude, 2026-12-09)

PO authorised Claude to modify the Gateway ("Gateway 수정 허용, 진행해"). Pickle's branch `feat/b01-net01` (`5806381`) is untouched.

| Item | Commit | Change |
| --- | --- | --- |
| Service Profile Chat filter | `a937eb6` | Chat column offers only profiles whose primary model can chat (`chat` not unsupported/disabled). `models.chat` excludes non-chat models. Linking a non-chat profile → 422. |
| Embedding Unsupported vs Unassigned | `a937eb6` | `unsupported` only when nothing can be assigned (no usable embedding profile and no embedding-capable model). Otherwise `unassigned`; reason `embedding_profile_missing` when only the profile is missing. Assignability uses the same check as the PUT validator. UI renders the server state. |
| O-2 auto model check | `eb65ebc` | Auto loop starts only with `GATEWAY_AUTO_MODEL_CHECKS=true` (default OFF). Manual checks, `model-checks.json` and the inference path are unchanged. GET model-checks reports `automatic`. |

Branch: `AGPilot0010 feat/b01-net01-fix` @ `eb65ebc59b35c3364163f8e9a83e85ae4418e8f3` (from `5806381`).

## Verification (offline only; 0 model checks, 0 provider calls)

- Gateway pytest: 140 passed / 2 skipped (baseline 5806381: 124 passed / 2 skipped; +16 new, 0 regressions) → `gateway_pytest.txt`.
- Admin UI jsdom smoke: 20 ok (baseline 17) → `gateway_panel_smoke.txt`.
- O-2 tests use a lifespan with mocked `start`/`loop`; nothing reaches a provider.

## Desktop impact

None. The Desktop takes only `packages/hd2_inference_engine`; its tree hash is identical at 5806381 and eb65ebc (`3245bcb`). The Desktop candidate and its pins stay as they are; no rebuild.

## Pi isolated candidate (not the shared Gateway)

- `hd2lab-gw-int03-cand` now runs `/var/lib/hd2lab-int03-cand/rel-eb65ebc` (55/55 file hashes match `git archive eb65ebc`, `pi_candidate_rel-eb65ebc.sha256`). Venv `venv-5806381` is reused (identical engine package, no dependency change). Isolation is unchanged: `IPAddressDeny=any`, localhost only, same LoadCredential sources, no custom keys. `GATEWAY_AUTO_MODEL_CHECKS` is not set.
- Health 200. Beta AGCore candidate (:18200) `/api/v1/health` reports gateway_connected true.
- `model-checks.json` was unchanged 60 s after start (sha256 `8b8e06a8…`, mtime 12-08 21:13).
- Rollback: re-run the unit with WorkingDirectory `rel-5806381` (kept).

## Observation: O-2 fired in the old candidate

The 5806381 candidate rewrote its `model-checks.json` copy at 12-08 16:52 and 21:13 (7 models). Every result is `invalid_or_unreachable`, `timeout` or `custom_key_missing`: kernel-level egress blocking stopped the calls, so no provider was reached and nothing was billed. The stored copy is left as it is. Production `/home/pi/webserver/HD2chatbot/gateway/model-checks.json` shows checks at the same times. That is the existing O-2 behaviour of the shared Gateway (out of scope; it remains until the cutover is approved).
