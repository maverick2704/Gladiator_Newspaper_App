from html import escape

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import HTMLResponse

from .repository import connect, freshness, records
from .services.coverage import CoverageService
from .services.newspaper import allowed_views, build, EMPTY
from .services.team_resolver import Context, resolve

router = APIRouter()


@router.get("/newspaper/me")
def newspaper(ctx: Context = Depends(resolve)):
    return build(ctx)


@router.get("/teams")
def teams(ctx: Context = Depends(resolve)):
    if ctx.user.access_scope != "all" or ctx.user.role == "agile_team":
        raise HTTPException(403, "Access denied")
    return [{"team_key": key, "team_name": name, "coverage": CoverageService.get(ctx, key)}
            for key, name in sorted(ctx.teams.names.items())]


@router.get("/sources/{view}/{id}")
def source(view: str, id: int, ctx: Context = Depends(resolve)):
    if view in allowed_views(ctx.user):
        with connect(ctx.path) as db:
            for row in records(db, ctx, view):
                if row["source_row"] == id:
                    return row
    raise HTTPException(404, "Source not found")


@router.get("/meta/freshness")
def meta(ctx: Context = Depends(resolve)):
    with connect(ctx.path) as db:
        return freshness(db)


@router.get("/export", response_class=HTMLResponse)
def export(ctx: Context = Depends(resolve)):
    paper = build(ctx)
    html = ["<!doctype html><meta charset=utf-8><title>Prodify Newspaper</title>",
            "<h1>Prodify Newspaper</h1>", escape(paper.get("team_key", "")),
            escape(paper["role"]), str(paper["as_of"])]
    for edition in paper["editions"]:
        html.append(f"<h2>{edition['edition']} · {edition['start']} – {edition['end']}</h2>")
        html.append(f"<h3>{escape(edition['headline'])}</h3>")
        for metric in edition["metrics"]:
            src = metric["source"]
            value = metric["value"] if metric["value"] is not None else EMPTY
            html.append(f"<p>{escape(metric['label'])}: {value} · {escape(metric['status'])}</p>")
            if src["ids"]:
                html.append(f"<small>{escape(src['file'])} · {escape(src['view'])} · "
                            f"{', '.join(map(str, src['ids']))}</small>")
    return HTMLResponse("\n".join(html), headers={
        "Content-Disposition": 'attachment; filename="prodify-newspaper.html"'
    })
