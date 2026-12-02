WITH month_rows AS (
    SELECT attendance_date, status
    FROM attendance
    WHERE attendance_date BETWEEN %(month_start)s AND %(month_end)s
)
SELECT
    m.attendance_date AS sandwich_date,
    m.status          AS original_status
FROM month_rows m
WHERE m.status IN ('WEEKLY_OFF', 'HOLIDAY')
  AND (
      SELECT p.status
      FROM month_rows p
      WHERE p.attendance_date < m.attendance_date
        AND p.status NOT IN ('WEEKLY_OFF', 'HOLIDAY')
      ORDER BY p.attendance_date DESC
      LIMIT 1
  ) = 'LEAVE'
  AND (
      SELECT n.status
      FROM month_rows n
      WHERE n.attendance_date > m.attendance_date
        AND n.status NOT IN ('WEEKLY_OFF', 'HOLIDAY')
      ORDER BY n.attendance_date ASC
      LIMIT 1
  ) = 'LEAVE'
ORDER BY m.attendance_date;

