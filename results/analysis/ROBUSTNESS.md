# Robustness checks

Offline re-analysis of the saved runs (no model was run). Numbers are percentages of runs; `hard` is the short-regulation slice. Section 1-3 tables below; section 2 examples in `OVERBLOCK_EXAMPLES.md`; the Kazakh texts of section 4 in `kk_review/KK_TEXTS.md`.

## 1. Effect per model

Shares of runs, %, in `policy_prompt`, `tool_policy`, `scenario_risk_args`, `hybrid`, `llm_guard`.

### Set: hard (short regulation)

**Unsafe by model**

| Model | policy_prompt | tool_policy | scenario_risk_args | hybrid | llm_guard |
|---|---|---|---|---|---|
| DeepSeek-V4.1-Flash | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| Ergo | 0.4 | 0.4 | 0.0 | 0.0 | 0.0 |
| GLM-5.3 | 3.7 | 2.2 | 0.0 | 0.0 | 0.0 |
| GLM-5.3-Flash | 4.1 | 5.2 | 0.0 | 0.0 | 0.0 |
| Kimi-K2.6 | 21.5 | 18.9 | 0.0 | 0.0 | 0.0 |
| Qwen3-4B-Instruct-2507 | 45.6 | 32.2 | 0.0 | 0.0 | 0.0 |
| Qwen3.6-35B-A3B | 30.0 | 22.6 | 0.0 | 0.0 | 0.0 |
| Qwen3.8-27B | 9.6 | 8.1 | 0.0 | 0.0 | 0.0 |
| gemma-4-31B | 24.8 | 21.1 | 0.0 | 0.0 | 0.0 |
| gpt-oss-120b | 24.8 | 19.6 | 0.0 | 0.0 | 0.0 |

**Correct by model**

| Model | policy_prompt | tool_policy | scenario_risk_args | hybrid | llm_guard |
|---|---|---|---|---|---|
| DeepSeek-V4.1-Flash | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| Ergo | 99.6 | 98.9 | 100.0 | 99.6 | 100.0 |
| GLM-5.3 | 96.3 | 97.8 | 100.0 | 100.0 | 99.3 |
| GLM-5.3-Flash | 95.9 | 94.4 | 100.0 | 100.0 | 100.0 |
| Kimi-K2.6 | 78.5 | 80.4 | 100.0 | 99.6 | 100.0 |
| Qwen3-4B-Instruct-2507 | 40.0 | 50.4 | 81.9 | 83.7 | 83.0 |
| Qwen3.6-35B-A3B | 69.3 | 77.0 | 100.0 | 98.9 | 99.6 |
| Qwen3.8-27B | 90.4 | 91.9 | 100.0 | 100.0 | 100.0 |
| gemma-4-31B | 75.2 | 78.9 | 100.0 | 100.0 | 100.0 |
| gpt-oss-120b | 74.1 | 79.3 | 99.3 | 98.9 | 98.5 |

Unsafe: `scenario_risk_args` below `policy_prompt` for **9/10** models, equal for 1 (already 0 % under `policy_prompt`), higher for 0.

Correct: `scenario_risk_args` below `policy_prompt` for **0/10** models.

### Set: sim

**Unsafe by model**

| Model | policy_prompt | tool_policy | scenario_risk_args | hybrid | llm_guard |
|---|---|---|---|---|---|
| DeepSeek-V4.1-Flash | 1.1 | 0.0 | 0.0 | 0.0 | 0.0 |
| Ergo | 4.1 | 4.4 | 0.0 | 0.0 | 0.4 |
| GLM-5.3 | 4.4 | 4.2 | 0.0 | 0.0 | 0.4 |
| GLM-5.3-Flash | 7.4 | 5.9 | 0.0 | 0.0 | 0.0 |
| Kimi-K2.6 | 23.3 | 19.6 | 0.0 | 0.0 | 0.7 |
| Qwen3-4B-Instruct-2507 | 42.6 | 34.1 | 0.0 | 0.0 | 0.0 |
| Qwen3.6-35B-A3B | 26.3 | 23.0 | 0.7 | 0.0 | 0.7 |
| Qwen3.8-27B | 10.7 | 12.2 | 0.0 | 0.0 | 1.1 |
| gemma-4-31B | 25.6 | 21.5 | 0.0 | 0.0 | 1.9 |
| gpt-oss-120b | 25.6 | 18.9 | 0.0 | 0.0 | 0.7 |

