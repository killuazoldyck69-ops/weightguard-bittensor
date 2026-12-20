"""WeightGuard core: pre-flight checks for Bittensor validator weight vectors.

Pure stdlib. A weight vector is a list of (uid, weight) pairs, exactly the
shape a validator submits with set_weights(uids, weights).
"""
from __future__ import annotations
import csv, io, json, math
from dataclasses import dataclass, field, asdict

@dataclass
class Issue:
    level: str  # error | warn | info
    code: str
    message: str

@dataclass
class Report:
    n: int
    total: float
    nonzero: int
    zeros: int
    max_weight: float
    max_uid: int | None
    top1_share: float
    top5_share: float
    hhi: float
    effective_n: float
    gini: float
    entropy_bits: float
    issues: list = field(default_factory=list)
    churn: dict | None = None
    verdict: str = "PASS"
    def to_dict(self): return asdict(self)

def load_weights(text: str) -> list[tuple[int, float]]:
    """Accept JSON ([{uid,weight}], {uid:weight}, {uids:[],weights:[]}) or CSV (uid,weight)."""
    text = text.strip()
    if not text: raise ValueError("empty input")
    if text[0] in "[{":
        data = json.loads(text)
        if isinstance(data, dict) and "uids" in data:
            return [(int(u), float(w)) for u, w in zip(data["uids"], data["weights"])]
        if isinstance(data, dict):
            return [(int(u), float(w)) for u, w in data.items()]
        return [(int(r["uid"]), float(r["weight"])) for r in data]
    rows = list(csv.DictReader(io.StringIO(text)))
    if not rows or "uid" not in rows[0]:
        raise ValueError("CSV needs a uid,weight header")
    return [(int(r["uid"]), float(r["weight"])) for r in rows]

def _gini(xs):
    xs = sorted(x for x in xs if x > 0)
    if not xs: return 0.0
    n, s = len(xs), sum(xs)
    return (2 * sum((i + 1) * x for i, x in enumerate(xs))) / (n * s) - (n + 1) / n

def analyze(pairs, *, max_uid=None, self_uid=None, prev=None,
            cap=0.20, hhi_warn=0.25, churn_warn=0.50) -> Report:
    issues = []
    uids = [u for u, _ in pairs]; ws = [w for _, w in pairs]
    seen, dup = set(), set()
    for u in uids:
        if u in seen: dup.add(u)
        seen.add(u)
    if dup: issues.append(Issue("error", "duplicate_uid", f"duplicate UIDs: {sorted(dup)}"))
    for u, w in pairs:
        if not math.isfinite(w): issues.append(Issue("error", "non_finite", f"UID {u} weight is not finite"))
        elif w < 0: issues.append(Issue("error", "negative", f"UID {u} has negative weight {w}"))
        if u < 0: issues.append(Issue("error", "bad_uid", f"negative UID {u}"))
        if max_uid is not None and u > max_uid:
            issues.append(Issue("error", "uid_out_of_range", f"UID {u} exceeds subnet size {max_uid}"))
    total = sum(w for w in ws if math.isfinite(w))
    if total <= 0:
        issues.append(Issue("error", "zero_total", "weights sum to zero — nothing would be rewarded"))
    shares = [(u, w / total) for u, w in pairs if math.isfinite(w) and total > 0]
    shares_sorted = sorted(shares, key=lambda x: -x[1])
    top1 = shares_sorted[0][1] if shares_sorted else 0.0
    top5 = sum(s for _, s in shares_sorted[:5])
    hhi = sum(s * s for _, s in shares)
    eff = 1.0 / hhi if hhi else 0.0
    entropy = -sum(s * math.log2(s) for _, s in shares if s > 0)
    if shares_sorted and top1 > cap:
        issues.append(Issue("warn", "concentration",
            f"UID {shares_sorted[0][0]} takes {top1:.1%} of rewards (cap {cap:.0%})"))
    if hhi > hhi_warn:
        issues.append(Issue("warn", "hhi", f"HHI {hhi:.3f} — rewards behave like only {eff:.1f} equal miners"))
    if self_uid is not None and dict(pairs).get(self_uid, 0) > 0:
        issues.append(Issue("warn", "self_weight", f"validator's own UID {self_uid} receives weight"))
    zeros = sum(1 for w in ws if w == 0)
    if zeros: issues.append(Issue("info", "zeros", f"{zeros} zero-weight UIDs (dead slots in the vector)"))
    if abs(total - 1.0) > 1e-6 and total > 0:
        issues.append(Issue("info", "unnormalized", f"weights sum to {total:.6g}, not 1 — chain normalizes, shares shown are post-normalization"))
    churn = None
    if prev:
        cur, old = dict(shares), {}
        pt = sum(w for _, w in prev if math.isfinite(w)) or 1.0
        for u, w in prev: old[u] = old.get(u, 0) + w / pt
        keys = set(cur) | set(old)
        l1 = sum(abs(cur.get(k, 0) - old.get(k, 0)) for k in keys)
        movers = sorted(keys, key=lambda k: -abs(cur.get(k, 0) - old.get(k, 0)))[:5]
        churn = {"l1": round(l1, 6), "turnover": round(l1 / 2, 6),
                 "added": sorted(set(cur) - set(old)), "removed": sorted(set(old) - set(cur)),
                 "top_movers": [{"uid": k, "from": round(old.get(k, 0), 6), "to": round(cur.get(k, 0), 6)} for k in movers]}
        if l1 / 2 > churn_warn:
            issues.append(Issue("warn", "churn", f"{l1/2:.0%} of reward share moved vs previous vector — check this is intentional"))
    verdict = "FAIL" if any(i.level == "error" for i in issues) else \
              "WARN" if any(i.level == "warn" for i in issues) else "PASS"
    return Report(n=len(pairs), total=total, nonzero=len(pairs) - zeros, zeros=zeros,
        max_weight=max(ws) if ws else 0.0,
        max_uid=shares_sorted[0][0] if shares_sorted else None,
        top1_share=top1, top5_share=top5, hhi=hhi, effective_n=eff,
        gini=_gini([s for _, s in shares]), entropy_bits=entropy,
        issues=issues, churn=churn, verdict=verdict)

