"""Cxo newspaper assembly."""
from ..services.sections import delivery, engineering, usage, portfolio, sprint_summary, burndown


def populate(e, fixed_start, sprint):
    delivery(e, "cxo")
    if e.name != "Next":
        usage(e, False, fixed_start)
        portfolio(e, "cxo")
        if e.snapshot:
            sprint_summary(e, "cxo", sprint)
