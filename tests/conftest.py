import secrets
import subprocess
import sys

import bcrypt
import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def accounts(tmp_path, monkeypatch):
    path = tmp_path / "auth.db"
    seed = tmp_path / "test.txt"
    monkeypatch.setenv("JWT_SECRET", secrets.token_hex(32))
    monkeypatch.setenv("AUTH_DB_PATH", str(path))
    monkeypatch.setenv("COOKIE_SECURE", "false")
    password = secrets.token_urlsafe()
    digest = bcrypt.hashpw(password.encode(), bcrypt.gensalt(rounds=4)).decode()
    subprocess.run([sys.executable, "scripts/build_seed_file.py", "--seed", seed], check=True)
    lines = seed.read_text().splitlines()
    assert len(lines) == 50
    seed.write_text("\n".join(line + digest for line in lines))
    subprocess.run([sys.executable, "scripts/seed_users.py", "--seed", seed, "--auth-db", path],
                   check=True, capture_output=True)
    from backend.app.main import create_app
    with TestClient(create_app()) as client:
        yield client, password, path
