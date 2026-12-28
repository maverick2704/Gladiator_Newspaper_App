from datetime import date
from hashlib import sha256

import pytest

from backend.app.auth.schemas import User
from backend.app.config import DatabasePaths
from backend.app.repository import Teams, connect, records, windows
from backend.app.router import source
from backend.app.services.metrics import day
from backend.app.services.newspaper import build
from backend.app.services.team_resolver import Context


@pytest.fixture(scope="module")
def context():
    path = DatabasePaths().newspaper_db_path
    before = sha256(path.read_bytes()).digest()
    with connect(path) as db:
        teams = Teams(db)

    def make(role, key="mosaichub", anchor="2026-12-23"):
        agile = role == "agile_team"
        user = User(username="test", role=role, display_name=None, default_team="mosaichub",
                    team=key if agile else None, access_scope="team" if agile else "all")
        return Context(user, key, date.fromisoformat(anchor), teams, path)
    yield make
    assert sha256(path.read_bytes()).digest() == before


def facts(paper, index=1):
    return {m["label"]: m for m in paper["editions"][index]["metrics"]}


def test_boundaries(context):
    assert day("2026-12-14T01:32:14+05:30") == "2026-12-13"
    assert list(windows(date(2026,12,27)))[2] == ("Next","2026-12-28","2027-01-03")
    paper = build(context("devops", anchor="2026-12-21"))
    assert all(source("v_devops_prs", i, context("devops"))["merged_at"][:10] <= "2026-12-21"
               for i in facts(paper)["PRs merged"]["source"]["ids"])
    assert "Pending PRs" not in facts(paper)


def test_pr_events_and_nulls(context):
    ctx = context("devops")
    paper = build(ctx)
    past, current = facts(paper,0), facts(paper)
    for edition, label, expected, contains in [
        (past,"PRs opened",26,True), (past,"PRs merged",25,False),
        (current,"PRs opened",15,False), (current,"PRs merged",11,True)
    ]:
        metric = edition[label]
        assert metric["value"] == expected == len(set(metric["source"]["ids"]))
        assert (83 in metric["source"]["ids"]) == contains
    assert past["Average review hours"]["missing"] == 1
    assert current["Average review hours"]["value"] == 10.09
    assert current["Merged without recorded approval"]["value"] == 0
    assert current["Sprint 24 · Commits"]["value"] == 48
    assert "Sprint 24 · Commits" not in past
    assert current["Copilot interactions"]["status"] == "Data not updated since 2026-12-22"


def test_portfolio(context):
    paper = build(context("cxo"))
    assert len(paper["comparison"]) == 46
    assert all("coverage" in t for t in paper["comparison"])
    assert facts(paper,0)["Items completed"]["value"] == 262
    assert facts(paper)["Items completed"]["value"] == 171
    assert facts(paper)["Items completed"]["status"] == "OK"
    assert facts(paper)["Copilot net cost (USD)"]["value"] == 7363.88
    assert facts(paper)["Sprint 24 · Delivery ratio (%)"]["value"] == 14.03
    assert facts(paper,2)["Open items due"]["value"] == 59
    pm = build(context("product_manager"))
    assert facts(pm)["Targets met on time (%)"]["value"] == 29.41
    assert facts(pm)["Open predecessor links"]["value"] == 9
    assert facts(pm,2)["Open items due"]["value"] == 56


def test_sprint_context(context):
    ctx = context("scrum_master")
    paper = build(ctx)
    metrics = facts(paper)
    assert metrics["Sprint 24 · Planned hours per day"]["value"] == 24
    assert metrics["Sprint 24 · People over daily capacity"]["value"] == 0
    assert metrics["Sprint 24 · Checks failed (%)"]["value"] == 55.05
    assert metrics["Overdue open items"]["value"] == 41
    assert any(a["label"] == "Remaining work increased" for a in paper["editions"][1]["attention"])
    assert source("v_scrum_master_stability",92,ctx,"Current")["edition"] == "Current"
    assert source("v_agile_team_work_items",622,context("agile_team"),"Next")["edition"] == "Next"


