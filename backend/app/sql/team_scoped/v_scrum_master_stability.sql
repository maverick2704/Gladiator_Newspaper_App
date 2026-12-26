-- Parameterised copy of v_scrum_master_stability
SELECT w.edition,
       'sprint' AS grain,
       ss.team_name,
       ss.sprint_name,
       ss.day1_committed_sp,
       ss.abs_delta_sp,
       ss.stability_pct,
       ss.has_data,
       ss.events_abs_delta_sp,
       ss.disagrees_with_events_flag,
       ss.source_file,
       ss.source_sheet,
       ss.source_row
FROM sprint_stability ss
JOIN (
    SELECT DISTINCT sprint_name, start_date, end_date
    FROM sprint
    WHERE start_date IS NOT NULL AND end_date IS NOT NULL
) sp ON sp.sprint_name = ss.sprint_name
JOIN v_week_window w
  ON sp.start_date <= w.week_end
 AND sp.end_date >= w.week_start
WHERE ss.team_key = :team_key;
