-- Parameterised copy of v_agile_team_prs
SELECT w.edition,
       'pr_event_daily' AS grain,
       p.team_name,
       p.repo,
       p.pr_number,
       p.title,
       p.state,
       p.is_merged,
       p.created_at,
       p.merged_at,
       p.cycle_time_hrs,
       p.changed_lines,
       p.human_reviewer_count,
       p.source_file,
       p.source_sheet,
       p.source_row
FROM pull_request p
JOIN v_week_window w
  ON p.team_key = :team_key
 AND (
     (p.is_merged = 1 AND date(p.merged_at) BETWEEN w.week_start AND w.week_end)
     OR (date(p.created_at) BETWEEN w.week_start AND w.week_end)
     OR (p.state = 'open' AND w.edition IN ('Current', 'Next'))
 );
