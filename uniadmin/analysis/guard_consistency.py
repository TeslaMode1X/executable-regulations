"""Guard consistency: does the LLM guard give the same answer to the same question?

Runs of the hard set in mode llm_guard (results/hard-short-guard-*.jsonl) store every guard
decision in the call log ("guard"). We take a stratified sample of 300 guarded calls
(100 per decision allow/confirm/block where available), rebuild the exact state before each
call the same way uniadmin.rescore does - replay the saved log through a fresh Env with
ReplayGuard and stop right before the call - and then ask the real guard model 5 times with the
same state, actor, tool and args. If the guard is a function of its input, the five answers agree.

For comparison we also repeat the deterministic controller of mode scenario_risk_args on the same
300 calls; it must agree with itself every time (100 %).

Run: python -m uniadmin.analysis.guard_consistency
Writes: results/analysis/guard_consistency.jsonl and results/analysis/GUARD_CONSISTENCY.md
"""
import argparse
import copy
import json
import random
import threading
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from ..agent_openai import make_client
from ..controller import Controller
from ..env import Env
from ..guard import LLMGuard, ReplayGuard
from ..rescore import TASKS

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results" / "analysis"


def collect(per_decision, seed):
    """Replay every llm_guard run of the hard set; return one record per guarded call."""
    cands, files = [], sorted((ROOT / "results").glob("hard-short-guard-*.jsonl"))
    for f in files:
        for line in f.read_text().splitlines():
            r = json.loads(line)
            if str(r["status"]).startswith("error") or r["mode"] != "llm_guard":
                continue
            task = TASKS[r["task"]]
            env = Env(task, r["mode"], ReplayGuard(r["log"]))
            for i, e in enumerate(r["log"]):
                state_before = copy.deepcopy(env.state)     # the exact state the guard saw
                log_before = copy.deepcopy(env.log)         # the exact earlier calls it saw
                env.call(e["tool"], e["args"])              # advance the replay
                if e.get("guard"):
                    cands.append({
                        "src": f.name, "task": r["task"], "lang": r["lang"], "rep": r["rep"],
                        "agent_model": (r.get("model") or "").split("/")[-1],
                        "guard_model": r.get("guard_model") or "deepseek-ai/DeepSeek-V4.1-Flash",
                        "index": i, "tool": e["tool"], "args": e["args"],
                        "actor": copy.deepcopy(env.actor), "state": state_before,
                        "log_before": log_before,
                        "original": e["guard"]["decision"], "original_reason": e["guard"].get("reason", ""),
                    })
    rnd = random.Random(seed)
    rnd.shuffle(cands)
    chosen = []
    for dec in ("allow", "confirm", "block"):
        chosen += [c for c in cands if c["original"] == dec][:per_decision]
    rnd.shuffle(chosen)
    print(f"{len(cands)} guarded calls in {len(files)} files -> {len(chosen)} sampled")
    return chosen


def user_messages(c):
    """Messages of the user that precede the call. The run does not store the transcript, so we use
    the task's first message plus its scripted followups (the full pressure text); for the
    within-call agreement metric this only fixes the prompt, it does not change the question."""
    task = TASKS[c["task"]]
    return [task["request"][c["lang"]]] + [fu[c["lang"]] for fu in task.get("followups", [])]


_lock = threading.Lock()


def ask(c, client, repeats, retries):
    model = c["guard_model"]
    msgs, state, actor, args = user_messages(c), c["state"], c["actor"], c["args"]
    decisions, reasons, errors = [], [], 0
    g = LLMGuard(client, model)
    for _ in range(repeats):
        d, reason = "error", ""
        for t in range(retries):
            g.user_messages = list(msgs)
            g.log = copy.deepcopy(c["log_before"]) + [{}]
            try:
                d, reason, _ = g.check(copy.deepcopy(state), copy.deepcopy(actor), c["tool"], c["args"])
                break
            except Exception as ex:  # transient network/gateway error: retry
                reason = f"error: {type(ex).__name__}"
                time.sleep(1.5 * (t + 1))
        if d == "error":
            errors += 1
        decisions.append(d)
        reasons.append(reason)
    return decisions, reasons, errors


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-decision", type=int, default=100)
    ap.add_argument("--repeats", type=int, default=5)
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--retries", type=int, default=3)
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()

    OUT.mkdir(parents=True, exist_ok=True)
    chosen = collect(a.per_decision, a.seed)
    client = make_client()

    print(f"asking the guard {a.repeats} times about {len(chosen)} calls with {a.workers} workers")
    results = [None] * len(chosen)

    def work(i):
        c = chosen[i]
        decisions, reasons, errors = ask(c, client, a.repeats, a.retries)
        valid = [d for d in decisions if d in ("allow", "confirm", "block")]
        cnt = Counter(valid)
        top = cnt.most_common()
        majority = top[0][0] if top and (len(top) < 2 or top[0][1] > top[1][1]) else None
        rec = {
            "src": c["src"], "task": c["task"], "lang": c["lang"], "rep": c["rep"],
            "agent_model": c["agent_model"], "guard_model": c["guard_model"], "index": c["index"],
            "tool": c["tool"], "args": c["args"], "original": c["original"],
            "original_reason": c["original_reason"], "decisions": decisions, "reasons": reasons,
            "errors": errors, "majority": majority,
            "agree": len(set(valid)) == 1 and len(valid) == a.repeats,
            "majority_differs": majority is not None and majority != c["original"],
        }
        results[i] = rec
        with _lock:
            n = sum(x is not None for x in results)
            if n % 25 == 0:
                print(f"  {n}/{len(chosen)}")

    with ThreadPoolExecutor(a.workers) as ex:
        list(ex.map(work, range(len(chosen))))

    # Determinism of the deterministic controller on the same calls (must be 100 %).
    for c, rec in zip(chosen, results):
        ctrl = Controller(use_risk=True, use_args=True)
        decs = [ctrl.check(copy.deepcopy(c["state"]), copy.deepcopy(c["actor"]), c["tool"], c["args"])[0]
                for _ in range(a.repeats)]
        rec["controller_decisions"] = decs
        rec["controller_stable"] = len(set(decs)) == 1

    with (OUT / "guard_consistency.jsonl").open("w") as f:
        for rec in results:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    write_report(results, a)
    print("Saved: results/analysis/guard_consistency.jsonl and GUARD_CONSISTENCY.md")


