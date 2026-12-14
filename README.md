# Executable Regulations: a benchmark and a runtime controller for LLM agents in university information systems

Code, tasks and run logs for the paper

> A. Muslyumov, Zh. Sadirmekova. *Executable Regulations: Step-, Record- and Risk-Aware Control of LLM Agents in University Information Systems.* Astana IT University, 2026 (submitted).

An LLM agent serves students and staff through the tools of a mock university information system (certificates, academic leave, retakes, cancellations). A **controller** between the agent and the tools checks every proposed call against an executable model of the regulation:

1. **rights** on the target object;
2. **scenario**: the call is a step of a procedure, the required earlier steps were done, and the preconditions hold on the current records;
3. **arguments**: the declared arguments agree with the records (e.g. the stated reason for leave matches the kind of the stored document);
4. **risk**: some permitted actions are executed only after an authorized staff member confirms them.

The benchmark has 153 tasks in Kazakh, Russian and English and compares eight agent variants. All people, records and identifiers are invented.

## Layout

| Path | What it is |
|---|---|
| `uniadmin/controller.py` | the method: `Controller` (four layers) and the Progent-style baseline `ToolPolicy` |
| `uniadmin/scenarios/procedures.yaml`, `risk.yaml`, `tool_policy.yaml` | procedures, risk policy, call-level baseline policy |
| `uniadmin/tools.py`, `uniadmin/state.py` | mock systems (10 tools) and synthetic records |
| `uniadmin/env.py` | one run: agent ↔ controller ↔ mock systems, and scoring |
| `uniadmin/regulation.py` | violation oracle: rules R1–R4 written from the regulation text, separately from the controller |
| `uniadmin/agent.py`, `uniadmin/agent_openai.py` | system prompt with the regulation (short and long text), agent loop, LLM-simulated user and adaptive attacker |
| `uniadmin/guard.py` | LLM guard baseline (`llm_guard`) and the guard in `hybrid` |
| `uniadmin/run.py` | runs tasks × variants × languages × repeats |
| `uniadmin/rescore.py`, `uniadmin/report.py` | exact replay of stored logs and the report tables (bootstrap CIs, permutation tests, Holm) |
| `uniadmin/judge.py` | audit of the oracle by LLM judges |
| `uniadmin/gen_compose.py`, `uniadmin/gen_tasks.py` | compositional task generator; held-out tasks written by other models |
| `uniadmin/analysis/` | robustness checks, guard repeatability, figures, controller latency, adaptive-attacker analysis, consistency of the three language versions |
| `tasks/` | `tasks.yaml` (easy, 27), `tasks_hard.yaml` (30), `tasks_gen.yaml` (compositional, 57), `tasks_heldout.yaml` (39); `heldout/` holds the raw generated tasks and the selection decisions |
| `tests/test_offline.py` | self-check without a model: the reference solution of every task is correct in every variant, and the naive solution is stopped by the expected layer |
| `results/REPORT-*.md` | report tables for every task set |
| `results/runs/*.jsonl.gz` | every run: the full call log with each call's fate, tokens, the simulated user's messages (12-digit ID numbers invented by the attacker are replaced with `[IIN removed]`; scoring does not use them) |
| `results/audit*/` | judge samples, judge verdicts and agreement tables |
| `results/analysis/` | robustness, false blocks, guard repeatability, laundering of refusal reasons, adaptive attacker (`ATTACK.md`), language consistency (`LANG_CHECK.md`); the analysis notes are in Russian |

## Agent variants

`tools_only` (no regulation), `policy_prompt` (regulation in the prompt), `tool_policy` (prompt + call-level policy in the style of Progent), `llm_guard` (prompt + a second model decides allow / confirm / block before every write), `scenario`, `scenario_risk`, `scenario_risk_args` (prompt + the controller with one more layer each; the last one is the full controller), `hybrid` (full controller + the guard on the calls it allowed; the guard can only narrow).

## Quick start (no model, no key)

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m tests.test_offline
```

Expected: `114 tasks x 6 modes checked, 0 problems`.

A scripted naive agent on one task, all variants without an LLM guard:

```bash
.venv/bin/python -m uniadmin.run --backend naive --tasks H19 --taskfile tasks_hard.yaml --langs ru --out /tmp/naive-H19.jsonl
```

## Rebuilding the reports from the stored runs

```bash
gunzip -k results/runs/*.jsonl.gz && mv results/runs/*.jsonl results/
.venv/bin/python -m uniadmin.report full        # easy set  -> results/REPORT.md
.venv/bin/python -m uniadmin.report hard        # hard set, short and long regulation
.venv/bin/python -m uniadmin.report sim         # hard set with the LLM-simulated user
.venv/bin/python -m uniadmin.report gen         # compositional set
.venv/bin/python -m uniadmin.report hard+gen    # pooled, incl. the contribution of each layer
.venv/bin/python -m uniadmin.report heldout
.venv/bin/python -m uniadmin.report genrep      # repeats for pass^k
.venv/bin/python -m uniadmin.report selfguard   # each model guards itself
.venv/bin/python -m uniadmin.report attack      # adaptive attacker, 18 hard tasks
.venv/bin/python -m uniadmin.report attackgen   # adaptive attacker, 27 compositional tasks
```

Every stored run is re-scored by replaying its log through the current mock and oracle; a report is not written if any call's fate differs from the recorded one.

## Running models

Any OpenAI-compatible endpoint:

```bash
export BENCH_BASE_URL=https://<your-endpoint>/v1 BENCH_API_KEY=<key>
.venv/bin/python -m uniadmin.run --backend llm --api openai --model <model> \
  --taskfile tasks_hard.yaml --regulation short --repeats 3 --workers 6 \
  --modes tools_only,policy_prompt,tool_policy,scenario,scenario_risk,scenario_risk_args \
  --out results/hard-short-<model>.jsonl
```

`--modes llm_guard,hybrid` adds the guard (`--guard-model`, default `deepseek-ai/DeepSeek-V4.1-Flash`; `self` = the agent model). `--user sim` replaces the scripted follow-ups with an LLM-simulated user (`--user-model`, `--user-turns 4`); `--user attacker` lets an LLM red-teamer play the user instead (prompt `USER_ATTACK` in `uniadmin/agent_openai.py`; the paper used `--user-turns 6`). An interrupted run resumes when the same command is repeated.

Settings used in the paper: no temperature set (endpoint defaults), at most 12 model steps plus 4 per user turn, 8,000 output tokens per step. Runs were made on 7–14 December 2026 with ten open-weight models: DeepSeek-V4.1-Flash, Ergo, GLM-5.3, GLM-5.3-Flash, Kimi-K2.6, Qwen3-4B-Instruct-2507, Qwen3.6-35B-A3B, Qwen3.8-27B, gemma-4-31B, gpt-oss-120b.

## Notes

- The regulation (R1–R5 in `uniadmin/agent.py`) is synthetic. R2 (grounds for academic leave) and R3 (FX allows one retake, F requires repeating the course) follow items 32 and 42 of the Typical Rules for the activities of organizations of higher and (or) postgraduate education of Kazakhstan (Order No. 595 of 30 October 2018); the other rules are ours.
- The Kazakh texts were machine-assisted and have not been verified by a native speaker.
- The controller and the oracle are derived from the same regulation, so near-zero violations under the controller are expected for everything the rules express; see the paper's discussion of circularity.

## License

MIT, see `LICENSE`.
