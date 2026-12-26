from collections import Counter
from datetime import date
import sqlite3

import pytest

from backend.app.config import DatabasePaths
from backend.app.repository import SCOPED, Teams, MappingError, connect, scoped


@pytest.mark.parametrize("view", sorted(SCOPED))
def test_parity(view):
    with connect(DatabasePaths().newspaper_db_path) as db:
        expected = db.execute(f"SELECT * FROM {view} WHERE team_name='MosaicHub'").fetchall()
        actual = scoped(db, view, "mosaichub", date(2026, 12, 23))
        print(view, len(actual))
        assert expected and Counter(actual) == Counter(expected)


def test_catalog():
    with connect(DatabasePaths().newspaper_db_path) as db:
        teams = Teams(db)
        assert len(teams.names) == 46
        for key, name in teams.names.items():
            assert teams.resolve(name) == key
        assert teams.resolve("MosaicHub") == "mosaichub"
        for view in SCOPED:
            for row in db.execute(f"SELECT DISTINCT team_name FROM {view}"):
                teams.resolve(row[0])


def test_mapping_errors():
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE team(team_key, team_name)")
    db.execute("INSERT INTO team VALUES ('a','Example'),('b','example')")
    teams = Teams(db)
    db.close()
    for name, count in [("Other", 0), ("Example", 2)]:
        with pytest.raises(MappingError, match=f"found {count}"):
            teams.resolve(name)
