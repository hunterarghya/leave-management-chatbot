SELECT
    COUNT(*) FILTER (WHERE status = 'PRESENT')    AS present_days,
    COUNT(*) FILTER (WHERE status = 'LEAVE')      AS full_leave_days,
    COUNT(*) FILTER (WHERE status = 'HALF_DAY')   AS half_leave_days,
    COUNT(*) FILTER (WHERE status = 'WEEKLY_OFF') AS weekly_off_days,
    COUNT(*) FILTER (WHERE status = 'HOLIDAY')    AS holiday_days,
    MIN(attendance_date)                          AS range_start,
    MAX(attendance_date)                          AS range_end
FROM attendance
WHERE attendance_date BETWEEN %(month_start)s AND %(month_end)s;

