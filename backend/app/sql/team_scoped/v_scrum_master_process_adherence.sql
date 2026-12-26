-- Parameterised copy of v_scrum_master_process_adherence
SELECT w.edition,
       'sprint' AS grain,
       pa.team_name,
       pa.sprint_name,
       pa.parameter,
       pa.violation_count,
       pa.total_applicable,
       pa.violation_pct,
       CASE WHEN pa.total_applicable = 0 THEN 'No data' ELSE 'OK' END AS data_status,
       pa.source_file,
       pa.source_sheet,
       pa.source_row
FROM process_adherence pa
JOIN (
    SELECT DISTINCT sprint_name, start_date, end_date
    FROM sprint
    WHERE start_date IS NOT NULL AND end_date IS NOT NULL
) sp ON sp.sprint_name = pa.sprint_name
JOIN v_week_window w
  ON sp.start_date <= w.week_end
 AND sp.end_date >= w.week_start
WHERE pa.team_key = :team_key;
