# Bittensor Global Hackathon — submission pack (paste-ready)

**Track:** Track 2 — Developer Tools & Infrastructure ($3,000: 1st $1,500 / 2nd $1,000 / 5×$100 community)
**Deadline:** Jan 19, 2027, 11:59 PM UTC+8 = **9:59 PM Bangladesh** (moved from Jan 12)
**HackQuest:** https://www.hackquest.io/hackathons/2026-Bittensor-Global-Hackathon
**Repo:** https://github.com/killuazoldyck69-ops/weightguard-bittensor
**Demo video:** demo/weightguard-demo.mp4 (59s, captioned, no face/voice) — upload to YouTube, paste link

## Project name
WeightGuard for Bittensor

## Short description
Pre-flight checks for validator weight vectors. WeightGuard catches duplicated UIDs, NaN/negative weights, single-miner reward concentration, and churn spikes before `set_weights` goes on-chain — as a CLI, a CI gate, or a library call inside the validator loop. Zero dependencies, Python stdlib only.

## Problem / who it's for
A validator's weight vector decides who gets paid, yet validators typically eyeball raw float arrays. Concentration and churn are invisible in a list of floats: one miner quietly taking 42% of rewards, an HHI implying only ~4 effective miners, or 28% of reward share flipping between tempos from a buggy scoring run — all discovered only after emissions pay out. WeightGuard makes those numbers one glance, and turns "looks fine" into a checked, logged, CI-enforced step.

## What I built (new work, Dec 20 2026)
- `check`: PASS/WARN/FAIL verdict, top-1/top-5 share, HHI, effective-miner count, Gini, entropy, zero slots, self-weight and out-of-range UID detection, churn/turnover + added/removed/top movers vs the previous vector
- `fix`: cap any UID's share and redistribute excess pro-rata (water-filling), output in exact `set_weights` shape
- `simulate`: reward split for a pool (e.g. TAO per tempo)
- Inputs: `{"uids","weights"}`, `{uid:weight}`, list-of-objects JSON, CSV, stdin. Outputs: text, JSON, Markdown (PR-comment ready). `--strict` exits 1 on warnings for CI.
- 7 tests, CI-ready (--strict exit codes, yaml in README), MIT license, examples included.

## Judge instructions (2 minutes)
```
git clone https://github.com/killuazoldyck69-ops/weightguard-bittensor
cd weightguard-bittensor
python3 -m weightguard check examples/weights.json --prev examples/prev.json
python3 -m weightguard fix examples/weights.json --cap 0.20
python3 -m weightguard simulate examples/weights.json --pool 10
```
No install, no keys, no network needed.

## Go-to-market pitch
Every subnet validator and subnet team shipping scoring changes is the user. Free MIT core spreads through subnet repos and CI templates; the wedge is the CI gate (`--strict` on every scoring PR) and Markdown reports in PRs. Next: metagraph snapshot import (live UID/stake/incentive), a GitHub Action wrapper, and alerting hooks (turnover/concentration thresholds to Telegram/Discord) as a hosted monitor for validator operators.

## Checklist before submitting
- [ ] Register on HackQuest (Google direct-click, username killuazoldyck69) — parent/browser step
- [ ] Join hackathon, create team (solo), select Track 2
- [ ] Upload demo video to YouTube (public), paste link
- [ ] Paste repo link + texts above
- [ ] Submit before Jan 19, 2027 9:59 PM Bangladesh; verify submitted state; close tabs
- Note: winner KYC/sanctions check + USDC payout stated; not a win until verified paid.
