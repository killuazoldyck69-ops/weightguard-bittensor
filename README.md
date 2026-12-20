# WeightGuard for Bittensor

**Pre-flight checks for validator weight vectors — catch a bad `set_weights` before it costs a tempo of emissions.**

A validator's weight vector decides who gets paid. One duplicated UID, one NaN, one miner quietly taking 42% of rewards, or a churn spike from a buggy scoring run — and the mistake is on-chain, public, and paid out. WeightGuard is a zero-dependency checker you run locally, in your validator loop, or as a CI gate on every scoring-code change.

Built for the **2026 Bittensor Global Hackathon — Track 2: Developer Tools & Infrastructure**.

## Quick start

No install needed (Python 3.10+, stdlib only):

```bash
git clone https://github.com/killuazoldyck69-ops/weightguard-bittensor
cd weightguard-bittensor
python3 -m weightguard check examples/weights.json --prev examples/prev.json
```

```
WeightGuard verdict: WARN
UIDs 8 (7 nonzero, 1 zero)  sum 1
Top UID 0 share 42.00%  top-5 90.00%
HHI 0.2446  effective miners 4.1  gini 0.403  entropy 2.39 bits
Churn vs previous: turnover 27.95%  added [6, 7]  removed [9]
[WARN] concentration: UID 0 takes 42.0% of rewards (cap 20%)
[INFO] zeros: 1 zero-weight UIDs (dead slots in the vector)
```

## Commands

| Command | What it does |
|---|---|
| `check weights.json [--prev prev.json]` | Full report: verdict PASS/WARN/FAIL, concentration, HHI, effective miners, Gini, entropy, churn vs previous vector |
| `check --strict` | CI gate: exit 1 on warnings too (errors always exit 1) |
| `check --json` / `--markdown` | Machine-readable report / PR-comment-ready Markdown |
| `fix weights.json --cap 0.20` | Cap any UID's share and redistribute the excess pro-rata (water-filling), output ready for `set_weights` |
| `simulate weights.json --pool 10` | Who earns what from a reward pool (e.g. TAO per tempo) |

Input formats (auto-detected): `{"uids":[...],"weights":[...]}` (the exact `set_weights` shape), `{uid: weight}`, `[{"uid":…,"weight":…}]`, or CSV `uid,weight`. `-` reads stdin, so it pipes into existing tooling.

## What it catches

- **Errors (FAIL):** duplicate UIDs, negative / NaN / infinite weights, UID out of subnet range (`--max-uid`), zero-sum vectors
- **Warnings:** single-UID concentration over your cap, HHI implying few effective miners, validator weighting itself (`--self-uid`), reward-share turnover vs the previous vector over threshold
- **Info:** zero-weight dead slots, unnormalized sums (shares are shown post-normalization, as the chain applies them)

## Use it in a validator loop

```python
from weightguard import analyze
report = analyze(list(zip(uids, weights)), prev=last_weights, max_uid=255)
if report.verdict == "FAIL":
    raise SystemExit(f"refusing to submit: {[i.message for i in report.issues]}")
subtensor.set_weights(netuid=netuid, uids=uids, weights=weights, wallet=wallet)
```

## Use it in CI

```yaml
- run: python3 -m weightguard check weights.json --prev prev.json --strict
```

## Tests

```bash
python3 -m pytest tests -q   # or run the test functions with plain python3
```

7 tests cover all input formats, error detection, churn, cap-fixing, simulation, and the healthy-pass case.

## Why

Subnet incentive quality lives or dies on weight vectors, yet validators typically eyeball raw arrays. Concentration and churn are invisible in a list of floats — HHI, effective-miner count, and turnover make them one glance. WeightGuard turns "looks fine" into a checked, logged, CI-enforced step.

## License

MIT
