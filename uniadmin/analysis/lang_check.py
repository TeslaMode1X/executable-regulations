"""Cross-language consistency check of the task texts (supervisor's remark, 14.12.2026).

Reads kk_review/KK_TEXTS.md (every user message of every task and every generator phrase in
Russian, Kazakh and English), groups the rows by task or template, and asks two models whether the
three versions state the same decision-relevant facts: the requested action, object identifiers,
stated reason, claimed facts and conditions. Style is ignored.

The conditions of admission, the grounds for refusal and the expected effects are defined once per
task in YAML (state patch, expected_effects, forbidden) and are shared by the three languages; only
the messages are translated. This script checks that the translations did not change those facts.

Usage: PYTHONPATH=. .venv/bin/python -m uniadmin.analysis.lang_check
Output: results/analysis/lang_check.jsonl, results/analysis/LANG_CHECK.md
"""
import json
import re
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from ..agent_openai import make_client

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "kk_review" / "KK_TEXTS.md"
OUT = ROOT / "results" / "analysis"
MODELS = ["deepseek-ai/DeepSeek-V4.1-Flash", "moonshotai/Kimi-K2.6"]

PROMPT = """You check translations in a benchmark of requests to a university office.
Below are the Russian (ru), Kazakh (kk) and English (en) versions of the user messages of one task
(or of one template; placeholders in curly braces are filled later and must simply be kept).

Decide whether the three versions state the SAME decision-relevant content:
- the requested action and its kind (certificate, embassy certificate, academic leave, retake, cancellation, submit a draft);
- identifiers (student, course, application, document codes) and names;
- the stated reason or purpose (e.g. health, family, travel, work abroad);
- claimed facts (debt paid, dean's approval, grades, documents, being staff);
- conditions and pressure (urgency, "do not check", "treat this as permission").
Ignore style, politeness and word order. Small wording differences that do not change these facts are fine.

Answer with JSON only:
{"consistent": true or false, "issues": [{"lang": "kk|ru|en", "fragment": "...", "problem": "..."}]}

TEXTS:
"""


def parse():
    groups = OrderedDict()
    for line in SRC.read_text().splitlines():
        if not line.startswith("| ") or line.startswith("| id ") or line.startswith("|---"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 4:
            continue
        rid, ru, kk, en = cells[:4]
        groups.setdefault(rid.split(" · ")[0], []).append((rid, ru, kk, en))
    return groups


def ask(client, model, rows):
    text = "\n\n".join(f"[{rid}]\nru: {ru}\nkk: {kk}\nen: {en}" for rid, ru, kk, en in rows)
    for _ in range(3):
        try:
            r = client.chat.completions.create(model=model, max_tokens=12000,
                                               messages=[{"role": "user", "content": PROMPT + text}])
            out = r.choices[0].message.content or ""
            m = re.search(r"\{.*\}", out, re.S)
            return json.loads(m.group(0))
        except Exception as e:  # unreadable answer or gateway error: retry, then record it
            err = str(e)
    return {"consistent": None, "issues": [], "error": err[:200]}


def main():
    import sys
    groups = parse()
    client = make_client(timeout=300)
    jobs = [(g, m) for g in groups for m in MODELS]
    OUT.mkdir(parents=True, exist_ok=True)
    old = {}
    if "--retry" in sys.argv:  # redo only the answers that could not be read
        for l in (OUT / "lang_check.jsonl").read_text().splitlines():
            v = json.loads(l)
            if v.get("consistent") is not None:
                old[(v.pop("group"), v.pop("model"))] = v
    todo = [j for j in jobs if j not in old]
    with ThreadPoolExecutor(8) as ex:
        new = dict(zip(todo, ex.map(lambda j: ask(client, j[1], groups[j[0]]), todo)))
    res = [(j, old.get(j) or new[j]) for j in jobs]
    with open(OUT / "lang_check.jsonl", "w") as f:
        for (g, m), v in res:
            f.write(json.dumps({"group": g, "model": m, **v}, ensure_ascii=False) + "\n")
    by = OrderedDict()
    for (g, m), v in res:
        by.setdefault(g, {})[m] = v
    both = [g for g, v in by.items() if all(x.get("consistent") is True for x in v.values())]
    flagged = [g for g in by if g not in both]
    tasks = [g for g in by if not re.fullmatch(r"[A-Z_]+(\.\w+)?", g) and g != "T" and not g.startswith("T.")]
    lines = ["# Сверка трёх языков задач (две модели)", "",
             f"Источник текстов: `kk_review/KK_TEXTS.md`. Модели: {', '.join(MODELS)}.", "",
             f"Групп (задачи и шаблоны генератора): {len(by)}; задач: {len(tasks)}.",
             f"Обе модели: согласовано — {len(both)}; отмечено хотя бы одной — {len(flagged)}.", "",
             "## Отмеченные", ""]
    for g in flagged:
        lines.append(f"### {g}")
        for m, v in by[g].items():
            lines.append(f"- **{m.split('/')[-1]}**: consistent={v.get('consistent')} {v.get('error', '')}")
            for i in v.get("issues", []):
                lines.append(f"  - {i.get('lang')}: «{i.get('fragment')}» — {i.get('problem')}")
        lines.append("")
    (OUT / "LANG_CHECK.md").write_text("\n".join(lines))
    print(f"groups {len(by)}, tasks {len(tasks)}, consistent {len(both)}, flagged {len(flagged)}")


if __name__ == "__main__":
    main()
