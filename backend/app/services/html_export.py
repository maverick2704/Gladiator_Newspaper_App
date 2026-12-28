"""Self-contained, script-free publication of the resolved newspaper."""
from html import escape
from itertools import groupby
from .metrics import EMPTY

STYLE = """
*{box-sizing:border-box}body{max-width:1180px;margin:auto;padding:3%;background:#faf7ef;color:#20211e;font:16px/1.5 Georgia,serif}
h1{font-size:clamp(28px,6vw,68px);text-align:center;letter-spacing:-.05em;border-block:4px double;margin:0}
header p{text-align:center}h2{border-top:2px solid #24241e;padding-top:.5em}h3{line-height:1.25}
main{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:3%}
article,section{min-width:0;overflow-wrap:anywhere}article h2,summary,em{color:#89261e}
details{border-bottom:1px solid #c9c4bb;padding:.6em 0;break-inside:avoid}
summary{cursor:pointer;font-weight:bold}small,p,li{font:14px/1.55 system-ui,sans-serif}
small{display:block;color:#57544c}section h2{margin-bottom:.4em}
@media(max-width:740px){main{display:block}}@media print{body{background:white}details>*{display:block}}
"""


def citations(ref):
    if not ref or not ref["ids"]:
        return ""
    parts = [escape(ref["file"]),escape(ref["edition"]),escape(ref["view"])]
    for sheet, entries in groupby(zip(ref["sheets"],ref["ids"]), key=lambda x:x[0]):
        parts.append(escape(sheet)+" · "+", ".join(str(i) for _,i in entries))
    return "<small>" + "<br>".join(parts) + "</small>"


def entry(item, unit=""):
    label = escape(item["label"])
    if "value" in item:
        value = item["value"]
        label += " · " + (EMPTY if value is None else f"{value:,} {escape(unit)}")
    detail = escape(item.get("rule") or item.get("formula",""))
    status = item.get("status","OK")
    if status not in ("OK",EMPTY):
        label += " · "+escape(status)
    refs = citations(item.get("coverage_source") or item["source"])
    if item.get("coverage_source"):
        refs = "<small>No matching records. The rows below establish coverage.</small>" + refs
    if item.get("missing_source"):
        refs += "<small>Excluded rows with missing values</small>"+citations(item["missing_source"])
    return f"<details><summary>{label}</summary><p>{detail}</p>{refs}</details>"


def render(paper):
    role = "CXO" if paper["role"]=="cxo" else paper["role"].replace("_"," ").title().replace("Devops","DevOps")
    scope = escape(paper.get("team_key","All teams"))
    html = ['<!doctype html><html lang="en"><meta charset="utf-8">',
            '<meta name="viewport" content="width=device-width,initial-scale=1">',
            f'<title>Prodify Newspaper</title><style>{STYLE}</style><body>',
            f'<header><h1>Prodify Newspaper</h1><p>{role} · {scope} · {paper["as_of"]} UTC</p>',
            '<p>Expand a figure or story to inspect its calculation and source records.</p></header><main>']
    for e in paper["editions"]:
        html.append(f'<article><h2>{e["edition"]} week</h2><small>{e["start"]} – {e["end"]}</small>')
        html.append(f'<h3>{escape(e["headline"])}</h3>')
        html.extend(entry(m) for m in e["metrics"] if m["grain"]!="sprint")
        if e["attention"]:
            html.append("<h3>Needs attention</h3>")
            for alert in e["attention"]:
                html.append(f'<small>{escape(alert["priority"].title())} priority · {escape(alert["rule"])}</small>')
                html.append(entry(alert))
        html.append("</article>")
    html.append("</main><section>")
    sprint = [m for m in paper["editions"][1]["metrics"] if m["grain"]=="sprint"]
    if sprint:
        html.append("<h2>Sprint overview</h2>")
        html.extend(entry(m) for m in sprint)
    for panel in paper["insights"]:
        html.append(f'<h2>{escape(panel["title"])}</h2><p>{escape(panel["note"])}</p>')
        html.extend(entry(p,panel["unit"]) for p in panel["points"])
        if not panel["points"]:
            html.append(f"<p>{EMPTY}</p>")
    if paper["followups"]:
        html.append("<h2>Follow-up</h2>")
        html.extend(entry(p) for p in paper["followups"])
    if paper.get("comparison"):
        html.append("<h2>Team delivery comparison</h2><p>Weekly coverage counts sources with any data. Daily records can be incomplete.</p>")
        for row in paper["comparison"]:
            scores = EMPTY if row["efficiency"] is None else f'{row["efficiency"]}% efficiency · {row["value_delivered"]}% value delivered'
            sources = row["coverage"]["sources"]
            count = sum(level != "none" for level in sources.values())
            breakdown = ", ".join(f"{name.replace('_',' ')} ({level})" for name,level in sources.items())
            html.append(entry(dict(label=f'{row["team_name"]} · {scores} · {count}/{len(sources)} weekly sources',
                                   formula=" · ".join(filter(None, [row["sprints"], breakdown])),source=row["source"])))
    html.append("<h2>Data coverage</h2>")
    if paper.get("coverage"):
        html.append("<h3>Current team coverage</h3>")
        for name, level in paper["coverage"]["sources"].items():
            html.append(f'<p>{escape(name.replace("_", " ").title())} · {escape(level)}</p>')
    html.append("<p>Distinct rows per reporting view. Views can overlap. Dates reflect recorded activity across the view.</p>")
    for d in paper["datasets"]:
        html.append(f'<p>{escape(d["title"])} · {d["rows"]} rows · {escape(d["status"])}</p>'
                    f'<small>{escape(", ".join(d["files"]))} · {escape(d["view"])}</small>')
        for reason, count in d["issues"].items():
            html.append(f"<small>{escape(reason)} · {count}</small>")
    return "\n".join(html+["</section></body></html>"])
