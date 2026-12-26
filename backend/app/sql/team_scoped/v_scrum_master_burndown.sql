-- Parameterised copy of v_scrum_master_burndown
SELECT w.edition,
       'daily' AS grain,
       b.team_name,
       b.sprint_name,
       b.day_date,
       b.sp_remaining,
       b.hours_remaining,
       b.source_file,
       b.source_sheet,
       b.source_row
FROM burndown b
JOIN v_week_window w
  ON b.day_date BETWEEN w.week_start AND w.week_end
WHERE b.team_key = :team_key;