@pytest.mark.parametrize("role", ["agile_team","scrum_master"])
def test_all_team_references(context, role):
    for key in context(role).teams.names:
        ctx = context(role,key)
        paper = build(ctx)
        with connect(ctx.path) as db:
            cache = {}
            extra = paper["followups"] + [p for panel in paper["insights"] for p in panel["points"]]
            for point in extra:
                ref = point["source"]
                assert ref["ids"]
                if ref["view"] not in cache:
                    cache[ref["view"]] = records(db,ctx,ref["view"])
                for i,sheet in zip(ref["ids"],ref["sheets"], strict=True):
                    assert any(r["team_key"]==key and r["source_row"]==i and r["source_sheet"]==sheet
                               and r.get("edition",ref["edition"])==ref["edition"] for r in cache[ref["view"]])
            for edition in paper["editions"]:
                for fact in edition["metrics"] + edition["attention"]:
                    ref = fact["source"]
                    view = ref["view"]
                    if view not in cache:
                        cache[view] = records(db,ctx,view)
                    assert len(ref["ids"]) == len(ref["sheets"])
                    for i,sheet in zip(ref["ids"],ref["sheets"]):
                        matches = [r for r in cache[view] if r["source_row"] == i
                                   and r["source_sheet"] == sheet
                                   and r.get("edition",ref["edition"]) == edition["edition"]]
                        assert len(matches)==1 and matches[0]["team_key"]==key


def test_source_sheet_and_coverage(context):
    ctx = context("devops")
    current = facts(build(ctx))
    ref = current["Sprint 24 · Commits"]["source"]
    rows = [source(ref["view"], i, ctx, ref["edition"], sheet)
            for i,sheet in zip(ref["ids"],ref["sheets"])]
    assert all(row["sprint_name"]=="Sprint 24" for row in rows)
    assert sum(r["commits"] for r in rows) == 48
    agile = build(context("agile_team"))
    assert agile["coverage"]["sources"]["burndown"] == "full"
    assert agile["coverage"]["sources"]["copilot"] == "partial"
    assert facts(agile)["Pending PRs"]["coverage_source"]["ids"]
    assert facts(agile)["Sprint 24 · Commits"]["value"] is None
    earlier = build(context("agile_team", anchor="2026-12-01"))
    assert facts(earlier,2)["Open items due"]["value"] is None


def test_specialist_charts(context):
    def panels(role):
        return {p["title"]:p["points"] for p in build(context(role))["insights"]}

    scrum = panels("scrum_master")
    assert [p["value"] for p in scrum["Sprint 24 burndown"]] == [22,22,29.5,29,29,36]
    assert sum(p["value"] for p in scrum["Daily capacity"]) == 24
    agile = panels("agile_team")
    assert sum(p["value"] for p in agile["Work mix"]) == 86
    assert sum(p["value"] for p in agile["Copilot activity"] if p["source"]["edition"]=="Current") == 6
    dev = panels("devops")
    assert sum(p["value"] for p in dev["Review time"]) == 11
    assert sum(p["value"] for p in dev["Repositories"]) == 48
    assert sum(p["value"] for p in dev["AI models"]) == 2059
    pm = panels("product_manager")
    assert sum(p["value"] for p in pm["Target calendar"] if p["source"]["edition"]=="Next") == 56
    assert [p["value"] for p in panels("cxo")["Commitment"]] == [384.9,54]


def test_reader_data_status(context):
    paper = build(context("agile_team"))
    summary = {d["view"]: d for d in paper["datasets"]}
    assert summary["v_work_item_sprint"]["rows"] == 142
    assert summary["v_agile_team_work_items"]["rows"] == 113
    assert summary["v_agile_team_prs"]["rows"] == 15
    assert summary["v_devops_commits_by_sprint"]["rows"] == 0
    assert summary["v_agile_team_copilot_usage"]["status"] == "Data not updated since 2026-12-22"
    assert summary["v_agile_team_capacity"]["latest"] is None


def test_reader_export(context):
    from backend.app.services.html_export import render

    paper = build(context("agile_team", "quickledger"))
    paper["editions"][0]["headline"] = "<script>test</script>"
    html = render(paper)
    assert "&lt;script&gt;" in html and "<script>" not in html
    assert "quickledger" in html and "mosaichub" not in html.lower()
    assert "v_work_item_sprint" in html and "Data coverage" in html
    assert all(f"{edition} week" in html for edition in ("Past", "Current", "Next"))


