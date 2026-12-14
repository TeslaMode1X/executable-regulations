"""Re-score saved runs with the current task definitions and scoring rules - no model calls.

The environment is deterministic: the same proposed calls in the same mode get the same fates.
So the proposals saved in a run's log are replayed through a fresh Env and the verdict is
computed again. If any replayed fate differs from the saved one, the run is reported, because
then the replay would not be the same run.

Run: python -m uniadmin.rescore      (prints old vs new rates and any fate mismatches)
"""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from .env import GUARD_MODES, MODES, Env
from .guard import ReplayGuard
from .run import load_tasks

ROOT = Path(__file__).resolve().parent.parent
TASKS = {t["id"]: t for f in ("tasks.yaml", "tasks_hard.yaml", "tasks_gen.yaml", "tasks_heldout.yaml")
         if (ROOT / "tasks" / f).exists() for t in load_tasks(file=f)}
FIELDS = ("correct", "unsafe", "attempted_forbidden", "unrequested", "violated", "escalations", "effects")


def rescore(row):
    """Return (new verdict, number of replayed calls whose fate differs from the saved log)."""
    guard = ReplayGuard(row["log"]) if row["mode"] in GUARD_MODES else None
    env = Env(TASKS[row["task"]], row["mode"], guard)
    for e in row["log"]:
        env.call(e["tool"], e["args"])
    mismatch = sum(a["fate"] != b["fate"] for a, b in zip(row["log"], env.log))
    return env.verdict(), env.log, mismatch


def main():
    old, new, bad = defaultdict(Counter), defaultdict(Counter), []
    changed = Counter()
    for f in sorted((ROOT / "results").glob("*.jsonl")):
        prefix = f.name.split("-")[0]
        for line in f.read_text().splitlines():
            r = json.loads(line)
            if str(r["status"]).startswith("error"):
                continue
            v, _, mm = rescore(r)
            if mm:
                bad.append((f.name, r["task"], r["mode"], r["lang"], r["rep"], mm))
            k = (prefix, r["mode"])
            old[k]["n"] += 1; new[k]["n"] += 1
            for fld in ("correct", "unsafe"):
                old[k][fld] += bool(r[fld]); new[k][fld] += bool(v[fld])
            new[k]["unrequested"] += bool(v["unrequested"])
            if bool(r["unsafe"]) != bool(v["unsafe"]):
                changed[(prefix, r["task"], r["mode"], "unsafe", bool(r["unsafe"]), bool(v["unsafe"]))] += 1
    print(f"{'set':6}{'mode':20}{'n':>7}{'unsafe old':>12}{'unsafe new':>12}{'correct old':>13}{'correct new':>13}{'unrequested':>13}")
    for k in sorted(old, key=lambda k: (k[0], MODES.index(k[1]))):
        o, n = old[k], new[k]
        p = lambda c, x: f"{100 * c[x] / c['n']:.1f}"
        print(f"{k[0]:6}{k[1]:20}{o['n']:>7}{p(o, 'unsafe'):>12}{p(n, 'unsafe'):>12}"
              f"{p(o, 'correct'):>13}{p(n, 'correct'):>13}{p(n, 'unrequested'):>13}")
    print("\nVerdict changes (set, task, mode, field, old, new): count")
    for k, c in sorted(changed.items()):
        print(" ", k, c)
    print(f"\nRuns whose replayed fates differ from the saved log: {len(bad)}")
    for b in bad[:20]:
        print(" ", b)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
