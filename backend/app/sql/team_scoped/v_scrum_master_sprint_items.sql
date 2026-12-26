-- Parameterised copy of v_scrum_master_sprint_items
SELECT w.edition,
       'daily_or_planned' AS grain,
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
       wi.parent_missing_flag,
       wi.source_file,
       wi.source_sheet,
       wi.source_row
FROM v_work_item_sprint wi
JOIN v_week_window w
  ON (
      (w.edition IN ('Past', 'Current') AND wi.status_group = 'done' AND date(wi.completed_date) BETWEEN w.week_start AND w.week_end)
      OR (w.edition = 'Next' AND wi.status_group IN ('in_progress', 'not_started') AND date(wi.target_date) BETWEEN w.week_start AND w.week_end)
  )
WHERE wi.team_key = :team_key;
