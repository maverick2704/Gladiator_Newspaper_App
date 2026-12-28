from functools import lru_cache
from datetime import timedelta

from ..repository import Teams, connect, mapped_commits, scoped, windows
from .metrics import day

SOURCES = {
    "ado_sprint": "v_agile_team_work_items",
    "burndown": "v_agile_team_burndown",
    "capacity": "v_agile_team_capacity",
    "pull_requests": "v_agile_team_prs",
    "copilot": "v_agile_team_copilot_usage",
}


class CoverageService:
    @staticmethod
    @lru_cache(maxsize=2048)
    def for_team(path, modified, as_of, key):
        _, start, end = list(windows(as_of))[1]
        with connect(path) as db:
            teams = Teams(db)
            sources = {}
            observed = {}
            elapsed = [as_of - timedelta(days=i) for i in range(as_of.weekday()+1)]
            current_snapshot = db.execute("SELECT latest_date FROM v_source_freshness WHERE dataset='work_item' LIMIT 1").fetchone()[0] == as_of.isoformat()
            for source, view in SOURCES.items():
                rows = scoped(db, view, key, as_of)
                days = set()
                for row in rows:
                    if row["edition"] != "Current" or teams.resolve(row["team_name"]) != key:
                        continue
                    if source == "ado_sprint":
                        if current_snapshot and row["status_group"] == "in_progress":
                            days.add("active")
                        days.update(d[:10] for d in (row["completed_date"], row["target_date"])
                                    if d and start <= d[:10] <= as_of.isoformat())
                    elif source == "pull_requests":
                        days.update(day(d) for d in (row["created_at"], row["merged_at"])
                                    if d and start <= day(d) <= as_of.isoformat())
                    elif source == "capacity":
                        days.add("sprint")
                    elif row["day_date"] <= as_of.isoformat():
                        days.add(row["day_date"])
                observed[source] = sorted(days)
                expected = {d.isoformat() for d in elapsed if source != "burndown" or d.weekday()<5}
                sources[source] = "none" if not days else (
                    "full" if source in ("capacity", "ado_sprint", "pull_requests")
                    or expected.issubset(days) else "partial"
                )
            commits = mapped_commits(db, teams, key, start, as_of.isoformat())
            observed["commits"] = sorted({r["repo"] for r in commits})
            sources["commits"] = "full" if commits else "none"
        present = sum(value != "none" for value in sources.values())
        status = "full" if present == len(sources) else "partial" if present else "none"
        unavailable = {name: "No team-level data" for name in ("commits", "copilot")
                       if sources[name] == "none"}
        return {"status": status, "sources": sources, "messages": unavailable, "observed": observed}

    @classmethod
    def get(cls, ctx, key):
        return cls.for_team(ctx.path, ctx.path.stat().st_mtime_ns, ctx.as_of, key)
