# Prodify weekly newspaper · metric mapping

**Phase 1 review · 23 December 2026**  
Read-only analysis of the cleaned workbook, four JSON extracts, SQLite views, scoped queries and the existing newspaper and source handlers. Counts below are measured. Attention thresholds are proposals unless identified as source flags. No business rule was changed.

## Reading the tables

- Use UTC calendar weeks. Past = 14–20 Dec, Current = 21–27 Dec, Next = 28 Dec–3 Jan 2027. A date in W means Monday inclusive through the next Monday exclusive. Actuals stop at the earlier of the as-of day and the last observation. Planned dates can extend beyond it. Current is incomplete. Never project the remaining days.
- AVAILABLE means directly measurable for the stated population. PARTIAL means limited team, time, field or application coverage. NOT AVAILABLE means the required evidence is absent. A dash means no alert or no observed value as appropriate. Missing results display “No data for this period”. Use “No team-level data” for unattributable activity. A covered population with no matches can legitimately produce zero.
- All = across the available teams for an all-scope user. Org = organization-wide with no individual team allocation. Selected = validated Scrum selection, default mosaichub. Own = signed-in Agile assignment only. Both team examples use MosaicHub. Every comparison must show each team's source coverage, dates and denominator. Never rank missing teams as zero. Use exact team_key or resolve team_name uniquely via the read-only team directory. Enforce the same scope on sources and HTML.
- Each fact must carry source_file, source_sheet and source_row for every contributor, plus the view, edition, team and date parameters. JSON indices are zero-based. Count unique item IDs or repository + PR number. For sums and rates show the input rows and calculation, including excluded nulls. SP means story points, an estimate of work size.
- The following aliases expand to exact SQL view names. S.* and A.* mean the matching parameterised copies in backend/app/sql/team_scoped/ with :team_key. The raw fields marked **source only** were checked in the local extracts. They require an approved reporting view before use by the app. No additional raw-table permission is implied.

| Alias | View or source |
|---|---|
| W | v_work_item_sprint (includes team_key, team_name) |
| D | v_product_manager_due_next_week |
| F | v_product_manager_features_vs_target |
| R | v_product_manager_releases |
| L | v_product_manager_dependencies |
| B | v_cxo_backlog or v_product_manager_backlog_health as appropriate |
| H | v_cxo_delivery_health |
| C | v_cxo_committed_vs_completed |
| P | v_devops_prs, deduplicated across editions by repo, pr_number |
| T | v_devops_pr_times |
| G | v_devops_commits_by_sprint |
| M | v_devops_copilot_usage |
| S.name / A.name | v_scrum_master_name / v_agile_team_name |
| Open | status_group IN ('in_progress','not_started') |
| Completed | status_group='done' AND completed_date in W |
| Product | issue_type IN ('Feature','User Story') |

For all work metrics, count distinct W.id or the corresponding work_item_id. Filter before aggregating. For sprint context use the named sprint once, even if several weeks overlap it. Sprint 23 = 2–15 Dec, 24 = 16–29 Dec, 25 = 30 Dec–12 Jan. The current sprint example is 24. Snapshot labels describe the latest extract only.

## CXO

