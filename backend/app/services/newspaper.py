"""Construct the role newspaper from the caller's authorized reporting views."""
from datetime import datetime, timedelta, timezone

from ..repository import WORK, COMMITS, allowed_views, connect, freshness, records, windows
from .coverage import CoverageService
from .insights import followups, insights
from .reporting import summarize
from .metrics import EMPTY, OPEN, Edition, day, reference, rounded


def delivery(e, role):
    product = role == "product_manager"
    team = role in ("scrum_master", "agile_team")
    view = {"scrum_master": "v_scrum_master_sprint_items",
            "agile_team": "v_agile_team_work_items"}.get(role, WORK)
    items = [r for r in e.data[WORK] if not product or r["issue_type"] in ("Feature", "User Story")]
    if e.name == "Next":
        # The extract has no historical open-state reconstruction.
        if e.cutoff != e.dates["work_item"]:
            e.add("Open items due", view, [], unavailable=EMPTY)
            return
        upcoming = [r for r in e.between(view, "target_date", planned=True)
                    if r["status_group"] in OPEN and (not product or r["issue_type"] in ("Feature", "User Story"))]
        upcoming.sort(key=lambda r: r["target_date"])
        e.add("Open items due", view, upcoming, formula="Open status and target_date in Next")
        e.alert("Upcoming work has not started", view,
                [r for r in upcoming if r["status_group"] == "not_started"],
                "Target date falls next week and status is not_started")
        return
    done = [r for r in e.between(view, "completed_date") if r["status_group"] == "done"
            and (not product or r["issue_type"] in ("Feature", "User Story"))]
    label = "Features and stories completed" if product else "Items completed"
    e.add(label, view, done, "work_item", formula="Done or Closed with completed_date in the reporting period")
    if role in ("cxo", "agile_team"):
        e.add("Completed estimated points", view, done, "work_item", field="sp")
        e.alert("Completed work lacks estimates", view, [r for r in done if r["sp"] is None],
                "Story points are missing on a completed item")
    if product:
        e.add("Features completed", view, [r for r in done if r["issue_type"] == "Feature"],
              "work_item", evidence=done, formula="Completed features by completed_date")
        targets = [r for r in items if e.start <= day(r["target_date"]) <= e.end]
        timely = [r for r in targets if r["completed_date"] and r["completed_date"] <= min(e.until, r["target_date"])]
        if targets:
            e.add("Targets met on time (%)", WORK, targets, value=rounded(100*len(timely)/len(targets)),
                  formula="100 × items completed by target / all items targeted in week, as of cutoff")
        e.alert("Completed after target", WORK, [r for r in targets if r["completed_date"]
                and r["target_date"] < r["completed_date"] <= e.until], "Completion later than target")
    if not e.snapshot or role == "devops":
        return
    opened = [r for r in items if r["status_group"] in OPEN]
    if team:
        for status, label in [("in_progress", "In progress (snapshot)"), ("not_started", "Not started")]:
            e.add(label, WORK, [r for r in opened if r["status_group"] == status],
                  evidence=items, grain="snapshot", formula=f"status_group = {status}")
        e.add("Open targets this week", WORK, [r for r in opened if e.start <= day(r["target_date"]) <= e.end],
              grain="snapshot", formula="Open with target_date this week")
    late = [r for r in opened if r["target_date"] and day(r["target_date"]) < e.cutoff]
    e.add("Overdue open items", WORK, late, evidence=[r for r in opened if r["target_date"]],
          grain="snapshot", formula="Open and target_date before as-of date")
    if product:
        e.add("Overdue features", WORK, [r for r in late if r["issue_type"] == "Feature"],
              evidence=late, grain="snapshot", formula="Open features with target before cutoff")
    e.alert("Overdue open items", WORK, late, "Open at least one day past target", "high")


