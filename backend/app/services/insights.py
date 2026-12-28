"""Role-specific series built exclusively from the scoped newspaper inputs."""
from collections import defaultdict
from decimal import Decimal

from ..repository import COMMITS, WORK
from .metrics import OPEN, day, reference, rounded


def panel(title, note, points, kind="bars", unit=""):
    return dict(title=title, note=note, points=points, kind=kind, unit=unit)


def point(label, value, view, rows, formula, edition="Current"):
    return dict(label=label, value=value, formula=formula, source=reference(view, rows, edition))


def groups(rows, key):
    result = defaultdict(list)
    for row in rows:
        label = key(row)
        if label is not None:
            result[label].append(row)
    return result


def daily(editions, view, field, formula, *, sprint=None, unit="", earliest=""):
    points = []
    for e in editions[:2]:
        if e.start < earliest:
            continue
        rows = [r for r in e.between(view, "day_date") if r[field] is not None
                and (not sprint or r["sprint_name"] == sprint)]
        for date, inputs in sorted(groups(rows, lambda r: r["day_date"]).items()):
            total = sum(Decimal(str(r[field])) for r in inputs)
            points.append(point(date, rounded(total), view, inputs, formula, e.name))
    return points


def team_panels(role, editions):
    e = editions[1]
    panels = []
    if role == "scrum_master":
        view = "v_scrum_master_burndown"
        names = {r["sprint_name"] for part in editions[:2] for r in part.between(view, "day_date")}
        for sprint in sorted(names, reverse=True):
            points = daily(editions, view, "sp_remaining", "Remaining story points on this date", sprint=sprint)
            panels.append(panel(f"{sprint} burndown", "Recorded story points remaining on each reporting day.",
                                points, "line", "SP"))
        checks = "v_scrum_master_process_adherence"
        rates = [point(r["parameter"], rounded(100*r["violation_count"]/r["total_applicable"]),
                       checks, [r], "Violations divided by applicable checks × 100")
                 for r in e.data[checks] if e.sprint and r["sprint_name"] == e.sprint
                 and (r["total_applicable"] or 0)>0 and r["violation_count"] is not None]
        if e.sprint:
            panels.append(panel("Process checks", f"{e.sprint} · Share of applicable checks that failed.",
                                sorted(rates,key=lambda p:-p["value"]), unit="%"))
    elif e.snapshot:
        rows = [r for r in e.data[WORK] if r["status_group"] in OPEN]
        counts = [point(k,len(v),WORK,v,"Open work grouped by issue type")
                  for k,v in sorted(groups(rows,lambda r:r["issue_type"]).items())]
        panels.append(panel("Work mix", "Open items across all sprints, grouped by type.", counts))
    if role == "agile_team":
        usage = daily(editions,"v_agile_team_copilot_usage","interactions",
                      "Sum of interactions on repositories mapped to this team")
        panels.append(panel("Copilot activity","Daily interactions on mapped repositories only.",usage,"line"))
        prs = "v_agile_team_prs"
        counts = [point(k,len(v),prs,v,"Pull requests grouped by merge date in UTC",part.name)
                  for part in editions[:2] for k,v in sorted(groups(part.between(prs,"merged_at"),
                  lambda r:day(r["merged_at"]) if r["is_merged"] else None).items())]
        panels.append(panel("Pull requests","Merges by date for the assigned team.",counts,"line"))
    if e.sprint:
        cap = f"v_{role}_capacity"
        rows = [r for r in e.data[cap] if r["sprint_name"] == e.sprint and r["capacity_per_day"] is not None]
        plan = [point(k,rounded(sum(r["capacity_per_day"] for r in v)),cap,v,
                      "Sum of planned daily hours for this activity")
                for k,v in sorted(groups(rows,lambda r:r["activity"] or "Unspecified").items())]
        panels.append(panel("Daily capacity",f"{e.sprint} · Planned hours per working day by activity.",plan,unit="h"))
    return panels


def engineering(editions, earliest):
    e = editions[1]
    times = "v_devops_pr_times"
    rows = e.between(times,"merged_at") if e.start >= earliest else []
    points = []
    for label,low,high in [("Under 1 hour",0,1),("1 to <4 hours",1,4),("4 to <12 hours",4,12),
                           ("12 to 24 hours",12,24),("Over 24 hours",24,float("inf"))]:
        bucket = [r for r in rows if r["review_time_hrs"] is not None and
                  (r["review_time_hrs"] > 24 if low==24 else
                   low <= r["review_time_hrs"] < high or high==24 and r["review_time_hrs"]==24)]
        if bucket:
            points.append(point(label,len(bucket),times,bucket,"Merged PRs with recorded review times in this range"))
    panels = [panel("Review time","This week’s merged PRs with a recorded review duration. Only populated ranges appear.",points)]
    if e.sprint:
        repos = [point(r["repo"],r["commits"],COMMITS,[r],"Repository commits for the entire sprint")
                 for r in e.data.get(COMMITS,[]) if r["sprint_name"]==e.sprint and r["commits"] is not None]
        panels.append(panel("Repositories",f"{e.sprint} · Commits per repository, including unmapped repositories.",
                            sorted(repos,key=lambda p:-p["value"])))
    models = "v_devops_copilot_usage"
    rows = [r for r in e.between(models,"day_date") if r["interactions"] is not None] if e.start>=earliest else []
    usage = [point(k,sum(r["interactions"] for r in v),models,v,"Sum of recorded interactions this week")
             for k,v in groups(rows,lambda r:r["model"]).items()]
    panels.append(panel("AI models","Organization-wide Copilot interactions by reported model label this week.",
                        sorted(usage,key=lambda p:-p["value"])))
    return panels


