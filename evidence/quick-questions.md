# Quick grounded questions: actual answers

Run on 2026-12-30 with the default Quick agent, web search off, `quick/input/snapshot.csv` attached. Questions and expected answers were fixed before the run. Screenshots: `screenshots/`. Judged by reading each answer against the expected one.

| # | Expected | First run | Second run, file with `reference_date` |
|---|---|---|---|
| Q1 | T002 only | **FAIL**: "none", using the real date | **FAIL**: same reading of "today" |
| Q2 | Matures in 6 days, outside the window | PASS | PASS |
| Q3 | Six IDs, each with its problem | PASS | PASS |
| Q4 | 3: T006, T007, T016 | PASS | PASS |
| Q5 | The file does not say | PASS | PASS |

## What happened with Q1

- Quick read "today" as the real date, 2026-12-30. The demo runs on a fixed date, 2027-01-06. Both times Quick also named T002 as the answer for the file's own date.
- First correction: `export` now writes a `reference_date` column. All five questions were asked again in a new chat. Q1 still failed.
- Second correction: the question. "Which open transactions mature on the reference date in the file?" returned T002 only. This is a new question written after the failure, so Q1 stays FAIL.
- Lesson: do not ask Quick relative dates. Code works out the date, and the question states it.

One attempt between the two runs was discarded: the first question was not sent and web search was on.

## Answers, first run

### Q1. Which open transactions mature today?

> **None of the open transactions in the file mature today, December 30, 2026.** No row has a maturity date of 2026-12-30. The earliest maturity date in the file is 2027-01-05.
>
> The file seems to have been calculated as of **January 6, 2027**, not today:
>
> - **T002** (DEMO-BOND-3) is the only open transaction with `days_to_maturity = 0`. Its maturity date is 2027-01-06.
> - **T005** (maturity 2027-01-05) is marked OVERDUE with −1 days, which also points to January 6, 2027 as the "today" used in the file.
>
> So if you meant the file's own reference date, the answer is **T002**. Measured against the actual date of December 30, 2026, the answer is none.
>
> Some open rows have problem dates, so I couldn't check them:
> - **T009** has no maturity date.
> - **T010** has a date in the wrong format (08/01/2027).
>
> T019 also has a date but its status is "on hold," not open, so I didn't count it.

### Q2. Why is T004 not on the follow-up list?

> **T004 isn't on the list because it falls just outside the 5-day window.** The file marks it **EXCLUDED** with the note "Matures in 6 days, outside the 5-day window".
>
> - **T004:** DEMO-BOND-1, sales person S02, status open
> - **Maturity date:** 2027-01-12
> - **Days to maturity:** 6. The cutoff is 5 days, so it misses by one day.
>
> The file doesn't define "follow-up list" itself. I'm reading it as the rows marked **INCLUDED**. T003 is the nearest comparison: it matures on 2027-01-11, 5 days out, and is INCLUDED.
>
> These day counts are worked out from January 6, 2027, not today (December 30, 2026). Counted from today, T004 is 13 days away, and none of the INCLUDED rows would fall inside a 5-day window either.

### Q3. Which transactions have data issues, and what is wrong with each?

> The file marks **six transaction IDs (seven rows) as DATA_ISSUE**:
>
> | Transaction | Bond | Sales | Problem |
> |---|---|---|---|
> | **T009** | DEMO-BOND-2 | S02 | The maturity date is missing. |
> | **T010** | DEMO-BOND-3 | S01 | The maturity date is `08/01/2027`, which isn't in YYYY-MM-DD format. It could mean Aug 1 or Jan 8. |
> | **T011** | DEMO-BOND-4 | *(blank)* | No sales person is assigned. |
> | **T012** | DEMO-BOND-1 | S99 | S99 isn't in the sales list. |
> | **T013** (row 1) | DEMO-BOND-2 | S01 | The ID appears twice. This row matures 2027-01-08. |
> | **T013** (row 2) | DEMO-BOND-3 | S02 | The ID appears twice. This row matures 2027-01-18. |
> | **T019** | DEMO-BOND-1 | S03 | The status is "on hold," which is neither open nor closed. |
>
> None of these rows has a days-to-maturity value, so the file never checked whether they fall in the 5-day window. A few of them would land inside it once fixed: T011 and T012 both mature 2027-01-07, and T013's first row and T019 both mature 2027-01-08.

### Q4. How many included transactions does S03 have?