| Metric and meaning | View and columns | Calculation and date | Edition | Team | Status and evidence | Attention | Verified sample |
|---|---|---|---|---|---|---|---|
| Completed items count work that finished that week. | W.id,status_group,completed_date | Count Completed | Past / Current | All | AVAILABLE · 1,033 done with dates | — | 262 / 171 |
| Completed points measure estimated size of finished work. | W.id,status_group,completed_date,sp | Sum non-null sp for Completed | Past / Current | All | PARTIAL · 190/262 and 36/171 estimated | Warn if missing >0 | 481.5 / 87.5 SP |
| Commitment shows planned and delivered points for reporting teams. | C.team_name,sprint_name,has_data,committed_points,completed_points,disagrees_with_work_items_flag | Sum both where has_data=1 by sprint_name, no weekly date | Sprint-level | All | PARTIAL · 21/33 rows usable, 46 teams total | Flag disagreement=1 | 384.9 committed, 54 delivered, 1 conflict |
| Delivery ratio shows how much of the commitment was completed. | C.sprint_name,team_name,has_data,completed_points,committed_points | 100 × sum(completed_points) / sum(committed_points) where has_data=1, denominator >0 | Sprint-level | All or by team | PARTIAL · 21 reporting rows | Review >100%, never cap | 14.03% overall, MosaicHub 7/2 = 350% |
| Delivery health shows reported efficiency and value by team. | H.team_name,dataset,label_x,label_y,metric_x,metric_y,meta_sprints_used | Read efficiency_value pair per team, no weekly date | Current snapshot | All by team | PARTIAL · 38/46, multiple sprints | — | MosaicHub 93.7% efficiency, 64.6% value |
| Backlog remaining measures unfinished estimated work. | B.team_name,remain_sp | Sum remain_sp, snapshot only | Current | All | PARTIAL · 38/46 | — | 2,177.2 SP |
| Technical debt counts the points explicitly identified as debt. | B.team_name,tech_debt_sp | Sum tech_debt_sp, no date | Current snapshot | All | PARTIAL · 38/38 populated, 38/46 teams | — | 26.6 SP, MosaicHub 9 |
| Overdue work identifies unfinished items past target. | W.id,status_group,target_date | Count Open with target_date < Dec 23 | Current | All | PARTIAL · 159/631 open have targets | Each item ≥1 day late | 80 across 8 teams |
| Upcoming targets show unfinished work with next week's dates. | D.work_item_id,status_group,target_date,team_name | Count Open with target_date in Next | Next | All | PARTIAL · 8 teams represented | Flag not_started | 59, including 16 not started |
| Upcoming commitment would show how many points teams pledged for the next sprint. | C.sprint_name,committed_points | Require Sprint 25 commitment | Next / Sprint-level | All | NOT AVAILABLE · commitments end at 24 | — | — |
| Weekly AI spend shows charges before and after discounts. | v_cost_daily.day_date,gross_usd,net_usd,currency | Sum each by day_date in W, round totals to cents | Past / Current | Org | AVAILABLE · 7 and 3 daily rows | — | Gross $14,032.33 / $7,415.39, net $12,759.04 / $7,363.88 |
| Sprint AI spend shows net cost in the selected sprint. | v_cost_sprint.sprint_name,net_usd,currency | One sprint_name, no weekly allocation | Sprint-level | Org | AVAILABLE · 3 sprints | — | $16,941.00 |
| Group spend shows charges as billed to the reported group. | v_cost_team_sprint.sprint_name,team_group,net_usd | Sum per exact group in sprint | Sprint-level | Org groups | PARTIAL · 3 rows for 24 | Flag unmapped >$0 | MosaicHub $932.49, joint $906.21, unmapped $15,102.31 |
| Individual team spend would assign every dollar to one team. | v_cost_team_sprint.team_group,net_usd,sprint_name | Requires explicit allocation weights | Sprint-level | Per team | NOT AVAILABLE · joint and unmapped labels | — | No separate QuickLedger amount |

## Product Manager

