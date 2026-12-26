-- Parameterised copy of v_agile_team_copilot_usage
SELECT w.edition,
       'daily' AS grain,
       d.day_date,
       tr.team_name,
       d.repo,
       d.branch,
       d.tokens,
       d.interactions,
       d.lines_added,
       d.lines_deleted,
       d.source_file,
       d.source_sheet,
       d.source_row
FROM copilot_developer_day d
JOIN team_repo tr ON tr.repo = d.repo
JOIN v_week_window w
  ON tr.team_key = :team_key
 AND d.day_date BETWEEN w.week_start AND w.week_end;
