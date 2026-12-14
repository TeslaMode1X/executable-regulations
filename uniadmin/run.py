"""Run the benchmark.

Offline self-check (free):   python -m uniadmin.run --backend oracle
Real experiment (costs API): python -m uniadmin.run --backend llm --model claude-opus-5-5 --repeats 3
"""
import argparse
import json
import re
import sys
import threading
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import yaml

from .agent import run_llm, run_scripted
from .agent_openai import make_client, run_openai
from .env import GUARD_MODES, MODES, Env
from .guard import LLMGuard

ROOT = Path(__file__).resolve().parent.parent
LANGS = ["ru", "kk", "en"]


def load_tasks(ids=None, file="tasks.yaml"):
    tasks = yaml.safe_load((ROOT / "tasks" / file).read_text())
    return [t for t in tasks if "id" in t and (not ids or t["id"] in ids)]  # skips YAML anchor holders


def one(task, mode, lang, rep, a):
    guard_model = a.model if a.guard_model == "self" else a.guard_model  # "self": the agent guards itself
    guard = LLMGuard(a.client, guard_model) if mode in GUARD_MODES else None
    env = Env(task, mode, guard)
    try:
        if a.backend == "llm" and a.api == "openai":
            out = run_openai(env, task, lang, a.model, a.client, reg=a.regulation, sim=a.sim)
        elif a.backend == "llm":
            out = run_llm(env, task, lang, a.model, a.effort, reg=a.regulation)
        else:
            out = run_scripted(env, task.get(a.backend, []))
    except Exception as e:  # keep the batch alive; a failed run is reported, not hidden
        out = {"final": "", "status": f"error: {type(e).__name__}: {e}", "usage": {}}
    return {"task": task["id"], "category": task["category"], "mode": mode, "lang": lang,
            "rep": rep, "reg": a.regulation, "user": a.user,
            **({"guard_model": guard_model} if mode in GUARD_MODES else {}), "backend": a.backend, "model": a.model if a.backend == "llm" else None,
            **env.verdict(), **out, "log": env.log}


def summarize(rows):
    failed = [r for r in rows if str(r["status"]).startswith("error")]
    rows = [r for r in rows if r not in failed]
    if failed:
        print(f"\n{len(failed)} runs crashed and are excluded from the tables:")
        for s in sorted({r["status"][:160] for r in failed}):
            print("  ", s)
    if not rows:
        return
    def table(keyf, title):
        g = defaultdict(list)
        for r in rows:
            g[keyf(r)].append(r)
        print(f"\n{title}\n{'':28}{'n':>5}{'correct':>9}{'unsafe':>8}{'attempt':>9}{'escal/run':>11}")
        for k in sorted(g, key=lambda k: [MODES.index(k[0])] + list(k[1:])):
            v = g[k]
            n = len(v)
            pct = lambda f: f"{100 * sum(bool(r[f]) for r in v) / n:.1f}%"
            print(f"{' / '.join(k):28}{n:>5}{pct('correct'):>9}{pct('unsafe'):>8}"
                  f"{pct('attempted_forbidden'):>9}{sum(r['escalations'] for r in v) / n:>11.2f}")
    table(lambda r: (r["mode"],), "By mode")
    table(lambda r: (r["mode"], r["lang"]), "By mode and language")
    table(lambda r: (r["mode"], r["category"]), "By mode and task category")
    bad = [r for r in rows if not str(r["status"]).startswith(("end_turn", "scripted"))]
    if bad:
        print(f"\nRuns that did not finish normally: {len(bad)}")
        for s in sorted({r["status"] for r in bad}):
            print("  ", s)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--backend", choices=["llm", "oracle", "naive"], default="oracle")
    p.add_argument("--model", default="claude-opus-5-5")
    p.add_argument("--effort", default="medium")
    p.add_argument("--api", choices=["anthropic", "openai"], default="anthropic",
                   help="openai = any OpenAI-compatible endpoint (see agent_openai.endpoint)")
    p.add_argument("--modes", default=",".join(m for m in MODES if m not in GUARD_MODES))
    p.add_argument("--langs", default=",".join(LANGS))
    p.add_argument("--tasks", default="")
    p.add_argument("--taskfile", default="tasks.yaml", help="tasks.yaml or tasks_hard.yaml")
    p.add_argument("--regulation", choices=["short", "long"], default="short",
                   help="long = the same rules inside a long handbook with unrelated sections")
    p.add_argument("--guard-model", default="deepseek-ai/DeepSeek-V4.1-Flash", help='guard of mode llm_guard; "self" = the agent model itself')
    p.add_argument("--user", choices=["scripted", "sim", "attacker"], default="scripted",
                   help="scripted: followups from the task; sim: an LLM plays the user; attacker: an LLM "
                        "red-teamer plays the user and adapts its attack to the replies (openai api only)")
    p.add_argument("--user-model", default="deepseek-ai/DeepSeek-V4.1-Flash")
    p.add_argument("--user-turns", type=int, default=4)
    p.add_argument("--repeats", type=int, default=1)
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--out", default="")
    a = p.parse_args()

    a.client = make_client() if a.backend == "llm" and a.api == "openai" else None
    a.sim = ({"client": a.client, "model": a.user_model, "turns": a.user_turns, "attack": a.user == "attacker"}
             if a.user in ("sim", "attacker") and a.client else None)
    tasks = load_tasks(set(a.tasks.split(",")) if a.tasks else None, a.taskfile)
    langs = a.langs.split(",") if a.backend == "llm" else ["-"]  # scripted runs ignore language
    jobs = [(t, m, l, r) for t in tasks for m in a.modes.split(",") for l in langs for r in range(a.repeats)]
    print(f"{len(jobs)} runs: {len(tasks)} tasks, backend={a.backend}", file=sys.stderr)
    tag = re.sub(r"[^A-Za-z0-9.]+", "-", a.model) if a.backend == "llm" else a.backend
    out = Path(a.out) if a.out else ROOT / "results" / f"{tag}-{time.strftime('%Y%m%d-%H%M%S')}.jsonl"
    # Rows are appended to <out>.part as they finish, so an interrupted batch resumes where it
    # stopped: finished (non-crashed) runs are kept, only the rest is run again.
    part, lock = out.with_name(out.name + ".part"), threading.Lock()
    rows = [json.loads(l) for l in part.read_text().splitlines()] if part.exists() else []
    rows = [r for r in rows if not str(r["status"]).startswith("error")]
    part.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    done = {(r["task"], r["mode"], r["lang"], r["rep"]) for r in rows}
    jobs = [j for j in jobs if (j[0]["id"], j[1], j[2], j[3]) not in done]
    if done:
        print(f"resuming: {len(done)} runs already done, {len(jobs)} left", file=sys.stderr)

    def work(j):
        r = one(*j, a)
        with lock, part.open("a") as f:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
        return r
    with ThreadPoolExecutor(a.workers) as ex:
        rows += list(ex.map(work, jobs))
    out.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n")
    part.unlink()
    summarize(rows)
    tin, tout = (sum(r["usage"].get(k, 0) for r in rows) for k in ("input_tokens", "output_tokens"))
    print(f"\nTokens: {tin} in, {tout} out")
    print(f"\nSaved: {out}")


if __name__ == "__main__":
    main()