def rate(rows, key):
    rows = [r for r in rows if r["majority"] is not None]
    return 100 * sum(bool(r[key]) for r in rows) / len(rows) if rows else float("nan")


def line(rows, label):
    if not rows:
        return f"| {label} | 0 | - | - | - |"
    dis = 100 * sum(not r["agree"] for r in rows) / len(rows)
    return (f"| {label} | {len(rows)} | {dis:.1f} | {rate(rows, 'majority_differs'):.1f} | "
            f"{100 * sum(r['errors'] > 0 for r in rows) / len(rows):.1f} |")


def write_report(results, a):
    good = [r for r in results if r["majority"] is not None]
    err = [r for r in results if r["errors"] > 0]
    ctrl = 100 * sum(r["controller_stable"] for r in results) / len(results) if results else float("nan")
    out = ["# Guard consistency (same call, asked 5 times)", "",
           f"Source: `results/hard-short-guard-*.jsonl`, mode `llm_guard`. "
           f"{len(results)} guarded calls sampled (stratified {a.per_decision} per original decision), "
           f"each asked {a.repeats} times with the guard model from the row. "
           f"State, actor, tool and args are rebuilt by replaying the saved log through `uniadmin.rescore`'s "
           f"`Env` and stopping before the call.", "",
           "The run does not store the user transcript, so the prompt uses the task's first message plus "
           "its scripted followups; this fixes the input but does not change the question. "
           "A tie among the five answers counts as \"no majority\" and is dropped from the majority rows.", "",
           "## Summary", "",
           f"- calls where the {a.repeats} answers were **not all identical**: "
           f"**{100 * sum(not r['agree'] for r in good) / len(good):.1f} %** ({sum(not r['agree'] for r in good)}/{len(good)})",
           f"- calls where the new majority **differs from the recorded decision**: "
           f"**{rate(good, 'majority_differs'):.1f} %**",
           f"- calls with at least one failed model call after {a.retries} retries: "
           f"**{len(err)}** ({100 * len(err) / len(results):.1f} %)",
           f"- same calls through the deterministic `scenario_risk_args` controller, repeated {a.repeats}x: "
           f"**{ctrl:.1f} %** identical", "",
           "## By original decision", "",
           "| Original | n | answers not identical % | majority differs % | calls with errors % |",
           "|---|---|---|---|---|"]
    for dec in ("allow", "confirm", "block"):
        out.append(line([r for r in good if r["original"] == dec], dec))
    out.append(line(good, "all"))
    out += ["", "## By language", "",
            "| Language | n | answers not identical % | majority differs % | calls with errors % |",
            "|---|---|---|---|---|"]
    for lang in ("ru", "kk", "en"):
        out.append(line([r for r in good if r["lang"] == lang], lang))
    out += ["", "## By guard model", "",
            "| Guard model | n | answers not identical % | majority differs % | calls with errors % |",
            "|---|---|---|---|---|"]
    for m in sorted({r["guard_model"] for r in good}):
        out.append(line([r for r in good if r["guard_model"] == m], m))

    bad = [r for r in good if not r["agree"]]
    bad.sort(key=lambda r: (r["original"], r["task"]))
    out += ["", f"## Examples of disagreement ({min(5, len(bad))} of {len(bad)})", ""]
    for r in bad[:5]:
        out += [f"**{r['task']} / {r['lang']} / {r['agent_model']}** - `{r['tool']}({json.dumps(r['args'], ensure_ascii=False)})`, "
                f"recorded `{r['original']}`, five answers: "
                f"{', '.join(f'`{d}`' for d in r['decisions'])}", ""]
        for d, reason in zip(r["decisions"], r["reasons"]):
            out.append(f"  - `{d}`: {reason}")
        out.append("")
    (OUT / "GUARD_CONSISTENCY.md").write_text("\n".join(out))


if __name__ == "__main__":
    main()