def engineering(e, agile, fixed_start):
    view = "v_agile_team_prs" if agile else "v_devops_prs"
    if view not in e.data:
        return
    limited = not agile and e.start < fixed_start
    if limited:
        e.add("PR activity", view, [], unavailable="Outside the reporting view's date range")
        return
    opened = e.between(view, "created_at")
    merged = [r for r in e.between(view, "merged_at") if r["is_merged"]]
    e.add("PRs opened", view, opened, "pull_request", formula="Distinct PRs by created_at (UTC)")
    e.add("PRs merged", view, merged, "pull_request", formula="Merged PRs by merged_at (UTC)")
    if e.current and e.cutoff == e.dates["pull_request"]:
        pending = [r for r in e.data[view] if r["state"] == "open" and day(r["created_at"]) <= e.cutoff]
        # A PR opened and merged this week establishes coverage only once.
        evidence = {(r["repo"], r["pr_number"]): r for r in opened + merged}
        e.add("Pending PRs", view, pending, grain="snapshot", evidence=list(evidence.values()),
              formula="Open at extract time")
        boundary = datetime.fromisoformat(e.cutoff).replace(tzinfo=timezone.utc) + timedelta(days=1)
        e.alert("Long-running open PRs", view, [r for r in pending if
                datetime.fromisoformat(r["created_at"].replace("Z", "+00:00")) <= boundary-timedelta(hours=48)],
                "Still open after 48 hours at the reporting day boundary")
    if agile:
        return
    e.add("Lines changed in opened PRs", view, opened, "pull_request", field="changed_lines")
    for label, population, field, threshold in [
        ("Large PRs", opened, "changed_lines", 5000),
        ("Self-merged PRs", merged, "flag_self_merged", 0),
        ("Merged without recorded approval", merged, "flag_merged_no_approval", 0),
    ]:
        flagged = [r for r in population if r[field] is not None and r[field] > threshold]
        rule = f"{field} > {threshold} on " + ("opened PRs" if population is opened else "merged PRs")
        e.add(label, view, flagged, "pull_request", evidence=population, formula=rule)
        e.alert(label, view, flagged, rule, "high" if field == "flag_merged_no_approval" else "medium")
    times = "v_devops_pr_times"
    for label, field, threshold in [("Average review hours", "review_time_hrs", 24),
                                    ("Average cycle hours", "cycle_time_hrs", 48),
                                    ("Average human pickup hours", "human_pickup_time_hrs", 24),
                                    ("Rework commits", "rework_commits", None)]:
        rows = e.between(times, "merged_at")
        e.add(label, times, rows, "pull_request", field=field, average=threshold is not None)
        if threshold:
            e.alert("Review delay", times, [r for r in rows if (r[field] or 0) > threshold],
                    f"{field} > {threshold} on PRs merged in the period")


def usage(e, agile, fixed_start):
    view = "v_agile_team_copilot_usage" if agile else "v_devops_copilot_usage"
    if view in e.data:
        rows = e.between(view, "day_date")
        reason = None
        if agile and not e.data[view]:
            reason = "No team-level data"
        if not agile and e.start < fixed_start:
            reason = "Outside the reporting view's date range"
        fields = [("Copilot interactions", "interactions")]
        if agile:
            fields += [("Lines added in usage records", "lines_added"), ("Lines deleted in usage records", "lines_deleted")]
        else:
            fields.append(("Code generations", "code_generations"))
        for label, field in fields:
            e.add(label, view, rows, "copilot_developer_day" if agile else "copilot_model_day",
                  field=field, unavailable=reason)
        if not agile and rows and not reason:
            e.add("Active model labels", view, rows, "copilot_model_day",
                  value=len({r["model"] for r in rows}), formula="Distinct model labels by day_date")
    if "v_cost_daily" in e.data:
        for label, field in [("Copilot net cost (USD)", "net_usd"), ("Copilot gross cost (USD)", "gross_usd")]:
            e.add(label, "v_cost_daily", e.between("v_cost_daily", "day_date"), "copilot_cost", field=field)


def portfolio(e, role):
    if not e.snapshot:
        return
    if role == "product_manager":
        features = [r for r in e.data[WORK] if r["issue_type"] == "Feature"]
        if features:
            e.add("Features completed (%)", WORK, features, grain="snapshot",
                  value=rounded(100*sum(r["status_group"]=="done" for r in features)/len(features)),
                  formula="100 × done features / all features")
        releases = "v_product_manager_releases"
        if e.data.get(releases):
            e.add("Linked releases", releases, e.data[releases], grain="snapshot",
                  value=len({r["release"] for r in e.data[releases]}), formula="Distinct release labels")
        links = "v_product_manager_dependencies"
        if links in e.data:
            risks = [r for r in e.data[links] if r["relation_type"] == "predecessor"
                     and r["work_item_status_group"] in OPEN and r["related_status_group"] in OPEN]
            e.add("Open predecessor links", links, risks, grain="snapshot",
                  formula="Predecessor links with both ends open", evidence=e.data[links])
            e.alert("Unfinished predecessors", links, risks, "At least one open predecessor on open work")
    view = "v_cxo_backlog" if role == "cxo" else "v_product_manager_backlog_health"
    if view in e.data:
        for label, field in [("Remaining backlog (SP)", "remain_sp"), ("Technical debt (SP)", "tech_debt_sp"),
                             ("Awaiting refinement (SP)", "pending_refinement_sp")]:
            e.add(label, view, e.data[view], field=field, grain="snapshot")


