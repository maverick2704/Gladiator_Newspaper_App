-- Parameterised copy of v_scrum_master_capacity
SELECT w.edition,
       'sprint' AS grain,
       c.team_name,
       c.sprint_name,
       c.person_name,
       c.activity,
       c.capacity_per_day,
       c.daily_total_for_person,
       c.exceeds_8h_flag,
       c.source_file,
       c.source_sheet,
       c.source_row
FROM capacity c
JOIN (
    SELECT DISTINCT sprint_name, start_date, end_date
    FROM sprint
    WHERE start_date IS NOT NULL AND end_date IS NOT NULL
) sp ON sp.sprint_name = c.sprint_name
JOIN v_week_window w
  ON sp.start_date <= w.week_end
 AND sp.end_date >= w.week_start
WHERE c.team_key = :team_key;
