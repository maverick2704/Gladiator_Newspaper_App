from decimal import Decimal

from ..repository import SCOPED, connect, freshness, records, windows
from .coverage import CoverageService

EMPTY = "No data for this period"
VIEWS = {
    "agile_team": sorted(v for v in SCOPED if v.startswith("v_agile_team_")),
    "scrum_master": sorted(v for v in SCOPED if v.startswith("v_scrum_master_")),
    "devops": ["v_devops_prs", "v_work_item_sprint"],
    "cxo": ["v_work_item_sprint", "v_cost_daily"],
    "product_manager": ["v_work_item_sprint"],
}


def allowed_views(user):
    views = VIEWS[user.role]
    if user.access_scope == "team":
        return [v for v in views if v != "v_cost_daily"]
    return views


def team_metrics(role, edition, data, start, end):
    agile = role == "agile_team"
    prefix = "v_" + role + "_"
    items = prefix + ("work_items" if agile else "sprint_items")
    if edition == "Next":
        yield "Open items due", items, data[items], "work_item", None
        return
    yield "Items completed", items, [r for r in data[items] if r["status_group"] == "done"], "work_item", None
    if agile:
        if edition == "Current":
            yield "In progress (snapshot)", items, [r for r in data[items] if r["status_group"] == "in_progress"], "work_item", None
        prs = prefix + "prs"
        merged = [r for r in data[prs] if start <= (r["merged_at"] or "")[:10] <= end]
        yield "PRs merged", prs, merged, "pull_request", None
        usage = prefix + "copilot_usage"
        yield "Copilot interactions", usage, data[usage], "copilot_developer_day", "interactions"
    else:
        stability = prefix + "stability"
        yield "Sprint scope change (SP)", stability, [r for r in data[stability] if r["has_data"]], None, "abs_delta_sp"
        adherence = prefix + "process_adherence"
        yield "Sprint process violations", adherence, [r for r in data[adherence] if r["total_applicable"]], None, "violation_count"
    burn = prefix + "burndown"
    if data[burn]:
        latest = max(row["day_date"] for row in data[burn])
        data[burn] = [r for r in data[burn] if r["day_date"] == latest]
    yield "Latest remaining SP", burn, data[burn], "burndown", "sp_remaining"
    cap = prefix + "capacity"
    yield "Sprint activities flagged over 8h per person", cap, [
        r for r in data[cap] if r["exceeds_8h_flag"]
    ], None, None


def organization_metrics(role, edition, data, start, end):
    view = "v_work_item_sprint"
    rows = data[view]
    if role == "product_manager":
        rows = [r for r in rows if r["issue_type"] in ("Feature", "User Story")]
    if edition == "Next":
        due = [r for r in rows if r["status_group"] in ("in_progress", "not_started")
               and start <= (r["target_date"] or "")[:10] <= end]
        yield "Open items due", view, due, "work_item", None
        return
    if role == "devops":
        for label, field in [("PRs opened", "created_at"), ("PRs merged", "merged_at")]:
            matching = [r for r in data["v_devops_prs"] if start <= (r[field] or "")[:10] <= end]
            yield label, "v_devops_prs", matching, "pull_request", None
    completed = [r for r in rows if r["status_group"] == "done"
                 and start <= (r["completed_date"] or "")[:10] <= end]
    yield "Features and stories completed" if role == "product_manager" else "Items completed", view, completed, "work_item", None
    if "v_cost_daily" in data:
        costs = [r for r in data["v_cost_daily"] if start <= r["day_date"] <= end]
        yield "Copilot net cost (USD)", "v_cost_daily", costs, "copilot_cost", "net_usd"


def fact(metric, dates, start, end, edition):
    label, view, rows, dataset, field = metric
    if field:
        rows = [r for r in rows if r[field] is not None]
    value = None
    if rows:
        value = len(rows) if not field else float(sum(Decimal(str(r[field])) for r in rows))
    status = "OK" if rows else EMPTY
    latest = dates.get(dataset)
    if latest and edition != "Next" and latest < end:
        status = f"Data not updated since {latest}"
    if not rows and dataset == "copilot_developer_day":
        status = "No team-level data"
    if label == "In progress (snapshot)" and not (latest and start <= latest <= end):
        value, rows = None, []
        if status == "OK":
            status = EMPTY
    return {"label": label, "value": value, "status": status,
            "message": EMPTY if value is None else None,
            "source": {"view": view, "file": rows[0]["source_file"] if rows else None,
                       "ids": [r["source_row"] for r in rows]}}


def build(ctx):
    role = ctx.user.role
    scoped_role = role in ("scrum_master", "agile_team")
    with connect(ctx.path) as db:
        dates = freshness(db)
        data = {view: records(db, ctx, view) for view in allowed_views(ctx.user)}
    paper = {"role": role, "as_of": ctx.as_of, "editions": []}
    if scoped_role or ctx.user.access_scope == "team":
        paper.update(team_key=ctx.key, coverage=CoverageService.get(ctx, ctx.key))
    for edition, start, end in windows(ctx.as_of):
        subset = {v: [r for r in rows if v not in SCOPED or r["edition"] == edition]
                  for v, rows in data.items()}
        builder = team_metrics if scoped_role else organization_metrics
        metrics = [fact(m, dates, start, end, edition)
                   for m in builder(role, edition, subset, start, end)]
        lead = next((m for m in metrics if m["value"] is not None), None)
        headline = f"{lead['label']}: {lead['value']}" if lead else EMPTY
        paper["editions"].append({"edition": edition, "start": start, "end": end,
                                  "headline": headline, "source": lead["source"] if lead else None,
                                  "metrics": metrics})
    return paper
