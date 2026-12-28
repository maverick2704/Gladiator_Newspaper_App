"""Shared calculations and provenance for each edition."""
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP

EMPTY = "No data for this period"
OPEN = {"in_progress", "not_started"}


def day(value):
    if not value or len(value) == 10:
        return value or ""
    instant = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if instant.tzinfo:
        instant = instant.astimezone(timezone.utc)
    return instant.date().isoformat()


def rounded(value):
    return float(Decimal(str(value)).quantize(Decimal(".01"), rounding=ROUND_HALF_UP))


def reference(view, rows, edition):
    return {"view": view, "edition": edition,
            "file": rows[0]["source_file"] if rows else None,
            "sheets": [r["source_sheet"] for r in rows],
            "ids": [r["source_row"] for r in rows]}


class Edition:
    def __init__(self, name, start, end, cutoff, dates, data):
        self.name, self.start, self.end = name, start, end
        self.until = min(end, cutoff)
        self.cutoff, self.dates, self.data = cutoff, dates, data
        self.current = name == "Current"
        self.snapshot = self.current and cutoff == dates["work_item"]
        self.metrics, self.attention = [], []
        self.sprint = None

    def between(self, view, field, planned=False):
        end = self.end if planned else self.until
        return [r for r in self.data.get(view, []) if self.start <= day(r[field]) <= end]

    def add(self, label, view, rows, dataset=None, *, field=None, average=False,
            formula=None, value=None, evidence=None, grain="weekly", unavailable=None):
        contributors = rows
        if field:
            contributors = [r for r in rows if r[field] is not None]
            if contributors:
                total = sum(Decimal(str(r[field])) for r in contributors)
                value = rounded(total / len(contributors) if average else total)
            formula = formula or ("Average " if average else "Sum ") + field
        elif value is None and (rows or evidence):
            value = len(rows)
        status = "OK" if value is not None else EMPTY
        latest = self.dates.get(dataset)
        if latest and latest < self.until and self.name != "Next":
            status = f"Data not updated since {latest}"
        if unavailable:
            status, value, contributors = unavailable, None, []
        metric = dict(label=label, value=value, status=status, grain=grain,
                      message=EMPTY if value is None else None,
                      formula=formula or "Count matching records",
                      source=reference(view, contributors, self.name))
        if evidence and not contributors and not unavailable:
            metric["coverage_source"] = reference(view, evidence, self.name)
        if field and len(contributors) < len(rows):
            metric["missing"] = len(rows) - len(contributors)
            metric["missing_source"] = reference(view, [r for r in rows if r[field] is None], self.name)
        if grain == "sprint":
            metric["sprint"] = self.sprint
        self.metrics.append(metric)
        return metric

    def alert(self, label, view, rows, rule, priority="medium"):
        if rows:
            self.attention.append(dict(label=label, rule=rule, priority=priority,
                                       source=reference(view, rows, self.name)))

    def finish(self):
        lead = next((m for m in self.metrics if m["grain"] != "sprint" and m["value"] is not None), None)
        headline = EMPTY
        if lead:
            label, n = lead["label"], lead["value"]
            templates = {"Items completed": "Work items completed",
                         "Open items due": "Open items with target dates next week",
                         "PRs opened": "Pull requests opened"}
            headline = f"{templates.get(label, label)}: {n}"
        return dict(edition=self.name, start=self.start, end=self.end, headline=headline,
                    source=lead.get("coverage_source", lead["source"]) if lead else None, metrics=self.metrics,
                    attention=self.attention)
