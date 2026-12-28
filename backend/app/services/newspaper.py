"""Construct the role newspaper from the caller's authorized reporting views."""
from ..repository import allowed_views, connect, freshness, records, windows
from .coverage import CoverageService
from .insights import followups, insights
from .reporting import summarize
from .metrics import Edition, reference


def build(ctx):
    role, cutoff = ctx.user.role, ctx.as_of.isoformat()
    team = role in ("scrum_master", "agile_team")
    with connect(ctx.path) as db:
        dates = freshness(db)
        data = {view: records(db, ctx, view) for view in allowed_views(ctx.user)}
        fixed_start = db.execute("SELECT min(week_start) FROM v_week_window").fetchone()[0]
        calendar = db.execute("""SELECT DISTINCT sprint_name FROM v_devops_commits_by_sprint
                                 WHERE ? BETWEEN start_date AND end_date""", (cutoff,)).fetchall()
    sprint = calendar[0][0] if len(calendar)==1 else None
    paper = {"role": role, "as_of": ctx.as_of, "editions": []}
    paper["datasets"] = summarize(data, cutoff)
    if team or ctx.user.access_scope == "team":
        paper.update(team_key=ctx.key, coverage=CoverageService.get(ctx, ctx.key))
    editions = []
    from ..roles import REPORTS
    populate = REPORTS[role]
    for name, start, end in windows(ctx.as_of):
        subset = {v: [r for r in rows if r.get("edition", name) == name] for v, rows in data.items()}
        e = Edition(name, start, end, cutoff, dates, subset)
        populate(e, fixed_start, sprint)
        paper["editions"].append(e.finish())
        editions.append(e)
    paper["insights"] = insights(role, editions, fixed_start)
    paper["followups"] = followups(role, editions[1])
    health = "v_cxo_delivery_health"
    if health in data and cutoff == dates["work_item"]:
        available = {r["team_key"]:r for r in data[health] if r["dataset"]=="efficiency_value"}
        paper["comparison"] = [
            dict(team_key=k,team_name=n,coverage=CoverageService.get(ctx,k),
                 efficiency=available[k]["metric_x"] if k in available else None,
                 value_delivered=available[k]["metric_y"] if k in available else None,
                 sprints=available[k]["meta_sprints_used"] if k in available else None,
                 source=reference(health,[available[k]] if k in available else [],"Current"))
            for k,n in ctx.teams.names.items()]
    return paper
