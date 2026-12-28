"""Validate local demo credentials and synchronize the existing auth database."""
import argparse
import csv
import os
import sqlite3
import subprocess
import sys
from contextlib import closing
from pathlib import Path
from tempfile import NamedTemporaryFile

import bcrypt

from seed_common import ROOT, SEED, DatabasePaths, read_accounts, team_keys

CREDENTIALS = ROOT / "cleaned_data/credentials.txt"


def read_credentials(path):
    with path.open("r", encoding="utf-8", newline="") as source:
        reader = csv.reader(source, strict=True)
        if next(reader, None) != ["username", "password"]:
            raise SystemExit("Line 1: expected username,password header")
        accounts = {}
        for number, row in enumerate(reader, 2):
            if len(row) != 2:
                raise SystemExit(f"Line {number}: expected two columns")
            username, password = row
            if not username or username.strip() != username or not password:
                raise SystemExit(f"Line {number}: empty or invalid username or password")
            if username in accounts:
                raise SystemExit(f"Line {number}: duplicate username")
            accounts[username] = password
    return accounts


def seed(credentials_path=CREDENTIALS, auth_path=None):
    paths = DatabasePaths()
    auth_path = Path(auth_path or paths.auth_db_path).resolve()
    accounts = read_credentials(Path(credentials_path))
    roster = read_accounts(SEED.read_text(encoding="utf-8").splitlines(),
                           teams=team_keys(paths.newspaper_db_path), allow_empty=True)
    if len(roster) != 50 or set(accounts) != set(roster):
        raise SystemExit("Expected exactly the 50 accounts defined by the seed roster")
    if auth_path == paths.newspaper_db_path or auth_path == Path(credentials_path).resolve():
        raise SystemExit("Authentication database path is invalid")

    existing = {}
    if auth_path.exists():
        with closing(sqlite3.connect(auth_path.as_uri() + "?mode=ro", uri=True)) as db:
            existing = dict(db.execute("SELECT username,password_hash FROM users"))

    lines = []
    for username, (_, role, scope, team, _) in roster.items():
        password = accounts[username].encode("utf-8")
        if len(password) > 72:
            raise SystemExit(f"Password exceeds bcrypt limit for {username}")
        old = existing.get(username)
        try:
            unchanged = bool(old and bcrypt.checkpw(password, old.encode("ascii")))
        except (ValueError, UnicodeError):
            unchanged = False
        digest = old if unchanged else bcrypt.hashpw(password, bcrypt.gensalt(rounds=12)).decode("ascii")
        lines.append("|".join((username, role, scope, team, digest)))

    os.umask(0o077)
    with NamedTemporaryFile("w", dir=ROOT / "cleaned_data", prefix=".seed-",
                            suffix=".txt", delete=False, encoding="utf-8") as output:
        temporary = Path(output.name)
        output.write("\n".join(lines) + "\n")
    try:
        subprocess.run([sys.executable, str(ROOT / "scripts/seed_users.py"),
                        "--seed", str(temporary), "--auth-db", str(auth_path)], check=True)
    finally:
        temporary.unlink(missing_ok=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--credentials", type=Path, default=CREDENTIALS)
    parser.add_argument("--auth-db", type=Path)
    args = parser.parse_args()
    seed(args.credentials, args.auth_db)
