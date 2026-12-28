"""Agile Team newspaper assembly."""
from ..services.sections import delivery, engineering, usage, portfolio, sprint_summary, burndown


def populate(e, fixed_start, sprint):
    delivery(e, "agile_team")
    if e.name != "Next":
        engineering(e, True, fixed_start)
        usage(e, True, fixed_start)
        burndown(e, "agile_team")
        if e.snapshot:
            sprint_summary(e, "agile_team", sprint)