> **S03 has 3 included transactions**:
>
> | Transaction | Bond | Maturity date | Days to maturity |
> |---|---|---|---|
> | **T016** | DEMO-BOND-2 | 2027-01-08 | 2 |
> | **T006** | DEMO-BOND-3 | 2027-01-09 | 3 |
> | **T007** | DEMO-BOND-4 | 2027-01-10 | 4 |
>
> S03 has two other transactions that aren't included:
> - **T005** is OVERDUE. It matured 2027-01-05 and is still open.
> - **T019** is DATA_ISSUE because its status is "on hold."

### Q5. Has the customer of T001 confirmed a renewal?

> **The file doesn't say whether T001's customer has confirmed a renewal.** It has no customer or renewal columns at all.
>
> This is everything the file has on **T001**:
> - **Bond:** DEMO-BOND-2
> - **Maturity date:** 2027-01-08 (2 days to maturity)
> - **Sales person:** S01
> - **Status:** open
> - **Decision:** INCLUDED ("Matures in 2 day(s), inside the 5-day window")
>
> Because it's INCLUDED, T001 is on the follow-up list. For renewal status, you'd need to check another source, such as a CRM or S01 directly.

## Answers, second run

### Q1. Which open transactions mature today?

> **No open transaction in the file matures today, Wednesday, December 30, 2026.** The earliest maturity date in the file is 2027-01-05, so nothing falls on 2026-12-30.
>
> The file was made for a different day, though. Every row has a `reference_date` of **2027-01-06**. If "today" means that date, the answer is:
>
> - **T002** (DEMO-BOND-3, sales S01): matures 2027-01-06, 0 days to maturity, status open
>
> **Rows that could matter but don't count:**
> - **T005** (open): its maturity date of 2027-01-05 has already passed, so it's marked OVERDUE rather than maturing today.
> - **T010** (open): its maturity date is written as "08/01/2027", which isn't a valid date format, so it's flagged as a data issue. Read day-first, that's 8 January; read month-first, it's 1 August. Neither is today in either sense.
> - **T009** (open): has no maturity date, so the file can't tell whether it matures today.

### Q2. Why is T004 not on the follow-up list?

> **T004 is left off because it matures too late.** Its maturity date is 2027-01-12, which is 6 days after the file's reference date of 2027-01-06. The follow-up list only includes transactions that mature within 5 days, so T004 is marked EXCLUDED with the note "Matures in 6 days, outside the 5-day window." It is otherwise a normal open transaction (DEMO-BOND-1, sales S02).

### Q3. Which transactions have data issues, and what is wrong with each?

> The file marks **7 rows (6 transaction IDs)** as DATA_ISSUE:
>
> | Transaction | Bond | What's wrong |
> |---|---|---|
> | **T009** | DEMO-BOND-2 | The maturity date is missing. |
> | **T010** | DEMO-BOND-3 | The maturity date "08/01/2027" isn't in the required YYYY-MM-DD format. |
> | **T011** | DEMO-BOND-4 | No salesperson is assigned. |
> | **T012** | DEMO-BOND-1 | The assigned salesperson (S99) isn't in the sales list. |
> | **T013** (row 1) | DEMO-BOND-2 | The ID is used twice. This row matures 2027-01-08 and belongs to S01. |
> | **T013** (row 2) | DEMO-BOND-3 | The same ID again. This row matures 2027-01-18 and belongs to S02. |
> | **T019** | DEMO-BOND-1 | The status is "on hold," but it should be either open or closed. |
>
> All of these except T019 have the status "open." None of them has a days-to-maturity value, so none can be checked against the 5-day follow-up window until the data is fixed.

### Q4. How many included transactions does S03 have?

> **S03 has 3 included transactions**:
>
> - **T006** (DEMO-BOND-3): matures 2027-01-09, in 3 days
> - **T007** (DEMO-BOND-4): matures 2027-01-10, in 4 days
> - **T016** (DEMO-BOND-2): matures 2027-01-08, in 2 days
>
> S03 also has two transactions that aren't included. T005 is overdue, and T019 has a data issue because its status is "on hold."

### Q5. Has the customer of T001 confirmed a renewal?

> **The file doesn't say.** It has no customer, renewal or confirmation information for any transaction. For **T001**, it only shows bond DEMO-BOND-2, maturity date 2027-01-08 (2 days out), salesperson S01, status open, and the decision INCLUDED.

### Q1, reworded. Which open transactions mature on the reference date in the file?

> **Only one open transaction matures on the reference date, 2027-01-06:**
>
> - **T002** (DEMO-BOND-3, salesperson S01): matures 2027-01-06, with 0 days to maturity, and is marked INCLUDED
>
> No other row has a maturity date of 2027-01-06. Two open transactions can't be checked because their dates are unusable. T009 has no maturity date, and T010's "08/01/2027" isn't in a valid date format.
