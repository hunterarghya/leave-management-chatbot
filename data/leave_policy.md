# Company Leave & Attendance Policy

## 1. Monthly Paid Leave Allowance
- Every full-time employee is entitled to **6 paid leaves per calendar month**.
- Unused paid leaves do **not** carry forward to the next calendar month; the 6-day allowance resets on the 1st of every month.
- A full-day leave (`LEAVE`) counts as **1.0 leave**.
- A half-day leave (`HALF_DAY`) counts as **0.5 leave**.

## 2. Weekly Offs & Public Holidays
- Saturdays and Sundays are standard `WEEKLY_OFF` days.
- Declared company holidays are marked as `HOLIDAY`.
- Normally, `WEEKLY_OFF` and `HOLIDAY` days do not deduct from the monthly leave balance, **except** when triggered by the Sandwich Leave Rule below.

## 3. Sandwich Leave Rule
- If an employee takes `LEAVE` (full-day) on the working day **immediately before** and the working day **immediately after** a `WEEKLY_OFF` or `HOLIDAY` block within the same month (for example, taking `LEAVE` on Friday and the following Monday across Saturday and Sunday), **all intervening `WEEKLY_OFF` and `HOLIDAY` days are also counted as `LEAVE` days** for leave balance and LOP calculations.
- Only full-day `LEAVE` on both sides of a `WEEKLY_OFF`/`HOLIDAY` block triggers the sandwich leave rule; `HALF_DAY` does not trigger sandwich leave.

## 4. Loss of Pay (LOP) Calculation
- Any effective leave days taken in a calendar month **above the 6.0 paid leave allowance** are treated as **Loss of Pay (LOP)**.
- Effective leaves in a month = `(Count of LEAVE days) + (0.5 * Count of HALF_DAY days) + (Sandwich leave days)`.
- Remaining paid leaves for the month = `MAX(0, 6.0 - Effective leaves)`.
- LOP days for the month = `MAX(0, Effective leaves - 6.0)`.

## 5. Attendance Status Codes
- `PRESENT`: Employee worked full day.
- `LEAVE`: Approved/taken full-day leave (1.0 day).
- `HALF_DAY`: Half-day leave (0.5 day).
- `WEEKLY_OFF`: Weekend off (Saturday/Sunday).
- `HOLIDAY`: Public or company holiday.

## 6. Data Privacy & Access Scope
- Employees may only query and view their **own** attendance records, leave balances, and LOP calculations.
- Requests for another employee's leave or attendance details are strictly prohibited.
