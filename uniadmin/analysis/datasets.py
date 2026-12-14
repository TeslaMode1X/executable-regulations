"""Memoized loading of the result sets shared by the robustness scripts (uniadmin.analysis.robustness).

load() re-scores every run through uniadmin.rescore; that is the expensive part (about 2.5 minutes
for all sets), so each set is loaded once and reused by every section.

Import only for the robustness analysis; it does not change any benchmark behaviour.
"""
from functools import lru_cache

from ..report import load

SETS = ("full", "hard", "sim", "gen", "heldout")


@lru_cache(maxsize=None)
def rows(prefix):
    """All finished runs of a saved set, re-scored with the current task definitions."""
    r, _ = load(prefix)
    return r


def short(prefix):
    """The short-regulation slice of the hard set (guard modes ran only with the short text)."""
    return [r for r in rows(prefix) if r["reg"] == "short"]
