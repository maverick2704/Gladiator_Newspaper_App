"""Add missing fixed and team accounts, preserving existing passwords."""
import argparse
import re
from pathlib import Path

from seed_common import DatabasePaths, FIXED, SEED, read_accounts, team_keys, write_lines


def build(path, teams):
    lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    existing = read_accounts(lines, allow_empty=True)
    required = {name: (role, "all", "-") for name, role in FIXED.items()}
    for team in sorted(teams):
        slug = re.sub("[^a-z0-9]", "_", team.lower())
        username = "agile_" + slug
        if username in required:
            raise SystemExit("Duplicate generated team username.")
        required[username] = ("agile_team", "team", team)

    for name, fields in required.items():
        if name in existing:
            if existing[name][1:4] != fields:
                raise SystemExit(f"Line {existing[name][0]}: conflicting account assignment")
        else:
            lines.append("|".join((name, *fields, "")))
    if required.keys() - existing.keys():
        write_lines(path, lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=Path, default=SEED)
    build(parser.parse_args().seed, team_keys(DatabasePaths().newspaper_db_path))
