from dataclasses import dataclass
from datetime import date
from pathlib import Path

from fastapi import Depends, HTTPException

from ..auth.deps import get_current_user, settings
from ..auth.schemas import User
from ..repository import Teams, connect


@dataclass
class Context:
    user: User
    key: str
    as_of: date
    teams: Teams
    path: Path


def resolve(team: str | None = None, as_of: date | None = None,
            user: User = Depends(get_current_user), config=Depends(settings)):
    if user.access_scope == "team":
        key = user.team
        if not key or (team is not None and team != key):
            raise HTTPException(403, "Access denied")
    else:
        key = user.default_team if team is None else team
    with connect(config.newspaper_db_path) as db:
        teams = Teams(db)
        if key not in teams.names:
            raise HTTPException(400, "Unknown team_key")
        if as_of is None:
            as_of = date.fromisoformat(db.execute("SELECT as_of_date FROM v_week_window LIMIT 1").fetchone()[0])
    if not 2 <= as_of.year <= 9998:
        raise HTTPException(400, "Date outside supported range")
    return Context(user, key, as_of, teams, config.newspaper_db_path)
