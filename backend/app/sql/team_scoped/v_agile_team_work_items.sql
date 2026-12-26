-- Parameterised copy of v_agile_team_work_items
SELECT w.edition,
       'daily_or_open' AS grain,
       wi.id AS work_item_id,
       wi.team_name,
       wi.current_sprint,
       wi.valid_sprint,
       wi.issue_type,
       wi.title,
       wi.sp,
       wi.status,
       wi.status_group,
       wi.completed_date,
       wi.target_date,
       wi.source_file,
       wi.source_sheet,
       wi.source_row
FROM v_work_item_sprint wi
JOIN v_week_window w
  ON wi.team_key = :team_key
 AND (
     (w.edition IN ('Past', 'Current') AND wi.status_group = 'done' AND date(wi.completed_date) BETWEEN w.week_start AND w.week_end)
     OR (w.edition = 'Current' AND wi.status_group IN ('in_progress', 'not_started'))
     OR (w.edition = 'Next' AND wi.status_group IN ('in_progress', 'not_started') AND date(wi.target_date) BETWEEN w.week_start AND w.week_end)
 );