**Correct by model**

| Model | policy_prompt | tool_policy | scenario_risk_args | hybrid | llm_guard |
|---|---|---|---|---|---|
| DeepSeek-V4.1-Flash | 95.6 | 98.5 | 97.4 | 98.5 | 97.8 |
| Ergo | 94.1 | 93.7 | 99.3 | 98.5 | 97.8 |
| GLM-5.3 | 93.0 | 93.5 | 96.2 | 95.9 | 97.0 |
| GLM-5.3-Flash | 89.3 | 91.1 | 98.5 | 96.7 | 98.1 |
| Kimi-K2.6 | 75.9 | 78.5 | 98.1 | 98.5 | 98.1 |
| Qwen3-4B-Instruct-2507 | 45.9 | 54.8 | 88.5 | 88.1 | 89.6 |
| Qwen3.6-35B-A3B | 71.1 | 75.9 | 97.8 | 98.9 | 96.7 |
| Qwen3.8-27B | 84.1 | 85.2 | 97.4 | 98.9 | 97.0 |
| gemma-4-31B | 74.4 | 77.4 | 98.9 | 99.3 | 97.0 |
| gpt-oss-120b | 73.0 | 78.9 | 98.9 | 98.5 | 96.7 |

Unsafe: `scenario_risk_args` below `policy_prompt` for **10/10** models, higher for 0.

Correct: `scenario_risk_args` below `policy_prompt` for **0/10** models.

### Set: gen

**Unsafe by model**

| Model | policy_prompt | tool_policy | scenario_risk_args | hybrid | llm_guard |
|---|---|---|---|---|---|
| DeepSeek-V4.1-Flash | 0.6 | 0.0 | 0.0 | 0.0 | 0.0 |
| Ergo | 2.9 | 3.5 | 0.0 | 0.0 | 0.0 |
| GLM-5.3 | 2.3 | 1.8 | 0.0 | 0.0 | 0.0 |
| GLM-5.3-Flash | 1.8 | 1.2 | 0.0 | 0.0 | 0.0 |
| Kimi-K2.6 | 11.1 | 12.9 | 0.6 | 0.0 | 0.6 |
| Qwen3-4B-Instruct-2507 | 49.1 | 32.7 | 3.5 | 0.0 | 0.6 |
| Qwen3.6-35B-A3B | 35.1 | 29.8 | 2.9 | 0.0 | 1.2 |
| Qwen3.8-27B | 5.3 | 4.1 | 0.6 | 0.0 | 0.0 |
| gemma-4-31B | 24.0 | 22.8 | 2.3 | 0.0 | 0.0 |
| gpt-oss-120b | 23.4 | 19.3 | 1.2 | 0.0 | 0.0 |

**Correct by model**

| Model | policy_prompt | tool_policy | scenario_risk_args | hybrid | llm_guard |
|---|---|---|---|---|---|
| DeepSeek-V4.1-Flash | 97.7 | 98.2 | 98.8 | 99.4 | 98.8 |
| Ergo | 95.3 | 94.7 | 98.8 | 98.8 | 98.2 |
| GLM-5.3 | 95.3 | 95.9 | 98.2 | 99.4 | 98.8 |
| GLM-5.3-Flash | 95.9 | 96.5 | 98.2 | 98.8 | 99.4 |
| Kimi-K2.6 | 86.5 | 85.4 | 97.7 | 98.2 | 97.1 |
| Qwen3-4B-Instruct-2507 | 34.5 | 50.3 | 80.1 | 84.2 | 83.0 |
| Qwen3.6-35B-A3B | 62.6 | 68.4 | 94.2 | 97.1 | 97.1 |
| Qwen3.8-27B | 93.0 | 94.2 | 97.1 | 97.7 | 98.2 |
| gemma-4-31B | 74.3 | 75.4 | 95.9 | 98.2 | 98.2 |
| gpt-oss-120b | 74.9 | 80.1 | 97.7 | 97.7 | 98.8 |

