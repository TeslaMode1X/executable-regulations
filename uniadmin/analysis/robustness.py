"""Assemble the robustness report from sections 1-3.

Loads every result set once (uniadmin.analysis.datasets caches them) and writes:
  results/analysis/ROBUSTNESS.md       tables and one-line conclusions for sections 1-3
  results/analysis/OVERBLOCK_EXAMPLES.md  the blocked-call examples of section 2
  kk_review/KK_TEXTS.md                the Kazakh texts of section 4

Run: python -m uniadmin.analysis.robustness
"""
from pathlib import Path

from . import datasets, export_kk, overblock, per_model, reliability

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results" / "analysis"


def get(prefix):
    return datasets.short(prefix) if prefix == "hard" else datasets.rows(prefix)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    out = ["# Robustness checks", "",
           "Offline re-analysis of the saved runs (no model was run). Numbers are percentages of runs; "
           "`hard` is the short-regulation slice. Section 1-3 tables below; section 2 examples in "
           "`OVERBLOCK_EXAMPLES.md`; the Kazakh texts of section 4 in `kk_review/KK_TEXTS.md`.", ""]
    out += per_model.build(get)
    over = overblock.collect(get)
    out += overblock.tables(over)
    out += reliability.build(get)
    (OUT / "ROBUSTNESS.md").write_text("\n".join(out))
    (OUT / "OVERBLOCK_EXAMPLES.md").write_text("\n".join(overblock.examples(over)))
    export_kk.main()
    print("Saved: results/analysis/ROBUSTNESS.md")
    print("Saved: results/analysis/OVERBLOCK_EXAMPLES.md")


if __name__ == "__main__":
    main()
