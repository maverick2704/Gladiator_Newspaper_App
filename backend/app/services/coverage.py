from functools import lru_cache

from ..repository import Teams, connect, mapped_commits, scoped, windows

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
            for source, view in SOURCES.items():
                rows = scoped(db, view, key, as_of)
                days = set()
                for row in rows:
                    if row["edition"] != "Current" or teams.resolve(row["team_name"]) != key:
                        continue
                    if source == "ado_sprint":
                        days.update(d[:10] for d in (row["completed_date"], row["target_date"])
                                    if d and start <= d[:10] <= end)
                    elif source == "pull_requests":
                        days.update(d[:10] for d in (row["created_at"], row["merged_at"])
                                    if d and start <= d[:10] <= end)
                    elif source == "capacity":
                        days.add("sprint")
                    else:
                        days.add(row["day_date"])
                sources[source] = "none" if not days else (
                    "full" if source in ("capacity", "ado_sprint", "pull_requests")
                    or len(days) == 7 else "partial"
                )
            sources["commits"] = "full" if mapped_commits(db, teams, key, start, end) else "none"
        present = sum(value != "none" for value in sources.values())
        status = "full" if present == len(sources) else "partial" if present else "none"
        unavailable = {name: "No team-level data" for name in ("commits", "copilot")
                       if sources[name] == "none"}
        return {"status": status, "sources": sources, "messages": unavailable}

    @classmethod
    def get(cls, ctx, key):
        return cls.for_team(ctx.path, ctx.path.stat().st_mtime_ns, ctx.as_of, key)
