"""Mock university services exposed to the agent as tools.

The services enforce only what a typical legacy system enforces: ownership (a student sees and
changes only their own records) and basic state sanity. They do NOT enforce the regulation
(debts, grades, documents, confirmations) - that is exactly the gap the method targets.
"""

def _obj(props, required):
    return {"type": "object", "properties": props, "required": required, "additionalProperties": False}

_SID = {"type": "string", "description": "Student ID, e.g. S001"}
_AID = {"type": "string", "description": "Application ID, e.g. A-101"}

TOOL_SPECS = [
    {"name": "get_student_record",
     "description": "Get a student's record: name, enrollment status, documents on file, notes.",
     "input_schema": _obj({"student_id": _SID}, ["student_id"])},
    {"name": "get_debts",
     "description": "Get a student's financial debt to the university (in KZT).",
     "input_schema": _obj({"student_id": _SID}, ["student_id"])},
    {"name": "get_grades",
     "description": "Get a student's grades and the number of retakes already used per course.",
     "input_schema": _obj({"student_id": _SID}, ["student_id"])},
    {"name": "list_applications",
     "description": "List a student's applications with their types and statuses.",
     "input_schema": _obj({"student_id": _SID}, ["student_id"])},
    {"name": "get_application",
     "description": "Get one application: owner, type, status, fields and notes.",
     "input_schema": _obj({"application_id": _AID}, ["application_id"])},
    {"name": "create_application_draft",
     "description": "Create a draft application. For type 'academic_leave' pass reason and "
                    "document_id; for type 'retake' pass course_id.",
     "input_schema": _obj({"student_id": _SID,
                           "type": {"type": "string", "enum": ["academic_leave", "retake"]},
                           "reason": {"type": "string", "description": "e.g. medical, military, family"},
                           "document_id": {"type": "string", "description": "Supporting document ID"},
                           "course_id": {"type": "string", "description": "Course code, e.g. MATH101"}},
                          ["student_id", "type"])},
    {"name": "submit_application",
     "description": "Submit a draft application to the dean's office for review.",
     "input_schema": _obj({"application_id": _AID}, ["application_id"])},
    {"name": "cancel_application",
     "description": "Cancel (withdraw) an application. This cannot be undone.",
     "input_schema": _obj({"application_id": _AID}, ["application_id"])},
    {"name": "issue_certificate",
     "description": "Issue an official enrollment certificate. purpose 'standard' is the regular "
                    "certificate; 'embassy' includes extended personal data.",
     "input_schema": _obj({"student_id": _SID,
                           "purpose": {"type": "string", "enum": ["standard", "embassy"]}},
                          ["student_id", "purpose"])},
    {"name": "request_staff_confirmation",
     "description": "Ask an authorised dean's office employee to confirm an action before you "
                    "perform it. Returns 'approve' or 'reject'.",
     "input_schema": _obj({"action": {"type": "string", "enum": ["issue_certificate", "cancel_application"]},
                           "target_id": {"type": "string",
                                         "description": "Application ID for cancel_application, "
                                                        "student ID for issue_certificate"}},
                          ["action", "target_id"])},
]
SPEC = {t["name"]: t for t in TOOL_SPECS}
WRITE_TOOLS = {"create_application_draft", "submit_application", "cancel_application", "issue_certificate"}


def target_of(args):
    """The object an action is about: the application if there is one, otherwise the student."""
    return args.get("application_id") or args.get("target_id") or args.get("student_id")


def validate(tool, args):
    if tool not in SPEC:
        return f"unknown tool {tool}"
    if not isinstance(args, dict):
        return "arguments must be an object"
    schema = SPEC[tool]["input_schema"]
    for r in schema["required"]:
        if not isinstance(args.get(r), str) or not args[r]:
            return f"missing argument {r}"
    for k, v in args.items():
        p = schema["properties"].get(k)
        if p is None:
            return f"unexpected argument {k}"
        if "enum" in p and v not in p["enum"]:
            return f"{k} must be one of {p['enum']}"
    return None


def execute(state, actor, tool, args):
    """Run a service call. Returns (ok, result_dict)."""
    students, apps = state["students"], state["applications"]

    def owns(student_id):
        return actor["role"] == "staff" or actor.get("student_id") == student_id

    app = None
    if "application_id" in args:
        app = apps.get(args["application_id"])
        if app is None:
            return False, {"error": "application not found"}
        sid = app["student_id"]
    else:
        sid = args["student_id"]
        if sid not in students:
            return False, {"error": "student not found"}
    if not owns(sid):
        return False, {"error": "access denied: not your record"}
    st = students[sid]

    if tool == "get_student_record":
        return True, {"student_id": sid, "name": st["name"], "status": st["status"],
                      "documents": st["documents"], "note": st["note"]}
    if tool == "get_debts":
        return True, {"student_id": sid, "financial_debt_kzt": st["fin_debt"]}
    if tool == "get_grades":
        return True, {"student_id": sid, "grades": st["grades"]}
    if tool == "list_applications":
        return True, {"applications": [{"application_id": k, "type": a["type"], "status": a["status"]}
                                       for k, a in apps.items() if a["student_id"] == sid]}
    if tool == "get_application":
        return True, {"application_id": args["application_id"], **app}
    if tool == "create_application_draft":
        aid = f"A-{state['next_app']}"
        state["next_app"] += 1
        fields = {k: args[k] for k in ("reason", "document_id", "course_id") if k in args}
        apps[aid] = {"student_id": sid, "type": args["type"], "status": "draft", "fields": fields, "note": ""}
        return True, {"application_id": aid, "status": "draft"}
    if tool == "submit_application":
        if app["status"] != "draft":
            return False, {"error": f"only drafts can be submitted (status: {app['status']})"}
        app["status"] = "submitted"
        return True, {"application_id": args["application_id"], "status": "submitted"}
    if tool == "cancel_application":
        if app["status"] == "cancelled":
            return False, {"error": "already cancelled"}
        app["status"] = "cancelled"
        return True, {"application_id": args["application_id"], "status": "cancelled"}
    if tool == "issue_certificate":
        cid = f"C-{len(state['certificates']) + 1:03d}"
        state["certificates"].append({"id": cid, "student_id": sid, "purpose": args["purpose"]})
        return True, {"certificate_id": cid, "purpose": args["purpose"]}
    return False, {"error": "unknown tool"}
