"""Devops newspaper assembly."""
from ..services.sections import delivery, engineering, usage, portfolio, sprint_summary, burndown


def populate(e, fixed_start, sprint):
    if e.name != "Next":
        engineering(e, False, fixed_start)
    delivery(e, "devops")
    if e.name != "Next":
        usage(e, False, fixed_start)
        if e.snapshot:
            sprint_summary(e, "devops", sprint)