| Metric and meaning | View and columns | Calculation and date | Edition | Team | Status and evidence | Attention | Verified sample |
|---|---|---|---|---|---|---|---|
| Delivered features and stories count finished product work. | W.id,issue_type,status_group,completed_date | Count Product and Completed | Past / Current | All | AVAILABLE · 1,142 product rows | — | 198 / 118, features alone 10 / 83 |
| Feature progress shows how many features are currently finished. | W.id,issue_type,status_group | Done features / all features, snapshot | Current | All | AVAILABLE · 148 features | — | 97/148 = 65.54% |
| Target performance shows how many scheduled items finished by their target. | F.work_item_id,issue_type,target_date,completed_date,status_group | Group by target_date in W, count done with completed_date ≤ target_date over targeted items | Past / Current | All | PARTIAL · 29/148 features and 366/994 stories dated | Late if completion > target | 62/121 past, 5/17 current so far |
| Overdue product work highlights missed target dates. | W.id,issue_type,status_group,target_date | Count Open Product with target_date < Dec 23 | Current | All | PARTIAL · only 395/1,142 dated | ≥1 day late | 47 including 12 features |
| Upcoming roadmap items show open features and stories targeted next week. | D.work_item_id,issue_type,status_group,target_date | Count Open Product by target_date in Next | Next | All | PARTIAL · 56 of 59 open targets are Product | Flag not_started | 56 including 1 feature |
| Release inventory shows which releases have linked items. | R.release,work_item_id,team_name | Count distinct release and linked IDs, snapshot | Current | All | PARTIAL · 9 items, 1 team | — | 5 labels |
| Release deadlines would show launches scheduled by release date. | R.release,target_date | Requires release date, item target is insufficient | Next | All | NOT AVAILABLE · 1/9 item targets, no launch field | — | — |
| Dependency risk shows open items with an unfinished predecessor. | L.team_name,work_item_id,related_work_item_id,relation_type,work_item_status_group,related_status_group | Count predecessor links with both ends Open, snapshot | Current | All | PARTIAL · MosaicHub only, 40 links, 20 each direction | ≥1 unfinished predecessor | 9 links, not proven blockers |
| Refinement queue shows points still needing clarification. | B.team_name,pending_refinement_sp | Sum snapshot field | Current | All | PARTIAL · 38 teams | — | 2,122.6 SP |
| Roadmap start dates would show planned work starts. | W.current_sprint,activated_date | Requires planned item start date | Next | All | NOT AVAILABLE · activation is actual, sprint is a container | — | — |

## DevOps

PR means pull request. Only QuickLedger and MosaicHub are represented, 99 PRs in github_pull_requests.json, 85 merged. P has 47 edition rows for 43 distinct PRs. Use independent events, never count all rows from a weekly join. T has 36 merged PRs across the two displayed weeks. Times are in hours.

