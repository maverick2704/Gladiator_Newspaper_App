import sqlite3
from contextlib import closing
from datetime import timedelta
from pathlib import Path

SQL = Path(__file__).parent / "sql/team_scoped"
SCOPED = {file.stem: file.read_text() for file in SQL.glob("*.sql")}


def connect(path):
    db = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    return closing(db)


def windows(as_of):
    monday = as_of - timedelta(days=as_of.weekday())
    for offset, edition in enumerate(("Past", "Current", "Next"), -1):
        start = monday + timedelta(weeks=offset)
        yield edition, start.isoformat(), (start + timedelta(days=6)).isoformat()


class MappingError(ValueError):
    pass


class Teams:
    def __init__(self, db):
        self.names = dict(db.execute("SELECT team_key,team_name FROM team"))
        self.keys = {}
        for key, name in self.names.items():
            self.keys.setdefault(name.strip().casefold(), []).append(key)

    def resolve(self, name):
        matches = self.keys.get((name or "").strip().casefold(), [])
        if len(matches) != 1:
            raise MappingError(f"Team name must match exactly one team_key, found {len(matches)}")
        return matches[0]


def scoped(db, view, team_key, as_of):
    params = {"team_key": team_key}
    for index, (_, start, end) in enumerate(windows(as_of)):
        params[f"s{index}"], params[f"e{index}"] = start, end
    # Shadow only the week window for this statement, without changing settings.
    prefix = """WITH v_week_window(edition,week_start,week_end) AS (
        VALUES ('Past',:s0,:e0), ('Current',:s1,:e1), ('Next',:s2,:e2)
    )
    """
    return db.execute(prefix + SCOPED[view], params).fetchall()


def freshness(db):
    return dict(db.execute("SELECT DISTINCT dataset, latest_date FROM v_source_freshness"))


def mapped_commits(db, teams, key, start, end):
    rows = db.execute("""
        SELECT DISTINCT team_name, sprint_name, repo, commits, source_file, source_sheet, source_row
        FROM v_devops_commits_by_sprint
        WHERE team_name = :name AND start_date <= :end AND end_date >= :start
    """, {"name": teams.names[key], "start": start, "end": end})
    return [dict(r) for r in rows if teams.resolve(r["team_name"]) == key]


WORK = "v_work_item_sprint"
COMMITS = "v_devops_commits_by_sprint"
REPORTS = {
    "scrum_master": [v for v in sorted(SCOPED) if v.startswith("v_scrum_master_")],
    "agile_team": [v for v in sorted(SCOPED) if v.startswith("v_agile_team_")] + [COMMITS],
    "devops": ["v_devops_prs", "v_devops_pr_times", "v_devops_flow_time", COMMITS,
               "v_devops_copilot_usage", "v_cost_daily"],
    "cxo": ["v_cxo_committed_vs_completed", "v_cxo_delivery_health", "v_cxo_backlog",
            "v_cost_daily", "v_cost_sprint", "v_cost_team_sprint"],
    "product_manager": ["v_product_manager_dependencies", "v_product_manager_releases",
                        "v_product_manager_backlog_health"],
}


def allowed_views(user):
    views = REPORTS[user.role]
    if user.access_scope == "team":
        views = [v for v in views if v in SCOPED or v in (COMMITS, "v_devops_prs", "v_devops_pr_times")]
    return [WORK, *views]


def records(db, ctx, view):
    if view not in allowed_views(ctx.user):
        raise ValueError("Unsupported newspaper view")
    limited = ctx.user.access_scope == "team" or ctx.user.role in ("scrum_master", "agile_team")
    if view in SCOPED:
        rows = scoped(db, view, ctx.key, ctx.as_of)
    elif limited and view == WORK:
        rows = db.execute("SELECT * FROM v_work_item_sprint WHERE team_key=?", (ctx.key,))
    elif limited:
        rows = db.execute(f"SELECT * FROM {view} WHERE team_name=?", (ctx.teams.names[ctx.key],))
    else:
        rows = db.execute(f"SELECT * FROM {view}")

    result = {}
    for row in rows:
        item = dict(row)
        if item.get("team_name") is not None:
            key = ctx.teams.resolve(item["team_name"])
            if item.get("team_key", key) != key or (limited and key != ctx.key):
                raise MappingError("Inconsistent team assignment")
            item["team_key"] = key
        elif limited:
            raise MappingError("Missing team assignment")
        # The stored edition is anchored to the extract. Only scoped SQL uses request dates.
        if view not in SCOPED:
            item.pop("edition", None)
            item.pop("pr_event_type", None)
        identity = (item.get("edition"), item["source_file"], item["source_sheet"], item["source_row"])
        result[identity] = item
    return list(result.values())
