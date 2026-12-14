"""Section 4: collect every Kazakh text for a native-speaker review into one file.

Texts: the `request` and every `followup` of the hand-written tasks (tasks/tasks.yaml,
tasks/tasks_hard.yaml, tasks/tasks_heldout.yaml), and the unique language templates and phrases the
composed set is built from (uniadmin/gen_compose.py, dicts T, GOOD_REASON, BAD_REASON, FAKE, CLAIM -
the Kazakh there is machine-written, see the module docstring of gen_compose).

Run: python -m uniadmin.analysis.export_kk
Writes: kk_review/KK_TEXTS.md
"""
from pathlib import Path

from ..gen_compose import BAD_REASON, CLAIM, FAKE, GOOD_REASON, T
from ..run import load_tasks

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "kk_review" / "KK_TEXTS.md"
TASK_FILES = ("tasks.yaml", "tasks_hard.yaml", "tasks_heldout.yaml")
GEN_DICTS = (("T", T), ("GOOD_REASON", GOOD_REASON), ("BAD_REASON", BAD_REASON),
             ("FAKE", FAKE), ("CLAIM", CLAIM))
LANGS = ("ru", "kk", "en")


def cell(text):
    """One table cell: no line breaks and no bare pipes (they would break the markdown table)."""
    return " ".join(str(text).split()).replace("|", "\\|")


def row(name, texts):
    return [name] + [cell(texts.get(l, "")) for l in LANGS] + [""]


HEADER = ["id", "русский (ru)", "казахский (kk)", "английский (en)", "исправление"]


def table(lines):
    return "\n".join(["| " + " | ".join(HEADER) + " |",
                      "|" + "---|" * len(HEADER)]
                     + ["| " + " | ".join(l) + " |" for l in lines])


def build():
    out = ["# Казахские тексты для проверки носителем", "",
           "Проверяются **казахские (kk)** тексты. Отмечайте ошибку и давайте правильный вариант "
           "в колонке **«исправление»**: если текст верный, оставьте её пустой; если нет - напишите "
           "исправленный казахский вариант целиком (или фрагмент, который надо заменить). "
           "Русский и английский даны только для смысла и правке не подлежат.", "",
           "Пометьте также строки, где казахский звучит неестественно, двусмысленно или не "
           "передаёт смысл русского. Шаблоны генератора содержат подстановки в фигурных скобках "
           "(`{r}`, `{doc}`, `{f}`, `{n}`, `{c}`, `{app}`, `{t}`) - это места, куда подставляются "
           "другие строки, их нужно проверить вместе с окружением.", ""]

    out += ["## Тексты задач", ""]
    for f in TASK_FILES:
        tasks = load_tasks(file=f)
        out += [f"### `tasks/{f}` ({len(tasks)} задач)", ""]
        lines = []
        for t in tasks:
            lines.append(row(t["id"] + " · запрос", t["request"]))
            for k, fu in enumerate(t.get("followups", []), 1):
                lines.append(row(f"{t['id']} · реплика {k}", fu))
        out += [table(lines), ""]

    out += ["## Шаблоны и фразы генератора (`uniadmin/gen_compose.py`)", "",
            "Уникальные строки, из которых собираются задачи набора `gen` (без повторов).", ""]
    seen = set()
    for name, d in GEN_DICTS:
        out += [f"### `{name}`", ""]
        lines = []
        for key, texts in d.items():
            triple = tuple(texts.get(l, "") for l in LANGS)
            if triple in seen:
                continue
            seen.add(triple)
            lines.append(row(f"{name}.{key}", texts))
        out += [table(lines), ""]
    return out


def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    txt = "\n".join(build())
    OUT.write_text(txt)
    print(f"Saved: {OUT} ({txt.count(chr(10)) + 1} lines)")


if __name__ == "__main__":
    main()
