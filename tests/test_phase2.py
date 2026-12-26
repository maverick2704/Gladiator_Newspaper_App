import secrets
import sqlite3
import subprocess
import sys
from pathlib import Path

import bcrypt
import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def accounts(tmp_path, monkeypatch):
    path = tmp_path / "auth.db"
    seed = tmp_path / "test.txt"
    monkeypatch.setenv("JWT_SECRET", secrets.token_hex(32))
    monkeypatch.setenv("AUTH_DB_PATH", str(path))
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


def login(client, username, password):
    return client.post("/auth/login", json={"username": username, "password": password})


def test_access(accounts):
    client, password, path = accounts
    for route in ("/auth/me", "/newspaper/me", "/teams", "/sources/test/1", "/export", "/meta/freshness"):
        assert client.get(route).status_code == 401
    for name, secret in [("unknown", password), ("scrum_user", secrets.token_hex())]:
        response = login(client, name, secret)
        assert response.status_code == 401
        assert response.json() == {"detail": "Invalid username or password"}

    for username, role in [("cxo_user", "cxo"), ("pm_user", "product_manager"),
                           ("devops_user", "devops"), ("scrum_user", "scrum_master"),
                           ("agile_quickledger", "agile_team")]:
        response = login(client, username, password)
        assert response.status_code == 200
        assert "httponly" in response.headers["set-cookie"].lower()
        user = client.get("/auth/me").json()
        assert user["default_team"] == "mosaichub"
        paper = client.get("/newspaper/me?role=cxo").json()
        assert paper["role"] == role
        assert len(paper["editions"]) == 3
        if role == "scrum_master":
            assert paper["team_key"] == "mosaichub"
            assert client.get("/newspaper/me?team=unknown").status_code == 400
            assert client.get("/newspaper/me?team=quickledger").json()["team_key"] == "quickledger"
            assert len(client.get("/teams").json()) == 46
            other = paper["editions"][0]["source"]["ids"][0]
        if role in ("scrum_master", "agile_team"):
            import json
            sample = {k: paper[k] for k in ("role", "team_key", "as_of")}
            sample["editions"] = [{k: e[k] for k in ("edition", "headline")} for e in paper["editions"]]
            sample["editions"][-1]["source"] = paper["editions"][-1]["source"]
            print(json.dumps(user), json.dumps(sample))
            for edition in paper["editions"]:
                for metric in edition["metrics"]:
                    ref = metric["source"]
                    if ref["ids"]:
                        row = client.get(f"/sources/{ref['view']}/{ref['ids'][0]}").json()
                        assert row["team_key"] == paper["team_key"]
    assert client.get("/teams").status_code == 403
    assert client.get("/newspaper/me?team=mosaichub").status_code == 403
    assert client.get(f"/sources/v_agile_team_work_items/{other}").status_code == 404
    assert client.get("/sources/v_cost_daily/1").status_code == 404
    assert client.get("/export?team=mosaichub").status_code == 403
    html = client.get("/export").text.lower()
    assert "quickledger" in html and "mosaichub" not in html
    with sqlite3.connect(path) as db:
        db.execute("UPDATE user_team SET team_key='mosaichub' WHERE team_key='quickledger'")
    assert client.get("/newspaper/me").json()["team_key"] == "mosaichub"
    with db:
        db.execute("UPDATE users SET is_active=0")
    assert client.get("/auth/me").status_code == 401
    assert login(client, "scrum_user", password).status_code == 401
    assert client.post("/auth/logout").status_code == 204
    assert not client.cookies
    db.close()


def test_migrate_and_validate_default(accounts):
    _, _, path = accounts
    with sqlite3.connect(path) as db:
        db.execute("UPDATE app_config SET value='MosaicHub' WHERE key='default_team'")
    result = subprocess.run([sys.executable, "scripts/seed_users.py", "--seed",
                             path.with_name("test.txt"), "--auth-db", path], capture_output=True)
    assert result.returncode and b"Invalid app_config default_team" in result.stderr
    assert db.execute("SELECT value FROM app_config").fetchone() == ("MosaicHub",)
    subprocess.run([sys.executable, "scripts/migrate_default_team.py"], check=True)
    assert db.execute("SELECT value FROM app_config").fetchone() == ("mosaichub",)
    db.close()


def test_week_and_coverage(accounts):
    client, password, _ = accounts
    login(client, "scrum_user", password)
    roster = client.get("/teams?as_of=2026-12-23").json()
    for team in roster:
        assert len(team["coverage"]["sources"]) == 6
        paper = client.get("/newspaper/me", params={"team": team["team_key"]}).json()
        assert paper["team_key"] == team["team_key"]
    paper = client.get("/newspaper/me?as_of=2027-03-01").json()
    assert paper["editions"][1]["start"] == "2027-03-01"
    assert paper["editions"][1]["headline"] == "No data for this period"
    assert paper["editions"][1]["metrics"][0]["status"] == "Data not updated since 2026-12-23"
    login(client, "agile_astralearn", password)
    paper = client.get("/newspaper/me").json()
    assert paper["coverage"]["sources"]["copilot"] == "none"
    assert all(metric["value"] is None for e in paper["editions"] for metric in e["metrics"]
               if metric["label"] == "Copilot interactions")