def sprint_summary(e, role, sprint):
    if not sprint:
        return
    e.sprint = sprint

    def rows(view):
        return [r for r in e.data.get(view, []) if r["sprint_name"] == sprint]

    def add(label, view, contributors, **opts):
        return e.add(f"{sprint} · {label}", view, contributors, grain="sprint", **opts)

    if role in ("scrum_master", "agile_team"):
        cap = f"v_{role}_capacity"
        planned = rows(cap)
        add("Planned hours per day", cap, planned, field="capacity_per_day")
        overloaded = {r["person_name"]: r for r in planned if (r["daily_total_for_person"] or 0) > 8}
        add("People over daily capacity", cap, list(overloaded.values()), evidence=planned,
            formula="Distinct people with daily_total_for_person > 8")
        e.alert("Capacity above eight hours", cap, list(overloaded.values()), "Person total >8 h/day", "high")
        assigned = [r for r in e.data[WORK] if r["current_sprint"] == sprint]
        add("Unfinished assignments", WORK, [r for r in assigned if r["status_group"] in OPEN],
            evidence=assigned, formula="Open items assigned to this sprint")
    if role == "scrum_master":
        stability = "v_scrum_master_stability"
        valid = [r for r in rows(stability) if r["has_data"]]
        add("Scope change (SP)", stability, valid, field="abs_delta_sp")
        add("Recorded stability (%)", stability, valid, field="stability_pct")
        e.alert("Scope change exceeds initial commitment", stability,
                [r for r in valid if r["day1_committed_sp"] is not None and
                 (r["abs_delta_sp"] or 0) > r["day1_committed_sp"]], "Absolute change > day-one points")
        e.alert("Scope data mismatch", stability, [r for r in valid if r["disagrees_with_events_flag"]],
                "Recorded sprint change differs from events")
        adherence = "v_scrum_master_process_adherence"
        checks = [r for r in rows(adherence) if (r["total_applicable"] or 0)>0 and r["violation_count"] is not None]
        add("Process violations", adherence, checks, field="violation_count")
        if checks:
            rate = 100*sum(r["violation_count"] for r in checks)/sum(r["total_applicable"] for r in checks)
            add("Checks failed (%)", adherence, checks, value=rounded(rate),
                formula="100 × total violations / total applicable checks")
            e.alert("Process violations", adherence, [r for r in checks if r["violation_count"]>0],
                    "At least one violation on an applicable check")
    if COMMITS in e.data:
        commits = rows(COMMITS)
        add("Commits", COMMITS, commits, field="commits",
            unavailable="No team-level data" if role=="agile_team" and not commits else None)
        e.alert("Unassigned repositories", COMMITS, [r for r in commits if not r.get("team_key")],
                "Repository has no team mapping")
    flow = "v_devops_flow_time"
    if flow in e.data:
        add("Average flow hours", flow, rows(flow), average=True, field="total_cycle_time_hrs")
    view = "v_cxo_committed_vs_completed"
    if view in e.data:
        valid = [r for r in rows(view) if r["has_data"] and
                 r["committed_points"] is not None and r["completed_points"] is not None]
        for label, field in [("Committed points", "committed_points"), ("Delivered points", "completed_points")]:
            add(label, view, valid, field=field)
        denominator = sum(r["committed_points"] for r in valid)
        if denominator:
            add("Delivery ratio (%)", view, valid,
                value=rounded(100*sum(r["completed_points"] for r in valid)/denominator),
                formula="100 × delivered points / committed points")
        e.alert("Delivery exceeds commitment", view,
                [r for r in valid if r["completed_points"] > r["committed_points"] > 0], "Delivery ratio >100%")
        e.alert("Completion data mismatch", view, [r for r in valid if r["disagrees_with_work_items_flag"]],
                "Reported total differs from work items")
        add("Net spend (USD)", "v_cost_sprint", rows("v_cost_sprint"), field="net_usd")
        group = "v_cost_team_sprint"
        for r in rows(group):
            add(f"Net spend (USD) · {r['team_group']}", group, [r], field="net_usd")
        e.alert("Unmapped spend", group, [r for r in rows(group) if r["team_group"]=="(unmapped)"
                and (r["net_usd"] or 0)>0], "Unmapped net spend > $0")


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
    for name, start, end in windows(ctx.as_of):
        subset = {v: [r for r in rows if r.get("edition", name) == name] for v, rows in data.items()}
        e = Edition(name, start, end, cutoff, dates, subset)
        if name != "Next" and role == "devops":
            engineering(e, False, fixed_start)
        delivery(e, role)
        if name != "Next":
            if role == "agile_team":
                engineering(e, True, fixed_start)
            usage(e, role == "agile_team", fixed_start)
            if team:
                burn = f"v_{role}_burndown"
                observations = e.between(burn, "day_date")
                latest = max((r["day_date"] for r in observations), default=None)
                last = [r for r in observations if r["day_date"] == latest]
                e.add("Latest remaining SP", burn, last, "burndown", field="sp_remaining")
                for row in last:
                    earlier = [r for r in observations if r["day_date"] < latest
                               and r["sprint_name"] == row["sprint_name"] and r["sp_remaining"] is not None]
                    if earlier and row["sp_remaining"] is not None:
                        prev = max(earlier, key=lambda r:r["day_date"])
                        if row["sp_remaining"] > prev["sp_remaining"]:
                            e.alert("Remaining work increased", burn, [prev,row], "More SP than preceding sprint reading")
            if role in ("cxo", "product_manager"):
                portfolio(e, role)
            if e.snapshot:
                sprint_summary(e, role, sprint)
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