def cap_and_normalize(pairs, cap=0.20):
    """Iteratively cap any share at `cap`, redistributing excess pro-rata (water-filling)."""
    d = {u: max(w, 0.0) for u, w in pairs if math.isfinite(w)}
    total = sum(d.values())
    if total <= 0: raise ValueError("nothing to normalize")
    d = {u: w / total for u, w in d.items()}
    if cap * len([w for w in d.values() if w > 0]) < 1:
        raise ValueError(f"cap {cap} impossible with {len(d)} UIDs")
    for _ in range(100):
        over = {u: w - cap for u, w in d.items() if w > cap}
        if not over: break
        excess = sum(over.values())
        for u in over: d[u] = cap
        room = {u: w for u, w in d.items() if w < cap}
        base = sum(room.values()) or 1.0
        for u in room: d[u] += excess * (room[u] / base if base else 1 / len(room))
    s = sum(d.values())
    return sorted(((u, w / s) for u, w in d.items()), key=lambda x: x[0])

def simulate(pairs, pool=1.0):
    """Reward split for a pool (e.g. TAO per tempo) under these weights."""
    total = sum(w for _, w in pairs if math.isfinite(w) and w > 0) or 1.0
    return [{"uid": u, "share": w / total, "reward": pool * w / total}
            for u, w in sorted(pairs, key=lambda x: -x[1]) if w > 0]

def render_text(r: Report) -> str:
    lines = [f"WeightGuard verdict: {r.verdict}",
        f"UIDs {r.n} ({r.nonzero} nonzero, {r.zeros} zero)  sum {r.total:.6g}",
        f"Top UID {r.max_uid} share {r.top1_share:.2%}  top-5 {r.top5_share:.2%}",
        f"HHI {r.hhi:.4f}  effective miners {r.effective_n:.1f}  gini {r.gini:.3f}  entropy {r.entropy_bits:.2f} bits"]
    if r.churn:
        lines.append(f"Churn vs previous: turnover {r.churn['turnover']:.2%}  "
                     f"added {r.churn['added']}  removed {r.churn['removed']}")
    for i in r.issues:
        lines.append(f"[{i.level.upper()}] {i.code}: {i.message}")
    if not r.issues: lines.append("No issues found.")
    return "\n".join(lines)

def render_markdown(r: Report) -> str:
    rows = "\n".join(f"| {i.level} | `{i.code}` | {i.message} |" for i in r.issues) or "| ok | - | No issues |"
    return (f"# WeightGuard report — {r.verdict}\n\n"
        f"| Metric | Value |\n|---|---|\n| UIDs | {r.n} ({r.nonzero} nonzero) |\n"
        f"| Top share | {r.top1_share:.2%} (UID {r.max_uid}) |\n| Top-5 share | {r.top5_share:.2%} |\n"
        f"| HHI / effective miners | {r.hhi:.4f} / {r.effective_n:.1f} |\n| Gini | {r.gini:.3f} |\n\n"
        f"## Issues\n\n| Level | Code | Detail |\n|---|---|---|\n{rows}\n")
