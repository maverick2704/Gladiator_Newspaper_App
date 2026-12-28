from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import HTMLResponse

from .repository import connect, freshness, records
from .services.coverage import CoverageService
from .services.newspaper import allowed_views, build
from .services.html_export import render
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
def source(view: str, id: int, ctx: Context = Depends(resolve),
           edition: Literal["Past", "Current", "Next"] | None = None, sheet: str | None = None):
    if view in allowed_views(ctx.user):
        with connect(ctx.path) as db:
            matches = [r for r in records(db, ctx, view)
                       if r["source_row"] == id and (sheet is None or r["source_sheet"] == sheet)
                       and (edition is None or r.get("edition", edition) == edition)]
        if len(matches) == 1:
            return matches[0]
        if matches:
            if len({r["source_sheet"] for r in matches}) > 1:
                raise HTTPException(409, "Specify the source sheet")
            # Older clients can still read the underlying record without a false edition.
            return {k:v for k,v in matches[0].items() if k != "edition"}
    raise HTTPException(404, "Source not found")


@router.get("/meta/freshness")
def meta(ctx: Context = Depends(resolve)):
    with connect(ctx.path) as db:
        return freshness(db)


@router.get("/export", response_class=HTMLResponse)
def export(ctx: Context = Depends(resolve)):
    return HTMLResponse(render(build(ctx)), headers={
        "Content-Disposition": 'attachment; filename="prodify-newspaper.html"'
    })