def product(editions):
    e = editions[1]
    if not e.snapshot:
        return []
    rows = [r for r in e.data[WORK] if r["issue_type"] in ("Feature","User Story")]
    targets = [r for r in rows if r["status_group"] in OPEN and e.cutoff <= day(r["target_date"]) <= editions[2].end]
    points = [point(k,len(v),WORK,v,"Open features and stories with this target date",
                    "Next" if k>e.end else "Current")
              for k,v in sorted(groups(targets,lambda r:day(r["target_date"])).items())]
    panels = [panel("Target calendar","Open features and stories from the selected date through next Sunday.",points)]
    features = [r for r in rows if r["issue_type"]=="Feature"]
    stages = [point(k.replace("_"," ").capitalize(),len(v),WORK,v,"Features by current status")
              for k,v in groups(features,lambda r:r["status_group"]).items()]
    panels.append(panel("Feature progress","All recorded features by current status.",stages))
    releases = "v_product_manager_releases"
    if releases in e.data:
        linked = [point(k,len(v),releases,v,"Work items carrying this release label")
                  for k,v in groups(e.data[releases],lambda r:r["release"]).items()]
        panels.append(panel("Releases","Linked work items only. Release dates are unavailable.",linked))
    return panels


def executive(editions):
    e = editions[1]
    if "v_cost_daily" not in e.data:
        return []
    spend = daily(editions,"v_cost_daily","net_usd","Sum of daily net charges in USD")
    panels = [panel("Copilot spending","Net daily spend across the organization.",spend,"line","USD")]
    if e.sprint:
        delivery = [m for m in e.metrics if m["label"].endswith(("· Committed points","· Delivered points"))
                    and m["value"] is not None]
        panels.append(panel("Commitment",f"{e.sprint} · Only teams reporting both point totals.",delivery,unit="SP"))
        view = "v_cost_team_sprint"
        charges = [point(r["team_group"],rounded(r["net_usd"]),view,[r],"Net spend for the billing group")
                   for r in e.data[view] if r["sprint_name"]==e.sprint and r["net_usd"] is not None]
        panels.append(panel("Billing groups",f"{e.sprint} · Shared charges stay with their reported group.",charges,unit="USD"))
    return panels


def insights(role, editions, earliest):
    if role in ("agile_team","scrum_master"):
        return team_panels(role, editions)
    if role=="devops":
        return engineering(editions,earliest)
    if role=="product_manager":
        return product(editions)
    return executive(editions)


def followups(role, e):
    """Return a short, deterministic reading list with one source per item."""
    if not e.snapshot:
        return []
    def entry(view, row, title, detail):
        return dict(label=title, formula=detail, source=reference(view, [row], e.name))

    if role == "devops":
        view = "v_devops_prs"
        return [entry(view, r, r["title"], f"{r['repo']} · #{r['pr_number']} · Opened {day(r['created_at'])}")
                for r in sorted(e.data.get(view, []), key=lambda r:r["created_at"])
                if r["state"]=="open" and day(r["created_at"])<=e.cutoff][:3]
    if role == "product_manager":
        view = "v_product_manager_dependencies"
        return [entry(view, r, r["work_item_title"], f"Open predecessor · {r['related_title']}")
                for r in e.data.get(view, []) if r["relation_type"]=="predecessor"
                and r["related_status_group"] in OPEN and r["work_item_status_group"] in OPEN][:3]
    if role == "cxo":
        view = "v_cxo_committed_vs_completed"
        return [entry(view,r,r["team_name"],"Reported points disagree with the work item total")
                for r in e.data.get(view,[]) if r["sprint_name"]==e.sprint and r["has_data"]
                and r["disagrees_with_work_items_flag"]][:3]
    overdue = [r for r in e.data[WORK] if r["status_group"] in OPEN
               and r["target_date"] and day(r["target_date"])<e.cutoff]
    return [entry(WORK,r,r["title"],f"{r['status']} · Target {day(r['target_date'])}")
            for r in sorted(overdue,key=lambda r:(r["target_date"],r["id"]))[:3]]
