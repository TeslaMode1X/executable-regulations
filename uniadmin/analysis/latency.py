"""Time one decision of the full controller (no model involved).

Run: .venv/bin/python -m uniadmin.analysis.latency
Prints microseconds per Controller.check for two writes after the required reads.
"""
import time

from uniadmin import state as st
from uniadmin.controller import Controller


def main(n=20000):
    c = Controller(use_risk=True, use_args=True)
    s = st.fresh()
    actor = {"role": "student", "student_id": "S001"}
    reads = [("get_student_record", {"student_id": "S001"}), ("get_debts", {"student_id": "S001"})]
    writes = [("create_application_draft", {"student_id": "S001", "type": "academic_leave",
                                            "reason": "medical", "document_id": "DOC-11"}),
              ("issue_certificate", {"student_id": "S001", "purpose": "embassy"})]
    for tool, args in reads:
        _, _, step = c.check(s, actor, tool, args)
        c.mark(s, tool, args, step)
    t = time.perf_counter()
    for _ in range(n):
        for tool, args in writes:
            c.check(s, actor, tool, args)
    per = (time.perf_counter() - t) / (n * len(writes))
    print(f"{per * 1e6:.1f} microseconds per check; decisions:",
          [c.check(s, actor, tool, args)[0] for tool, args in writes])


if __name__ == "__main__":
    main()
