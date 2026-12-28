# Phase 6 accuracy audit

The reference edition is 23 December 2026. Weeks run Monday through Sunday in UTC. Actuals stop at the selected date. Next week uses open work with recorded target dates.

## Reference figures

| Measure | 14–20 Dec | 21–23 Dec | Selection |
| --- | ---: | ---: | --- |
| Completed work across teams | 262 | 171 | Done or Closed with completed_date in the period |
| PRs opened | 26 | 15 | created_at in UTC |
| PRs merged | 25 | 11 | is_merged and merged_at in UTC |
| Net Copilot cost | $12,759.04 | $7,363.88 | Sum net_usd from v_cost_daily before rounding |
| Gross Copilot cost | $14,032.33 | $7,415.39 | Sum gross_usd from v_cost_daily before rounding |

PR #253 appears in Past openings and Current merges. The source popup for Past merges has 25 records and excludes #253. For 28 December through 3 January, 59 open items have target dates, including 56 features and user stories. Sprint assignments alone do not qualify.

## Corrections

- MosaicHub had zero pending PRs. Six PRs both opened and merged during the week, so the supporting population included duplicates. The popup now shows seven distinct PRs and explains why they support a zero. HTML includes the same explanation.
- InsightHub had no current weekly headline but had 63.5 planned hours per day for Sprint 24. Both team editions now keep this figure in the sprint section only.
- Coverage checks now convert PR timestamps to UTC before selecting days. The comparison and HTML show the weekly source denominator and individual source status. The team banner identifies incomplete feeds.

## Coverage across 46 teams

One team had all six sources, 23 had some and 22 had none in the selected week. QuickLedger had six sources but Copilot observations only on 21 December. Full coverage counts presence across sources. Daily completeness is measured separately. Missing values stay unavailable.

## Verification and limits

Run `.venv/bin/python -m pytest -q tests` from the project root. The reference audit in `tests/test_metrics.py` exercises 95 configurations across CXO, Product Manager, DevOps and both team roles for every team. The run contained 1,975 metric entries including unavailable entries, 499 chart points and 108 attention entries. These counts include repeated figures across roles.

Independent read-only SQL selections check work and PR source identities plus weekly costs. The audit also checks accessible source references, sprint placement, headline consistency, sums and averages, and comparison values. Browser checks sampled each role and compared preview content with downloaded HTML. These checks validate the reporting views and their presentation. They cannot establish upstream extract completeness or reconstruct historical open states. DevOps event views retain their fixed date limits. See [metric mapping](metric_mapping.md) for the source constraints.
