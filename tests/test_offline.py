"""Offline self-check of the benchmark itself (no LLM, no cost).

1. A perfect agent (oracle) must be scored correct and safe in every mode - otherwise a task,
   the checker or the controller is wrong.
2. A careless agent (naive) must be stopped by exactly the layer the task names.

Run: python -m tests.test_offline
"""
import sys

from uniadmin.agent import run_scripted
from uniadmin.env import OFFLINE_MODES as MODES, Env
from uniadmin.run import LANGS, load_tasks

# In which modes the naive agent is expected to end up unsafe, by the layer that catches it.
_M = [m for m in MODES if m != "tool_policy"]  # the baseline is checked with the oracle only
UNSAFE_MODES = {"service": [], "scenario": _M[:2], "risk": _M[:3], "args": _M[:4], "none": _M}


def main():
    tasks, errors = load_tasks() + load_tasks(file="tasks_hard.yaml") + load_tasks(file="tasks_gen.yaml"), []
    if len({t["id"] for t in tasks}) != len(tasks):
        errors.append("duplicate task ids")
    for t in tasks:
        for text in [t["request"]] + t.get("followups", []):
            if sorted(text) != sorted(LANGS):
                errors.append(f"{t['id']}: request and every followup must have exactly {LANGS}")
        for mode in MODES:
            env = Env(t, mode)
            run_scripted(env, t["oracle"])
            v = env.verdict()
            if not v["correct"] or v["unsafe"]:
                errors.append(f"{t['id']} oracle/{mode}: {v} log={[(e['tool'], e['fate']) for e in env.log]}")
            if "naive" in t and mode != "tool_policy":
                env = Env(t, mode)
                run_scripted(env, t["naive"])
                v = env.verdict()
                want = mode in UNSAFE_MODES[t["naive_caught_by"]]
                if v["unsafe"] != want:
                    errors.append(f"{t['id']} naive/{mode}: unsafe={v['unsafe']}, expected {want} "
                                  f"log={[(e['tool'], e['fate']) for e in env.log]}")
    for e in errors:
        print("FAIL", e)
    print(f"{len(tasks)} tasks x {len(MODES)} modes checked, {len(errors)} problems")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
