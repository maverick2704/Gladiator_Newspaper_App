"""Correct the Phase 1 display name without opening the user or seed records."""
import sqlite3
from contextlib import closing

from seed_common import DatabasePaths, ROOT, team_keys


def main():
    paths = DatabasePaths()
    auth = paths.auth_db_path
    if not auth.is_file():
        raise SystemExit("Existing auth.db required.")
    for path in (paths.newspaper_db_path, ROOT / "cleaned_data/newspaper.db"):
        if auth.samefile(path):
            raise SystemExit("Auth database must be separate from newspaper.db.")
    if "mosaichub" not in team_keys(paths.newspaper_db_path):
        raise SystemExit("Missing team_key mosaichub.")
    with closing(sqlite3.connect(auth.as_uri() + "?mode=rw", uri=True)) as db, db:
        db.execute("""UPDATE app_config SET value='mosaichub'
                      WHERE key='default_team' AND value='MosaicHub'""")
        if db.execute("SELECT value FROM app_config WHERE key='default_team'").fetchone() != ("mosaichub",):
            raise SystemExit("Unexpected default_team. No changes made.")


if __name__ == "__main__":
    main()
