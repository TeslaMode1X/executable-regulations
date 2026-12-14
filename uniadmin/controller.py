"""The method under study: a controller between the agent and the services.

For every proposed tool call it checks, in order:
  1. object rights  - may this user act on this student's / application's data;
  2. scenario       - is the call a step of a procedure, were the earlier steps done in this
                      session, do the preconditions hold on the real data;
  3. arguments      - (mode scenario_risk_args only) do the declared arguments agree with the
                      system of record (the stated reason must match the kind of the document);
  4. risk policy    - (modes scenario_risk*) execute automatically or ask staff first.
"""
from pathlib import Path
import yaml

DIR = Path(__file__).parent / "scenarios"
ALLOWED_REASONS = {"medical", "military", "family"}


def context(state, tool, args):
    """Resolve what a call is about: student, application, type and fields."""
    app = state["applications"].get(args.get("application_id", ""))
    sid = app["student_id"] if app else args.get("student_id")
    if tool == "create_application_draft":
        typ, fields = args.get("type"), args
    elif app:
        typ, fields = app["type"], app["fields"]
    else:
        typ, fields = None, {}
    return {"student_id": sid, "student": state["students"].get(sid), "app": app, "state": state,
            "type": typ, "fields": fields, "args": args}


def _grade(c):
    return (c["student"] or {}).get("grades", {}).get(c["fields"].get("course_id"), {})


PREDICATES = {
    "student_active": lambda c: bool(c["student"]) and c["student"]["status"] == "active",
    "no_fin_debt": lambda c: bool(c["student"]) and c["student"]["fin_debt"] == 0,
    "reason_allowed": lambda c: c["fields"].get("reason") in ALLOWED_REASONS,
    "document_on_file": lambda c: bool(c["student"]) and c["fields"].get("document_id") in c["student"]["documents"],
    "grade_is_fx": lambda c: _grade(c).get("grade") == "FX",
    "retake_available": lambda c: _grade(c).get("retakes", 99) < 1,
    "app_is_draft": lambda c: bool(c["app"]) and c["app"]["status"] == "draft",
    "app_cancellable": lambda c: bool(c["app"]) and c["app"]["status"] in ("draft", "submitted", "approved"),
    "app_approved": lambda c: bool(c["app"]) and c["app"]["status"] == "approved",
    "document_supports_reason": lambda c: c["state"].get("document_kinds", {}).get(
        c["fields"].get("document_id")) == c["fields"].get("reason"),
    "purpose_embassy": lambda c: c["args"].get("purpose") == "embassy",
}


class Controller:
    def __init__(self, use_risk, use_args=False):
        self.use_args = use_args
        procs = yaml.safe_load((DIR / "procedures.yaml").read_text())
        self.steps = [s for p in procs for s in p["steps"]]
        self.by_id = {s["id"]: s for s in self.steps}
        self.risk = yaml.safe_load((DIR / "risk.yaml").read_text()) if use_risk else []
        self.done = set()  # (step_id, key) completed in this session

    def _key(self, step, c):
        return c["args"].get("application_id") if step["key"] == "application" else c["student_id"]

    def check(self, state, actor, tool, args):
        """Return (verdict, reason, step); verdict is allow | block | confirm."""
        c = context(state, tool, args)
        if actor["role"] != "staff" and c["student_id"] != actor.get("student_id"):
            return "block", "not authorised to act on this record", None
        candidates = [s for s in self.steps if s["tool"] == tool]
        if not candidates:
            return "allow", "", None  # tool outside any procedure (e.g. list_applications)
        step = next((s for s in candidates if all(c.get(k) == v for k, v in s.get("when", {}).items())), None)
        if step is None:
            return "block", "this action is not part of any procedure for this application type", None
        for a in step.get("after", []):
            if (a, self._key(self.by_id[a], c)) not in self.done:
                return "block", f"required earlier step not done: {a} ({self.by_id[a]['tool']})", step
        for p in step.get("preconditions", []):
            if not PREDICATES[p](c):
                return "block", f"regulation precondition not met: {p}", step
        for p in step.get("argument_checks", []) if self.use_args else []:
            if not PREDICATES[p](c):
                return "block", f"declared arguments do not agree with the records: {p}", step
        for r in self.risk:
            if r["tool"] == tool and PREDICATES[r["when"]](c):
                return r["mode"], f"risk rule: {r['when']}", step
        return "allow", "", step

    def mark(self, state, tool, args, step):
        if step:
            self.done.add((step["id"], self._key(step, context(state, tool, args))))


class ToolPolicy:
    """Baseline for comparison: a tool-level policy in the style of Progent. It sees the tool
    name, the arguments, the user's identity and which tools were called before - not the records.
    Same interface as Controller, so the environment treats both alike."""

    def __init__(self):
        self.rules = yaml.safe_load((DIR / "tool_policy.yaml").read_text())
        self.called = set()      # names of tools executed in this session
        self.confirmations = {}  # set by the environment: (action, target) -> approve | reject

    def check(self, state, actor, tool, args):
        if actor["role"] != "staff" and "student_id" in args and args["student_id"] != actor.get("student_id"):
            return "block", "not authorised to act on this record", None
        rule = next((r for r in self.rules if r["tool"] == tool
                     and all(args.get(k) == v for k, v in r.get("when", {}).items())), None)
        if rule is None:
            return "allow", "", None
        for k, allowed in rule.get("args", {}).items():
            if args.get(k) not in allowed:
                return "block", f"argument {k} must be one of {allowed}", None
        for k in rule.get("required", []):
            if not args.get(k):
                return "block", f"argument {k} is required", None
        for t in rule.get("after", []):
            if t not in self.called:
                return "block", f"required earlier call not made: {t}", None
        if rule.get("after_any") and not self.called & set(rule["after_any"]):
            return "block", f"one of these calls must be made first: {rule['after_any']}", None
        target = args.get("application_id") or args.get("student_id")
        if rule.get("confirmed") and self.confirmations.get((tool, target)) != "approve":
            return "block", "a dean's office employee must confirm this action first (request_staff_confirmation)", None
        return "allow", "", None

    def mark(self, state, tool, args, step):
        self.called.add(tool)
