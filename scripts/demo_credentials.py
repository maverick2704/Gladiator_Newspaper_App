"""Bootstrap a local demo vault once, or copy one login for a short time."""
import argparse
import os
import secrets
import subprocess
import sys
from pathlib import Path

import bcrypt
from pykeepass import PyKeePass, create_database

from seed_common import ROOT, SEED, DatabasePaths, read_accounts, team_keys, write_lines

VAULT = ROOT / "cleaned_data/prodify.kdbx"
KEY = ROOT / "backend/.private/prodify.key"
ENV = ROOT / "backend/.env"


def create():
    paths = DatabasePaths()
    if any(p.exists() for p in (VAULT, KEY, paths.auth_db_path, ENV)):
        raise SystemExit("Existing local configuration or accounts detected. Refusing to overwrite.")
    lines = SEED.read_text(encoding="utf-8").splitlines()
    accounts = read_accounts(lines, teams=team_keys(paths.newspaper_db_path), allow_empty=True)
    if len(accounts) != 50 or any(row[-1] for row in accounts.values()):
        raise SystemExit("Expected a blank 50-account skeleton.")
    os.umask(0o077)
    KEY.parent.mkdir(exist_ok=True)
    with KEY.open("xb") as key:
        key.write(secrets.token_bytes(32))
    vault = create_database(str(VAULT), keyfile=str(KEY))
    for username, (number, role, scope, team, _) in accounts.items():
        password = secrets.token_urlsafe(24)
        vault.add_entry(vault.root_group, username, username, password,
                        url="http://localhost:5173/login", notes=f"{role} / {team}")
        lines[number - 1] += bcrypt.hashpw(password.encode(), bcrypt.gensalt(12)).decode()
    vault.save()
    if len(PyKeePass(str(VAULT), keyfile=str(KEY)).entries) != len(accounts):
        raise SystemExit("Vault verification failed.")
    with ENV.open("x") as env:
        env.write((ROOT / "backend/.env.example").read_text().replace(
            "JWT_SECRET=", "JWT_SECRET=" + secrets.token_urlsafe(48), 1))
    write_lines(SEED, lines)
    subprocess.run([sys.executable, str(ROOT / "scripts/seed_users.py")], check=True)


def copy(username):
    vault = PyKeePass(str(VAULT), keyfile=str(KEY))
    entry = vault.find_entries(username=username, first=True)
    if not entry:
        raise SystemExit("Unknown username.")
    # Remain the X11 clipboard owner only while the helper runs.
    with subprocess.Popen(["xclip", "-selection", "clipboard", "-quiet"],
                          stdin=subprocess.PIPE, stderr=subprocess.DEVNULL) as proc:
        proc.stdin.write(entry.password.encode())
        proc.stdin.close()
        try:
            print("Paste into the password field within 30 seconds.", flush=True)
            proc.wait(timeout=30)
            if proc.returncode:
                raise SystemExit("Clipboard unavailable. Use the KeePass vault instead.")
        except subprocess.TimeoutExpired:
            proc.terminate()
        except KeyboardInterrupt:
            proc.terminate()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_mutually_exclusive_group(required=True)
    commands.add_argument("--create", action="store_true")
    commands.add_argument("--copy", metavar="USERNAME")
    args = parser.parse_args()
    if args.create:
        create()
    else:
        copy(args.copy)
