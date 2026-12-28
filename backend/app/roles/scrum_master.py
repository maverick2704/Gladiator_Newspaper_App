"""Scrum Master newspaper assembly."""
from ..services.sections import delivery, engineering, usage, portfolio, sprint_summary, burndown


def populate(e, fixed_start, sprint):
    delivery(e, "scrum_master")
    if e.name != "Next":
        usage(e, False, fixed_start)
        burndown(e, "scrum_master")
        if e.snapshot:
            sprint_summary(e, "scrum_master", sprint)
