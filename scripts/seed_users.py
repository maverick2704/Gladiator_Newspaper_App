"""Validate the entire seed, then synchronize accounts in one transaction."""
import argparse
import os
import sqlite3
from contextlib import closing
from pathlib import Path

from seed_common import DatabasePaths, ROOT, SEED, read_accounts, team_keys

SCHEMA = """
BEGIN IMMEDIATE;
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    display_name TEXT,
    role_id TEXT NOT NULL CHECK (role_id IN
        ('devops','cxo','scrum_master','product_manager','agile_team')),
    access_scope TEXT NOT NULL CHECK (access_scope IN ('all','team')),
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0,1)),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CHECK (role_id != 'agile_team' OR access_scope = 'team')
);
CREATE TABLE IF NOT EXISTS user_team (
    user_id INTEGER NOT NULL UNIQUE REFERENCES users(id),
    team_key TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS app_config (key TEXT PRIMARY KEY, value TEXT NOT NULL);
INSERT OR IGNORE INTO app_config VALUES ('default_team','mosaichub');
"""


def synchronize(db, accounts, teams):
    db.execute("PRAGMA foreign_keys=ON")
    db.executescript(SCHEMA)
    default = db.execute("SELECT value FROM app_config WHERE key='default_team'").fetchone()[0]
    if default not in teams:
        raise SystemExit("Invalid app_config default_team: expected an exact team_key.")
    existing = dict(db.execute("SELECT username, is_active FROM users"))
    disabled = 0
    for name, active in existing.items():
        if active and name not in accounts:
            db.execute("UPDATE users SET is_active=0 WHERE username=?", (name,))
            disabled += 1
    for name, (_, role, scope, team, digest) in accounts.items():
        db.execute("""
            INSERT INTO users(username, password_hash, display_name, role_id, access_scope)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(username) DO UPDATE SET password_hash=excluded.password_hash,
                role_id=excluded.role_id, access_scope=excluded.access_scope, is_active=1
        """, (name, digest, name.replace("_", " ").title(), role, scope))
        uid = db.execute("SELECT id FROM users WHERE username=?", (name,)).fetchone()[0]
        if scope == "team":
            db.execute("""
                INSERT INTO user_team(user_id,team_key) VALUES (?,?)
                ON CONFLICT(user_id) DO UPDATE SET team_key=excluded.team_key
            """, (uid, team))
        else:
            db.execute("DELETE FROM user_team WHERE user_id=?", (uid,))
    created = len(accounts.keys() - existing.keys())
    return created, len(accounts) - created, disabled, len(accounts)


def main():
    paths = DatabasePaths()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=Path, default=SEED)
    parser.add_argument("--auth-db", type=Path, default=paths.auth_db_path)
    args = parser.parse_args()
    target = args.auth_db.resolve()
    for protected in (paths.newspaper_db_path, ROOT / "cleaned_data/newspaper.db", args.seed):
        if target == protected.resolve() or (target.exists() and target.samefile(protected)):
            parser.error("Auth database must be separate from the newspaper and seed.")
    teams = team_keys(paths.newspaper_db_path)
    lines = args.seed.read_text(encoding="utf-8").splitlines()
    accounts = read_accounts(lines, teams=teams)
    os.umask(0o077)
    with closing(sqlite3.connect(target)) as db, db:
        created, updated, disabled, total = synchronize(db, accounts, teams)
    print(f"created={created} updated={updated} disabled={disabled} total={total}")


if __name__ == "__main__":
    main()
