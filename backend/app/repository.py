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


def records(db, ctx, view):
    if view in SCOPED:
        rows = scoped(db, view, ctx.key, ctx.as_of)
    elif view == "v_work_item_sprint":
        rows = db.execute("SELECT * FROM v_work_item_sprint")
    elif view == "v_cost_daily":
        rows = db.execute("SELECT * FROM v_cost_daily")
    elif view == "v_devops_prs":
        rows = db.execute("""
            SELECT DISTINCT team_name, repo, pr_number, created_at, merged_at, state,
                   source_file, source_sheet, source_row FROM v_devops_prs
        """)
    else:
        raise ValueError("Unsupported newspaper view")

    result = []
    for row in rows:
        item = dict(row)
        if "team_name" in item:
            key = ctx.teams.resolve(item["team_name"])
            if item.get("team_key", key) != key or (view in SCOPED and key != ctx.key):
                raise MappingError("Inconsistent team assignment")
            item["team_key"] = key
            if ctx.user.access_scope == "team" and key != ctx.key:
                continue
        result.append(item)
    return result
