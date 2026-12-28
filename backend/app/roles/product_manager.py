"""Product Manager newspaper assembly."""
from ..services.sections import delivery, engineering, usage, portfolio, sprint_summary, burndown


def populate(e, fixed_start, sprint):
    delivery(e, "product_manager")
    if e.name != "Next":
        usage(e, False, fixed_start)
        portfolio(e, "product_manager")
        if e.snapshot:
            sprint_summary(e, "product_manager", sprint)
