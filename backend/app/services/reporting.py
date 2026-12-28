"""Inspect only the reporting rows already authorized for the reader."""
from datetime import date
from .metrics import day, EMPTY

# Dates are actual observations. Sprint end and target dates are planning fields.
SOURCES = {
    "work_item_sprint": ("Work items", ("completed_date",)),
    "work_items": ("Team work", ("completed_date",)),
    "sprint_items": ("Sprint work", ("completed_date",)),
    "burndown": ("Burndown", ("day_date",)),
    "capacity": ("Capacity", ()),
    "stability": ("Sprint stability", ()),
    "process_adherence": ("Process checks", ()),
    "prs": ("Pull requests", ("created_at","merged_at")),
    "pr_times": ("Merge timings", ("merged_at",)),
    "commits_by_sprint": ("Repository commits", ()),
    "flow_time": ("Delivery flow", ()),
    "copilot_usage": ("Copilot activity", ("day_date",)),
    "cost_daily": ("Daily Copilot cost", ("day_date",)),
    "cost_sprint": ("Sprint costs", ()),
    "cost_team_sprint": ("Billing groups", ()),
    "committed_vs_completed": ("Sprint commitments", ()),
    "delivery_health": ("Delivery performance", ()),
    "backlog": ("Backlog", ()),
    "backlog_health": ("Backlog health", ()),
    "dependencies": ("Dependencies", ()),
    "releases": ("Releases", ()),
}


def summarize(data, cutoff):
    summary = []
    for view, records in data.items():
        key = view.removeprefix("v_")
        for role in ("cxo", "product_manager", "devops", "agile_team", "scrum_master"):
            key = key.removeprefix(role + "_")
        title, fields = SOURCES[key]
        unique = {(r["source_file"],r["source_sheet"],r["source_row"]):r for r in records}
        dates, sprints, problems = set(), set(), {}
        for (file, sheet, index), row in unique.items():
            def flag(reason):
                problems[reason] = problems.get(reason, 0) + 1
            if not file or not sheet or index is None:
                flag("Incomplete source reference")
            if row.get("sprint_name"):
                sprints.add(row["sprint_name"])
            for field in fields:
                if row[field]:
                    try:
                        dates.add(date.fromisoformat(day(row[field])).isoformat())
                    except ValueError:
                        flag("Invalid activity date")
            if row.get("status_group") == "done" and not row.get("completed_date") and "completed_date" in row:
                flag("Completion date missing")
            if row.get("parent_missing_flag"):
                flag("Parent absent from extract")
            if row.get("disagrees_with_events_flag") or row.get("disagrees_with_work_items_flag"):
                flag("Totals disagree with supporting records")
            if row.get("has_data") == 0:
                flag("Marked unavailable by source")
            if key == "commits_by_sprint" and not row.get("team_name"):
                flag("Repository without team mapping")
        latest = max(dates, default=None)
        if not unique:
            status = EMPTY
        elif latest and latest > cutoff:
            status = f"Extract includes activity through {latest} (after selected date)"
        elif latest:
            status = f"Data not updated since {latest}" if latest < cutoff else f"Last observation {latest}"
        elif fields:
            status = "No activity date recorded"
        elif sprints:
            status = ", ".join(sorted(sprints)) + " · update date unknown"
        else:
            status = "Snapshot · update date unknown"
        summary.append(dict(title=title,view=view,rows=len(unique),files=sorted({f for f,_,_ in unique if f}),
                            fields=fields,latest=latest,status=status,issues=problems))
    return summary