| Metric and meaning | View and columns | Calculation and date | Edition | Team | Status and evidence | Attention | Verified sample |
|---|---|---|---|---|---|---|---|
| Opened PRs count requests submitted for review. | P.repo,pr_number,created_at | Count by created_at in W | Past / Current | All mapped | PARTIAL · 99/99 dated, 2 teams | — | 26 / 15 |
| Merged PRs count changes integrated that week. | P.repo,pr_number,is_merged,merged_at | Count is_merged=1 by merged_at in W | Past / Current | All mapped | PARTIAL · 85/99 merged | — | 25 / 11 |
| Pending PRs show requests still open at extraction. | P.repo,pr_number,state,created_at | Distinct state=open, created by cutoff, snapshot | Current | All mapped | PARTIAL · 3 open, no state history | Flag age ≥48 h at cutoff | 3, all QuickLedger |
| Historical pending queue would show the open count at a previous cutoff. | P.state,created_at,merged_at | Requires closure and reopening history | Past | All mapped | NOT AVAILABLE · 96 closed but 85 merged | — | — |
| First reviews count PRs receiving a recorded first review. | pull_request.first_review_at,repo,pr_number (source only) | Count non-null first_review_at in W | Past / Current | All mapped | PARTIAL · 96/99 timestamps, absent from P | — | 25 / 15 |
| Approvals count PRs with a recorded approval event. | pull_request.approval_at,repo,pr_number (source only) | Count PRs by approval_at in W | Past / Current | All mapped | PARTIAL · 82/99 timestamps in JSON | — | 24 / 11 |
| Total review actions would count every review and repeated approval. | pull_request.first_review_at,approval_at,review_comments | Requires complete review event stream | Past / Current | All mapped | NOT AVAILABLE · timestamps and comments cannot enumerate actions | — | — |
| Unapproved merges identify merged changes lacking recorded approval. | P.flag_merged_no_approval,merged_at,repo,pr_number | Sum flag on merges in W | Past / Current | All mapped | PARTIAL · 3 flags in 99 PRs | Flag=1 | 1 (#251) / 0 |
| Self-merges identify PRs merged by their author. | P.flag_self_merged,merged_at,repo,pr_number | Sum flag on merges in W | Past / Current | All mapped | PARTIAL · 18 flags across extract | Flag=1 | 5 / 2 |
| PR size measures added and deleted lines on PRs opened in the week. | P.changed_lines,created_at,repo,pr_number | Sum changed_lines by created_at, use recorded size | Past / Current | All mapped | PARTIAL · 99/99 sizes, 2–81,864 lines | Large if >5,000 lines | 69,804 / 43,284 lines, 5 / 3 large |
| Review time shows average recorded time in review for merged PRs. | T.review_time_hrs,merged_at | Average non-null duration by merged_at | Past / Current | All mapped | PARTIAL · 24/25 and 11/11, 82/99 overall | Flag individual >24 h | 11.83 / 10.09 h |
| Cycle time measures elapsed time from opening to merge. | T.cycle_time_hrs,merged_at | Average non-null hours by merged_at | Past / Current | All mapped | PARTIAL · 36/36 displayed merges | Flag >48 h | 11.51 / 10.22 h |
| Human pickup measures the wait for a human reviewer. | T.human_pickup_time_hrs,merged_at | Average non-null hours by merged_at | Past / Current | All mapped | PARTIAL · 35/36 populated | Flag >24 h | 5.88 / 3.81 h |
| Rework counts follow-up commits on merged changes. | T.rework_commits,merged_at | Sum by merged_at in W | Current | All mapped | PARTIAL · 11 merges | — | 27 |
| Commit volume shows total commits per repository for the sprint. | G.sprint_name,start_date,end_date,repo,team_name,commits | Deduplicate by sprint_name + repo and sum once, overlap by start_date/end_date | Sprint-level | Org including unassigned, team only when mapped | PARTIAL · 10 repos in 24, 1 mapped | Flag unmapped repo | 48 total, 17 QuickLedger, 31 unassigned |
| Weekly commits would count commits made within each week. | G.start_date,end_date,commits | Requires commit event timestamps | Past / Current | Org | NOT AVAILABLE · sprint totals only | — | — |
| Delivery flow shows average recorded work item cycle duration. | v_devops_flow_time.sprint_name,work_item_id,team_name,total_cycle_time_hrs,source_row | Mean per source row within sprint | Sprint-level | All by attributed team | PARTIAL · 324/324 durations, 18 teams | — | 131.19 h |
| Copilot usage shows interactions, generations and active model labels. | M.day_date,model,interactions,code_generations | Sum counts and count distinct model by day_date | Past / Current | Org | PARTIAL · 53 / 18 rows, through Dec 22 | — | 6,276 / 2,059 interactions, 14,116 / 3,319 generations, 15 / 12 labels |
| AI contribution shows the adjusted share of added lines credited to Copilot. | copilot_contribution_sprint.sprint_name,adjusted_copilot_contribution_pct,outlier_lines_excluded (source only) | Read adjusted percentage for named sprint | Sprint-level | Org | PARTIAL · 3 source sprints, no approved view | Note excluded lines >0 | 24.94% for 24 |
| AI spend shows billed net dollars. | v_cost_daily.day_date,net_usd,currency | Sum by day_date in W | Past / Current | Org | AVAILABLE · 7 / 3 dates | — | $12,759.04 / $7,363.88 |
| Delivery completions give engineering readers work item context. | W.id,status_group,completed_date | Count Completed | Past / Current | All | AVAILABLE · 23 teams in W | — | 262 / 171 |
| Delivery targets show upcoming work across teams. | W.id,status_group,target_date | Open with target_date in Next | Next | All | PARTIAL · 8 teams | Flag not_started | 59 |
| Planned reviews would count reviews scheduled next week. | P.state,created_at,merged_at | Requires planned review date | Next | All mapped | NOT AVAILABLE · 3 carried open PRs have no scheduled date | — | — |

## Scrum Master

| Metric and meaning | View and columns | Calculation and date | Edition | Team | Status and evidence | Attention | Verified sample |
|---|---|---|---|---|---|---|---|
| Finished work counts items completed by the selected team. | S.sprint_items.work_item_id,status_group,completed_date | Count Completed, across sprints | Past / Current | Selected | AVAILABLE · 27 dated completions | — | 20 / 7 |
| Active sprint backlog shows unfinished work assigned to this sprint. | W.team_key,id,current_sprint,status_group | Count Open in Sprint 24, snapshot | Sprint-level | Selected | AVAILABLE · 52 assigned | — | 43 open |
| Blocked work would identify confirmed blockers. | W.status,status_group and L.relation_type | Requires explicit blocked flag or history | Current | Selected | NOT AVAILABLE · no confirmed blocker field | — | — |
| Overdue items show outstanding work past target. | W.team_key,id,status_group,target_date | Open with target_date < Dec 23 | Current | Selected | PARTIAL · 56/86 open dated | ≥1 day late | 41, including 9 in progress |
| Burndown shows how many points remained at the latest reading. | S.burndown.day_date,sprint_name,sp_remaining | Latest day_date in W per sprint, never add dates | Past / Current | Selected | PARTIAL · 5 / 3 observations | Increase >0 vs prior same sprint reading | Sprint 24 Dec 18 = 29.5, Dec 23 = 36 vs Dec 22 = 29 |
| Scope movement measures the size of sprint changes. | S.stability.sprint_name,has_data,abs_delta_sp,day1_committed_sp,stability_pct,disagrees_with_events_flag | Read has_data=1 per sprint, no weekly date | Sprint-level | Selected | PARTIAL · 16/33 rows usable overall | abs_delta_sp > day1_committed_sp or mismatch=1 | 27 SP vs 2 initial, 0% recorded stability |
| Scope events count additions and modifications when recorded. | stability_event.team_key,event_date,event_type (source only) | Count by event_date and type | Current | Selected | PARTIAL · 233 source rows, no event view | Added count >0 | 6 added, 1 modified |
| Daily capacity shows planned hours per working day. | S.capacity.sprint_name,person_name,activity,capacity_per_day | Sum activity hours once per sprint and person, then total | Sprint-level | Selected | PARTIAL · 128/128 hours across 19 teams in 24 | — | 9 activities, 4 people, 24 h/day |
| Overload counts people assigned more than eight hours daily. | S.capacity.person_name,daily_total_for_person,exceeds_8h_flag,sprint_name | Distinct people above 8 within sprint | Sprint-level | Selected | AVAILABLE · all 9 rows populated | Strictly >8 h/day | 0, highest 6 h/day |
| Leave records identify planned absences intersecting the week. | day_off.team_key,scope,start_date,end_date,source_row (source only) | Count person rows where start_date ≤ Sunday and end_date ≥ Monday | Next | Selected | PARTIAL · 80 workbook rows, stops Dec 29 | Flag overlap ≥1 day | 7 records for Dec 28–29, not a headcount |
| Net weekly capacity would show usable hours after leave. | S.capacity.capacity_per_day,person_name plus day_off.start_date,end_date | Requires complete work calendar and matched absence data | Next | Selected | NOT AVAILABLE · no Sprint 25 capacity, no complete calendar | — | — |
| Process violations show the share of applicable checks that failed. | S.process_adherence.sprint_name,violation_count,total_applicable,violation_pct | Sum violations / sum applicable ×100 where applicable >0 | Sprint-level | Selected | PARTIAL · 8/10 applicable, 139/330 percentages populated overall | Flag violations >0 | 109/198 = 55.05% |
| Upcoming work counts team items targeted next week. | S.sprint_items.work_item_id,target_date,status_group | Count Open by target_date | Next | Selected | PARTIAL · one dated match | Flag not_started | 1, row 622 |
| Sprint preparation shows open work already assigned to the upcoming sprint. | W.team_key,id,status_group,current_sprint,sp and sprint.start_date,sprint_name (calendar source only) | Sprint starts in Next, count Open assigned by name | Next / Sprint-level | Selected | PARTIAL · 1 item with null SP | Flag missing estimate | 1 in Sprint 25 starting Dec 30, points unknown |

## Agile Team

| Metric and meaning | View and columns | Calculation and date | Edition | Team | Status and evidence | Attention | Verified sample |
|---|---|---|---|---|---|---|---|
| Finished work counts team items completed in the week. | A.work_items.work_item_id,status_group,completed_date | Count Completed | Past / Current | Own | AVAILABLE · 27 team completions | — | 20 / 7 |
| Completed points show the size of finished work with estimates. | A.work_items.sp,completed_date,status_group | Sum non-null sp for Completed | Past / Current | Own | PARTIAL · 13/20 and 5/7 estimated | Missing estimates >0 | 24.5 / 14.5 SP |
| Open work shows how much is underway or waiting. | A.work_items.work_item_id,status_group,current_sprint | Count snapshot by open status, no weekly event date | Current | Own | AVAILABLE · 86 open, across sprints | — | 24 underway, 62 waiting, 43 open in 24 |
| Overdue work shows open items past target. | A.work_items.work_item_id,status_group,target_date | Open and target_date < Dec 23 | Current | Own | PARTIAL · 30 open without dates | ≥1 day late | 9 underway, 32 waiting |
| Targets show upcoming assignments with an explicit date. | A.work_items.work_item_id,title,status_group,target_date | Count Open by target_date in W | Current / Next | Own | PARTIAL · 56/86 dated | Flag not_started in Next | 10 / 1, next #17595 on Jan 1 |
| Sprint progress shows remaining work at the latest observation. | A.burndown.sprint_name,day_date,sp_remaining | Latest day_date per sprint in W | Past / Current | Own | PARTIAL · 8 dates | Increase >0 since prior reading | 29.5 / 36 SP for 24 |
| Capacity shows the team's daily plan. | A.capacity.sprint_name,person_name,activity,capacity_per_day,daily_total_for_person | Sum daily activity hours for a single sprint | Sprint-level | Own | AVAILABLE · 9/9 hours in 24 | Person total >8 h | 24 h/day, 0 over limit |
| Opened and merged PRs measure engineering activity. | A.prs.repo,pr_number,created_at,merged_at,is_merged | Separate counts by created_at and merged_at in W | Past / Current | Own | AVAILABLE · 38 team PRs in JSON | — | 9 opened and 8 merged / 6 opened and 7 merged |
| Awaiting merge counts PRs still open. | A.prs.repo,pr_number,state,created_at | Count state=open at extract | Current snapshot | Own | AVAILABLE · MosaicHub has PR coverage | Age ≥48 h | 0 |
| Commits show changes linked to the team's repositories. | G.repo,team_name,sprint_name,commits | Only mapped repo rows for sprint | Sprint-level | Own | NOT AVAILABLE for MosaicHub · no admin-console commit row | — | No team-level data |
| AI interactions measure recorded Copilot use. | A.copilot_usage.repo,day_date,interactions | Sum interactions by day_date in W via team_repo.repo,team_key | Past / Current | Own | PARTIAL · 7 / 5 mapped rows | — | 3 / 6 |
| Code activity shows added and deleted lines in usage records. | A.copilot_usage.day_date,repo,lines_added,lines_deleted | Sum each field separately by day_date | Past / Current | Own | PARTIAL · 12 mapped rows, not an AI contribution percentage | — | +31,532 / −13,023 past, +4,288 / −1,792 current |
| Team model usage would show which AI models this team used. | M.day_date,model,interactions | Requires team or repo in model rows | Past / Current | Own | NOT AVAILABLE · no mapping field | — | No team-level data |

## Reconciliation and source audit

### Dates and time zones

Every populated PR timestamp ending in _at in github_pull_requests.json uses Z (UTC). The workbook supplies calendar dates without offsets, including completed_date, state_changed_date, target_date, sprint boundaries and leave. The commit activity and daily Copilot and cost series have day labels. Their original local zone cannot be inferred. Flow fields are durations. The UTC flow setting is an assumption. Keep date-only labels unchanged and normalize instants to UTC before Monday 00:00 boundaries. Avoid slicing offset timestamps before conversion.

For comparison, scanning all 99 PRs across created_at, merged_at, approval_at, first_review_at and review_requested_at found these four week changes in Asia/Kolkata (UTC+05:30). All are admin-console, moving from Sunday Dec 13 to Monday Dec 14.

| PR | Field | UTC Dec 13 | Kolkata Dec 14 |
|---|---|---|---|
| 242 | approval_at | 19:38:19 | 01:08:19 |
| 242 | merged_at | 19:38:32 | 01:08:32 |
| 244 | created_at | 19:39:16 | 01:09:16 |
| 244 | merged_at | 20:02:14 | 01:32:14 |

The full JSON would therefore give 27 openings and 27 merges for Past in Kolkata versus 26 and 25 UTC. Converting after the UTC view has filtered out these rows would miss them. PR #253 does not cross a boundary in this comparison.

### PR #253 and the source popup

admin-console #253 is github_pull_requests.json → prs[83]. It opened Dec 19 at 09:15:04Z and merged Dec 22 at 05:56:35Z. The OR join in sql/views.sql includes it twice, once as Past opened and once as Current merged. is_merged describes final state. Filtering Past rows on is_merged alone produces **26 instead of 25**, including #253. For MosaicHub alone this gives **9 instead of 8**. Conversely the single pr_event_type gives merge priority and counts only 3 / 5 openings.

**The reported Past merge popup was not reproduced in this checkout.** backend/app/repository.py deduplicates P rows, services/newspaper.py independently filters the two dates and frontend/src/Newspaper.jsx uses the metric's supplied IDs. Compared each of the four ID sets with the original JSON, including #253 only in Past opened and Current merged. A final-state filter explains the symptom in a query using the raw edition rows. Establishing that a particular earlier UI used it requires that build or its response.

Reproduction query for the present extract, with :start and :stop as consecutive Monday dates. Use the same matched IDs for the headline and source list.

```sql
WITH prs AS (
  SELECT DISTINCT repo, pr_number, created_at, merged_at, is_merged, source_row
  FROM v_devops_prs
)
SELECT 'opened' AS event, repo, pr_number, source_row FROM prs
WHERE date(created_at) >= :start AND date(created_at) < :stop
UNION ALL
SELECT 'merged', repo, pr_number, source_row FROM prs
WHERE is_merged = 1 AND date(merged_at) >= :start AND date(merged_at) < :stop;
```

The table shows headline value / popup ID count at the default team. PR merges are a separate DevOps metric in this build.

| Role | Past | Current | Next |
|---|---|---|---|
| CXO | 262/262 | 171/171 | 59/59 |
| Product Manager | 198/198 | 118/118 | 56/56 |
| DevOps | 26/26 opened | 15/15 opened | 59/59 |
| Scrum Master | 20/20 | 7/7 | 1/1 |
| Agile Team | 20/20 | 7/7 | 1/1 |
| DevOps merge detail | 25/25 | 11/11 | No planned merges |

Audited the current builder and popup lookup in memory with synthetic role contexts, without logging in or driving a browser. Three organization roles plus 46 selections for each of two team roles give 95 contexts × 3 editions. Of 285 slots, 175 had no numeric lead. All 99 count leads matched distinct source IDs and all 11 aggregate leads matched recomputed sums. Totals need not equal record counts. There were 2,053 headline record references and zero numerical mismatches. This verifies the builder's arithmetic, not historical completeness.

**72 references returned the wrong edition label.** Replayed the actual source handler for team headlines. The route takes view and source_row and returns the first match. All 59 Agile Next target references resolve to Current open snapshots. Six Current stability and seven Current adherence references resolve to Past sprint copies. For example MosaicHub Next row 622 also belongs to Current. The underlying source row is the same. Include edition in the lookup and requests, validate it against the scoped results, and include source_sheet for repeated nested JSON indices. Keep the team check and reject ambiguous matches. This is distinct from #253.

### Selection checks

```sql
SELECT w.edition, count(DISTINCT i.id) AS items
FROM v_work_item_sprint i JOIN v_week_window w
  ON date(i.completed_date) BETWEEN w.week_start AND w.week_end
WHERE w.edition IN ('Past','Current') AND i.status_group='done'
GROUP BY w.edition;

SELECT status_group,current_sprint,count(DISTINCT id)
FROM v_work_item_sprint
WHERE status_group IN ('in_progress','not_started')
  AND date(target_date) BETWEEN '2026-12-28' AND '2027-01-03'
GROUP BY status_group,current_sprint;
```

**Completed** requires both current Done/Closed status and a weekly completed_date. Across 1,670 records all 1,033 done rows (936 Closed, 97 Done) have completed_date equal to state_changed_date. Other groups have no completion date. The loader copies both columns from the workbook. The equality does not prove independent completion history or how the upstream system produced the dates. Past has 262 across 22 teams, Current 171 across 11 through Dec 23. Prior completions of subsequently reopened items cannot be recovered.

**Recommended wording — “59 open work items have target dates next week.”** Of 65 rows with target_date in Next, six are done. The remaining 43 in progress and 16 not started span eight teams. One is in Sprint 22, 54 in Sprint 24 and four in Sprint 25. These are recorded targets, not guaranteed contractual deadlines. Sprint 25 has six open assignments overall. Only 56 of the 59 are Product items. W and D support the same unrestricted target selection.

## Dataset freshness

Latest dates are observations or planning horizons as described. None is a verified file ingestion timestamp. Compared the nine v_source_freshness entries with the source extracts and loader. A missing update date is unknown even when rows exist.

| File and dataset | Rows | Latest evidence |
|---|---:|---|
| Project_data_cleaned.xlsx · Project Data | 1,670 | created, activated, state change and completion through Dec 23. Targets through Feb 12, 2027 |
| Work Item Dependencies / Team-Org Map | 40 / 46 | Undated snapshots |
| Sprint Dates | 130 | Last start Dec 30, end Jan 12, 2027 |
| Committed_Points / Sprint_Stability | 101 / 101 | Through Sprint 24, no update date |
| Sprint_Stability_Events | 233 | event_date Dec 23 |
| Burndown_Data | 572 | day_date Dec 23 |
| Process Adherence / Flow | 970 / 1,070 | Sprint 24, no update date |
| Capacity / Days Off | 408 / 80 | Sprint 24 / planned end Dec 29 |
| Backlog Data / Delivery_Performance | 38 / 156 | No snapshot date, both latest_date null |
| Tokens_Copilot | 1,239 | day_date Dec 22, source of team usage |
| github_pull_requests.json · prs | 99 | Last opening Dec 23 14:00:57Z, merge 16:10:12Z, first review 14:03:13Z, approval 16:09:58Z |
| github_commits_by_sprint.json · repo / author / merged PR activity | 35 / 53 / 185 | Sprint 24 ends Dec 29 (calendar backfill), latest merged PR day Dec 23. No individual commit dates |
| copilot_usage.json · models_by_day / models_by_sprint / contribution | 267 / 48 / 3 | Daily through Dec 22, aggregates through Sprint 24 |
| copilot_cost.json · v_cost_daily / v_cost_sprint / v_cost_team_sprint | 36 / 3 / 9 | Daily through Dec 23, Sprint 24 for both sprint views. Never add breakdowns |

## Additional defects and proposed fixes

1. **Fixed reporting windows.** P and G already filter against the database's default anchor. Refiltering those results cannot recover all events for a changed date. Use approved full-range event views before applying request dates. No writes to settings.
2. **Sprint repetition.** Sprint 24 overlaps all three editions. A repeated 48 commits or 27 SP change is one sprint figure. Present one named sprint panel. Never sum copies across editions or present them as weekly actuals.
3. **Capacity and zeroes.** The current builder counts flagged activities and reports missing when no rows match. Count distinct people with available capacity as the denominator. MosaicHub has 0 overloaded people with known coverage. Summing repeated daily_total_for_person gives 54 instead of 24 hours. Apply the covered-zero distinction to PR and other event counts too.
4. **Freshness.** Comparing Dec 23 actuals with Sunday Dec 27 gives a premature stale warning. Compare with min(week end, as-of date) for actuals, distinguish undated snapshots, and evaluate future plans separately. Show “Data not updated since 2026-12-22” for current daily Copilot data. An absent date alone cannot justify an empty snapshot.
5. **Coverage.** Current coverage checks completions and open targets for sprint data, missing active work without either date. It also calls any mapped daily Copilot rows below seven days partial, even midweek. Show distinct observed dates, expected reporting days and mapped repositories per team. Separate event presence from feed completeness. Do not infer zero activity from no mapping.
6. **Historical state and projections.** Current status cannot reconstruct older open queues. Suppress historical snapshots without history. Never carry currently open PRs into Next as scheduled reviews. The PM and DevOps role builders currently expose only a subset of these proposed metrics. Extend source allowlists only with matching scope and evidence checks.

## Review gates

Require **100% of automated tests to pass**, including all grounding, privacy, date boundary, source identity and aggregation checks. Check the HTML preview and export first. PDF is optional later. Show per-team coverage alongside every comparison. All changes above are proposals for later review.
