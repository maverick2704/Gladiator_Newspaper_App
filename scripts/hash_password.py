"""Write bcrypt hashes directly to the seed file without displaying them."""
import argparse
import warnings
from getpass import GetPassWarning, getpass
from pathlib import Path

import bcrypt

from seed_common import SEED, read_accounts, write_lines


def prompt_hash(username):
    with warnings.catch_warnings():
        warnings.simplefilter("error", GetPassWarning)
        try:
            password = getpass(f"Password for {username}: ").encode()
            confirm = getpass("Confirm password: ").encode()
        except (GetPassWarning, EOFError, KeyboardInterrupt):
            raise SystemExit("Password entry cancelled or no secure terminal available.") from None
    if not 1 <= len(password) <= 72 or password != confirm:
        raise SystemExit("Passwords must match and contain 1 to 72 UTF-8 bytes.")
    return bcrypt.hashpw(password, bcrypt.gensalt(rounds=12)).decode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=Path, default=SEED)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--fill", action="store_true")
    mode.add_argument("--user")
    args = parser.parse_args()
    lines = args.seed.read_text(encoding="utf-8").splitlines()
    accounts = read_accounts(lines, allow_empty=True)
    if args.fill:
        names = [name for name, row in accounts.items() if not row[-1]]
    else:
        name = args.user if args.user is not None else input("Seed username: ")
        if name not in accounts:
            raise SystemExit("Unknown username.")
        names = [name]
    for name in names:
        index = accounts[name][0] - 1
        lines[index] = lines[index].rsplit("|", 1)[0] + "|" + prompt_hash(name)
        write_lines(args.seed, lines)


if __name__ == "__main__":
    main()
