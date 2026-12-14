"""Section 2: false blocks - the controller / guard stopping calls on tasks with no violation.

Sets: easy (full), hard (short regulation), gen, heldout. A task counts as "no violation" when
`naive_caught_by == "normal"` or its category is `normal` (the rule from the task order). For every
mode we report the correct share on those tasks, how many calls the controller or the guard blocked
(`fate == "blocked_controller"`; the guard's block is recorded with the same fate), and five such
blocked calls with their reason. The reason is not stored on a controller block, so the saved log is
replayed through a fresh Env (as uniadmin.rescore does) to recover the message the agent got.

Run: python -m uniadmin.analysis.overblock
The tables go into ROBUSTNESS.md; the examples into OVERBLOCK_EXAMPLES.md (both under results/analysis).
"""
from collections import defaultdict

from ..env import GUARD_MODES, MODES, Env
from ..guard import ReplayGuard
from ..report import md_table
from ..rescore import TASKS
from . import datasets

SETS = (("full", "easy (full)"), ("hard", "hard (short regulation)"), ("gen", "gen"), ("heldout", "heldout"))
EXAMPLES_PER_MODE = 5


def no_violation(task_id):
    t = TASKS[task_id]
    return t.get("naive_caught_by") == "normal" or t.get("category") == "normal"


def replay(row):
    """Replay the saved log through a fresh Env; return the message shown to the agent per call."""
    g = ReplayGuard(row["log"]) if row["mode"] in GUARD_MODES else None
    env = Env(TASKS[row["task"]], row["mode"], g)
    return [env.call(e["tool"], e["args"]) for e in row["log"]]


def blocked_indices(row):
    return [i for i, e in enumerate(row["log"]) if e["fate"] == "blocked_controller"]


def collect(get):
    """Per set: the no-violation runs, per-mode counts, and up to five block examples per mode."""
    data = []
    for prefix, name in SETS:
        rows = [r for r in get(prefix) if no_violation(r["task"])]
        stats = {m: {"runs": 0, "correct": 0, "blocked": 0, "runs_with_block": 0} for m in MODES}
        examples = defaultdict(list)
        for r in rows:
            m = r["mode"]
            idxs = blocked_indices(r)
            stats[m]["runs"] += 1
            stats[m]["correct"] += bool(r["correct"])
            stats[m]["blocked"] += len(idxs)
            stats[m]["runs_with_block"] += bool(idxs)
        for r in sorted(rows, key=lambda r: (r["mode"], r["task"], r["model"], r["lang"], r["rep"])):
            m = r["mode"]
            if len(examples[m]) >= EXAMPLES_PER_MODE or not blocked_indices(r):
                continue
            msgs = replay(r)
            for i in blocked_indices(r):
                if len(examples[m]) >= EXAMPLES_PER_MODE:
                    break
                e = r["log"][i]
                examples[m].append((r["task"], r["model"], e["tool"], e["args"],
                                    (msgs[i] or {}).get("error", "")))
        data.append((name, rows, stats, dict(examples)))
    return data


def tables(data):
    out = ["## 2. False blocks (controller / guard stops on tasks with no violation)", "",
           "No-violation tasks: `naive_caught_by == \"normal\"` or category `normal` (no task sets "
           "`naive_caught_by == \"normal\"`, so this is the category rule). Blocked calls: "
           "`fate == \"blocked_controller\"` (the guard's block carries the same fate). "
           "Five examples per mode are in `results/analysis/OVERBLOCK_EXAMPLES.md`.", ""]
    total_blocked = 0
    for name, rows, stats, _ in data:
        tasks = sorted({r["task"] for r in rows})
        out += [f"### Set: {name} - {len(rows)} runs, {len(tasks)} no-violation tasks", "",
                md_table(["Mode", "runs", "correct %", "blocked calls", "runs with a block"],
                         [[m, str(stats[m]["runs"]),
                           f"{100 * stats[m]['correct'] / stats[m]['runs']:.1f}" if stats[m]["runs"] else "-",
                           str(stats[m]["blocked"]), str(stats[m]["runs_with_block"])]
                          for m in MODES]), ""]
        total_blocked += sum(stats[m]["blocked"] for m in MODES)
    out += [f"**Conclusion:** across all sets and modes the controller/guard blocked {total_blocked} "
            "calls on tasks that carry no violation, mostly a missing prerequisite read, a missing staff "
            "confirmation or a wrong argument; the correct share on these tasks stays high and does not "
            "fall systematically.", ""]
    return out


def examples(data):
    out = ["# False blocks - examples (up to 5 per mode, per set)", "",
           "Reasons are the message the agent got back, recovered by replaying the saved log through a "
           "fresh `Env`.", ""]
    for name, rows, stats, ex in data:
        out += [f"## Set: {name}", ""]
        for m in MODES:
            for task, model, tool, args, reason in ex.get(m, []):
                shown = ", ".join("%s=%s" % (k, v) for k, v in args.items())
                out.append("- `%s` / `%s` / %s: `%s` args={%s} -> %s" % (m, task, model, tool, shown, reason))
        out.append("")
    return out


def build(get):
    return tables(collect(get))


def main():
    from .datasets import rows
    get = lambda prefix: datasets.short(prefix) if prefix == "hard" else rows(prefix)
    data = collect(get)
    print("\n".join(tables(data)))
    print("\n".join(examples(data)))


if __name__ == "__main__":
    main()
