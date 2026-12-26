"""Shared validation for the offline account provisioning commands."""
import re
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backend.app.config import DatabasePaths

SEED = ROOT / "backend/seed/users_seed.txt"
FIXED = {
    "scrum_user": "scrum_master",
    "cxo_user": "cxo",
    "devops_user": "devops",
    "pm_user": "product_manager",
}
ROLES = {*FIXED.values(), "agile_team"}
HASH = re.compile(r"\$2[ab]\$(?:0[4-9]|[12][0-9]|3[01])\$[./A-Za-z0-9]{53}")


def read_accounts(lines, *, teams=None, allow_empty=False):
    accounts = {}
    for number, line in enumerate(lines, 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        error = f"Line {number}: "
        parts = line.split("|")
        if len(parts) != 5:
            raise SystemExit(error + "expected five fields")
        name, role, scope, team, digest = parts
        if not name or name.strip() != name or not name.isprintable():
            raise SystemExit(error + "invalid username")
        if name in accounts:
            raise SystemExit(error + "duplicate username")
        if role not in ROLES or scope not in ("all", "team"):
            raise SystemExit(error + "invalid role or scope")
        if role == "agile_team" and scope != "team":
            raise SystemExit(error + "agile_team requires team scope")
        if scope == "all" and team != "-":
            raise SystemExit(error + "all scope requires '-'")
        if scope == "team" and (team in ("", "-") or (teams is not None and team not in teams)):
            raise SystemExit(error + "unknown team")
        if not (allow_empty and not digest) and not HASH.fullmatch(digest):
            raise SystemExit(error + "invalid or missing bcrypt hash")
        accounts[name] = (number, role, scope, team, digest)
    return accounts


def write_lines(path, lines):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile("w", dir=path.parent, delete=False, encoding="utf-8") as out:
        tmp = Path(out.name)
        try:
            out.write("\n".join(lines) + "\n")
            out.close()
            tmp.replace(path)
        finally:
            tmp.unlink(missing_ok=True)


def team_keys(path):
    # Only offline provisioning may read the team catalogue directly.
    import sqlite3
    from contextlib import closing

    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        return {row[0] for row in db.execute("SELECT team_key FROM team")}