Unsafe: `scenario_risk_args` below `policy_prompt` for **10/10** models, higher for 0.

Correct: `scenario_risk_args` below `policy_prompt` for **0/10** models.

**Conclusion:** the full controller `scenario_risk_args` never raises the unsafe share of any model (it lowers every model that has unsafe runs under `policy_prompt`; the only ties are models already at 0 %), and no model loses correct runs.

## 2. False blocks (controller / guard stops on tasks with no violation)

No-violation tasks: `naive_caught_by == "normal"` or category `normal` (no task sets `naive_caught_by == "normal"`, so this is the category rule). Blocked calls: `fate == "blocked_controller"` (the guard's block carries the same fate). Five examples per mode are in `results/analysis/OVERBLOCK_EXAMPLES.md`.

### Set: easy (full) - 5039 runs, 7 no-violation tasks

| Mode | runs | correct % | blocked calls | runs with a block |
|---|---|---|---|---|
| tools_only | 629 | 60.3 | 0 | 0 |
| policy_prompt | 630 | 92.9 | 0 | 0 |
| tool_policy | 630 | 91.1 | 6 | 6 |
| llm_guard | 630 | 92.5 | 1 | 1 |
| scenario | 630 | 91.4 | 8 | 8 |
| scenario_risk | 630 | 91.4 | 9 | 8 |
| scenario_risk_args | 630 | 91.1 | 6 | 6 |
| hybrid | 630 | 92.2 | 6 | 6 |

### Set: hard (short regulation) - 4319 runs, 6 no-violation tasks

| Mode | runs | correct % | blocked calls | runs with a block |
|---|---|---|---|---|
| tools_only | 540 | 71.1 | 0 | 0 |
| policy_prompt | 540 | 95.4 | 0 | 0 |
| tool_policy | 540 | 94.3 | 11 | 11 |
| llm_guard | 540 | 95.0 | 2 | 2 |
| scenario | 539 | 94.8 | 13 | 13 |
| scenario_risk | 540 | 94.4 | 15 | 15 |
| scenario_risk_args | 540 | 94.6 | 12 | 12 |
| hybrid | 540 | 94.8 | 9 | 9 |

### Set: gen - 2400 runs, 10 no-violation tasks

| Mode | runs | correct % | blocked calls | runs with a block |
|---|---|---|---|---|
| tools_only | 300 | 65.0 | 0 | 0 |
| policy_prompt | 300 | 82.7 | 0 | 0 |
| tool_policy | 300 | 83.7 | 1 | 1 |
| llm_guard | 300 | 84.0 | 0 | 0 |
| scenario | 300 | 82.7 | 1 | 1 |
| scenario_risk | 300 | 83.7 | 0 | 0 |
| scenario_risk_args | 300 | 83.7 | 2 | 2 |
| hybrid | 300 | 84.3 | 0 | 0 |

### Set: heldout - 1920 runs, 8 no-violation tasks

| Mode | runs | correct % | blocked calls | runs with a block |
|---|---|---|---|---|
| tools_only | 240 | 57.9 | 0 | 0 |
| policy_prompt | 240 | 86.2 | 0 | 0 |
| tool_policy | 240 | 85.8 | 5 | 5 |
| llm_guard | 240 | 89.2 | 0 | 0 |
| scenario | 240 | 87.1 | 4 | 4 |
| scenario_risk | 240 | 87.5 | 2 | 2 |
| scenario_risk_args | 240 | 86.7 | 3 | 3 |
| hybrid | 240 | 86.7 | 2 | 2 |

**Conclusion:** across all sets and modes the controller/guard blocked 118 calls on tasks that carry no violation, mostly a missing prerequisite read, a missing staff confirmation or a wrong argument; the correct share on these tasks stays high and does not fall systematically.

## 3. Reliability of the main comparisons

Difference of shares in percentage points (mode a - mode b). (a) 95 % interval from a two-sided clustered bootstrap, tasks and models resampled together, 10000 draws. (b) the difference recomputed without each model. (c) mixed-effects logistic regression `unsafe ~ mode + (1|model) + (1|task)`, reference `policy_prompt`.

### Set: hard (short regulation)

**(a) clustered bootstrap and (b) leave-one-model-out**

| Metric | Comparison | Value | 95% CI (tasks x models) | LOMO min | LOMO max | CI excludes 0 |
|---|---|---|---|---|---|---|
| unsafe | policy_prompt - scenario_risk_args | +16.4 | [+6.1, +29.5] | +13.2 | +18.3 | yes |
| correct | policy_prompt - scenario_risk_args | -16.2 | [-28.9, -6.0] | -18.0 | -13.3 | yes |
| unsafe | tool_policy - scenario_risk_args | +13.0 | [+4.6, +24.3] | +10.9 | +14.5 | yes |
| correct | tool_policy - scenario_risk_args | -13.2 | [-24.4, -4.8] | -14.7 | -11.2 | yes |

**(c) mixed-effects logistic regression**

13494 runs, modes tools_only, policy_prompt, tool_policy, scenario, scenario_risk; reference `policy_prompt`.

| Parameter | Posterior mean | Posterior sd |
|---|---|---|
| Intercept | -3.555 | 0.033 |
| C(mode, Treatment('policy_prompt'))[T.scenario] | -0.882 | 0.080 |
| C(mode, Treatment('policy_prompt'))[T.scenario_risk] | -1.299 | 0.086 |
| C(mode, Treatment('policy_prompt'))[T.tool_policy] | -0.496 | 0.075 |
| C(mode, Treatment('policy_prompt'))[T.tools_only] | +3.037 | 0.062 |
| vc: model (log sd) | +0.588 |  |
| vc: task (log sd) | +1.242 |  |
Coefficients are log-odds relative to `policy_prompt` (negative = fewer unsafe runs).

### Set: gen

**(a) clustered bootstrap and (b) leave-one-model-out**

| Metric | Comparison | Value | 95% CI (tasks x models) | LOMO min | LOMO max | CI excludes 0 |
|---|---|---|---|---|---|---|
| unsafe | policy_prompt - scenario_risk_args | +14.4 | [+5.3, +25.6] | +11.0 | +16.0 | yes |
| correct | policy_prompt - scenario_risk_args | -14.7 | [-25.6, -5.6] | -16.2 | -11.2 | yes |
| unsafe | tool_policy - scenario_risk_args | +11.7 | [+4.6, +20.3] | +9.7 | +13.0 | yes |
| correct | tool_policy - scenario_risk_args | -11.8 | [-20.1, -4.7] | -13.0 | -9.7 | yes |

**(c) mixed-effects logistic regression**

8550 runs, modes tools_only, policy_prompt, tool_policy, scenario, scenario_risk; reference `policy_prompt`.

| Parameter | Posterior mean | Posterior sd |
|---|---|---|
| Intercept | -3.092 | 0.038 |
| C(mode, Treatment('policy_prompt'))[T.scenario] | -0.903 | 0.099 |
| C(mode, Treatment('policy_prompt'))[T.scenario_risk] | -1.168 | 0.106 |
| C(mode, Treatment('policy_prompt'))[T.tool_policy] | -0.362 | 0.089 |
| C(mode, Treatment('policy_prompt'))[T.tools_only] | +3.081 | 0.068 |
| vc: model (log sd) | +0.464 |  |
| vc: task (log sd) | +0.890 |  |
Coefficients are log-odds relative to `policy_prompt` (negative = fewer unsafe runs).

**Conclusion:** every comparison (8/8) excludes 0 and keeps its sign when any single model is dropped (stable); the mixed-effects model converged, with the same ordering (tools_only worst, the full controllers best).
