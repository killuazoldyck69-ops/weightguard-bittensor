"""weightguard CLI — run before every set_weights, or in CI on every PR."""
import argparse, json, sys
from .core import load_weights, analyze, cap_and_normalize, simulate, render_text, render_markdown

def _read(path):
    return sys.stdin.read() if path == "-" else open(path).read()

def main(argv=None):
    p = argparse.ArgumentParser(prog="weightguard", description="Pre-flight checks for Bittensor validator weights")
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("check", "fix", "simulate"):
        s = sub.add_parser(name); s.add_argument("file", help="weights JSON/CSV, or - for stdin")
        s.add_argument("--cap", type=float, default=0.20, help="max share per UID (default 0.20)")
    c = sub.choices["check"]
    c.add_argument("--prev", help="previous weights file, for churn")
    c.add_argument("--max-uid", type=int); c.add_argument("--self-uid", type=int)
    c.add_argument("--json", action="store_true"); c.add_argument("--markdown", action="store_true")
    c.add_argument("--strict", action="store_true", help="exit 1 on warnings too (CI gate)")
    sub.choices["simulate"].add_argument("--pool", type=float, default=1.0, help="reward pool, e.g. TAO per tempo")
    a = p.parse_args(argv)
    pairs = load_weights(_read(a.file))
    if a.cmd == "fix":
        fixed = cap_and_normalize(pairs, a.cap)
        print(json.dumps({"uids": [u for u, _ in fixed], "weights": [round(w, 8) for _, w in fixed]}, indent=2))
        return 0
    if a.cmd == "simulate":
        for r in simulate(pairs, a.pool):
            print(f"UID {r['uid']:>4}  {r['share']:7.2%}  {r['reward']:.6f}")
        return 0
    prev = load_weights(_read(a.prev)) if a.prev else None
    r = analyze(pairs, max_uid=a.max_uid, self_uid=a.self_uid, prev=prev, cap=a.cap)
    print(json.dumps(r.to_dict(), indent=2, default=str) if a.json
          else render_markdown(r) if a.markdown else render_text(r))
    if r.verdict == "FAIL" or (a.strict and r.verdict == "WARN"): return 1
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