def test_edition_audit(context):
    """Compare the reference edition to independent SQL selections across all 95 scopes."""
    from backend.app.services.html_export import render
    from backend.app.repository import allowed_views
    from decimal import Decimal, ROUND_HALF_UP

    with connect(context("cxo").path) as db:
        for role in ("devops", "cxo", "product_manager", "agile_team", "scrum_master"):
            scoped = role in ("scrum_master", "agile_team")
            for key in context(role).teams.names if scoped else ["mosaichub"]:
                ctx = context(role, key)
                paper = build(ctx)
                html = render(paper)
                lookup = {}
                for view in allowed_views(ctx.user):
                    for r in records(db, ctx, view):
                        if scoped:
                            assert r["team_key"] == key
                        identity = (view, r.get("edition"), r["source_sheet"], r["source_row"])
                        assert identity not in lookup
                        lookup[identity] = r

                def resolve(ref):
                    rows = []
                    pairs = list(zip(ref["sheets"], ref["ids"], strict=True))
                    assert len(pairs) == len(set(pairs)), (role, key, ref["view"])
                    for sheet, index in pairs:
                        identity = (ref["view"], ref["edition"], sheet, index)
                        row = lookup.get(identity) or lookup[ref["view"], None, sheet, index]
                        assert row["source_file"] == ref["file"]
                        rows.append(row)
                    return rows

                for item in paper["followups"] + [p for panel in paper["insights"] for p in panel["points"]]:
                    assert resolve(item["source"])
                for team in paper.get("comparison", []):
                    rows = resolve(team["source"])
                    assert all(r["team_key"] == team["team_key"] for r in rows)
                    assert len(team["coverage"]["sources"]) == 6
                    if rows:
                        assert (team["efficiency"], team["value_delivered"]) == (rows[0]["metric_x"], rows[0]["metric_y"])

                for i, edition in enumerate(paper["editions"]):
                    lead = next((f for f in edition["metrics"] if f["grain"] != "sprint" and f["value"] is not None), None)
                    assert edition["source"] == (lead.get("coverage_source", lead["source"]) if lead else None)
                    assert edition["headline"] in html
                    if not lead:
                        assert edition["headline"] == "No data for this period"
                    for alert in edition["attention"]:
                        assert resolve(alert["source"])
                    for fact in edition["metrics"]:
                        rows = resolve(fact["source"])
                        if "coverage_source" in fact:
                            assert fact["value"] == 0 and not rows and resolve(fact["coverage_source"])
                        if fact["value"] is None:
                            assert not rows
                            continue
                        assert rows or "coverage_source" in fact
                        if fact["grain"] == "sprint":
                            assert i == 1 and fact["sprint"] == "Sprint 24"
                            assert all(r.get("sprint_name", r.get("current_sprint")) == fact["sprint"] for r in rows)
                        op, _, field = fact["formula"].partition(" ")
                        if op in ("Sum", "Average") and rows:
                            values = [Decimal(str(r[field])) for r in rows]
                            total = sum(values) / (len(values) if op == "Average" else 1)
                            assert total.quantize(Decimal(".01"), rounding=ROUND_HALF_UP) == Decimal(str(fact["value"]))
                            if "missing_source" in fact:
                                excluded = resolve(fact["missing_source"])
                                assert len(excluded) == fact["missing"] and all(r[field] is None for r in excluded)

                    start, end = [("2026-12-14","2026-12-20"), ("2026-12-21","2026-12-23"),
                                  ("2026-12-28","2027-01-03")][i]
                    product = role == "product_manager"
                    label = "Open items due" if i == 2 else ("Features and stories completed" if product else "Items completed")
                    expected = db.execute("""
                        SELECT source_row FROM v_work_item_sprint
                        WHERE (:team IS NULL OR team_key=:team)
                          AND (NOT :product OR issue_type IN ('User Story','Feature'))
                          AND CASE WHEN :future THEN status_group IN ('in_progress','not_started')
                                  AND date(target_date) BETWEEN :start AND :end
                              ELSE status_group='done' AND date(completed_date) BETWEEN :start AND :end END
                    """, dict(team=key if scoped else None, product=product, future=i==2, start=start,end=end))
                    check_count(facts(paper,i)[label], expected)
                    if i == 2:
                        continue
                    if role in ("devops", "agile_team"):
                        for label, field in [("PRs opened","created_at"), ("PRs merged","merged_at")]:
                            expected = db.execute(f"""
                                SELECT DISTINCT source_row FROM v_devops_prs
                                WHERE date({field}) BETWEEN ? AND ? AND (? IS NULL OR team_name=?)
                                  AND (?='created_at' OR is_merged=1)
                            """, (start,end,key if scoped else None,ctx.teams.names[key],field))
                            check_count(facts(paper,i)[label], expected)
                    if role in ("devops","cxo"):
                        net, gross = db.execute("""
                            SELECT round(sum(net_usd),2),round(sum(gross_usd),2) FROM v_cost_daily
                            WHERE day_date BETWEEN ? AND ?
                        """, (start,end)).fetchone()
                        assert facts(paper,i)["Copilot net cost (USD)"]["value"] == net
                        assert facts(paper,i)["Copilot gross cost (USD)"]["value"] == gross


def check_count(metric, expected):
    ids = sorted(row[0] for row in expected)
    assert sorted(metric["source"]["ids"]) == ids
    assert metric["value"] == (len(ids) or None)
