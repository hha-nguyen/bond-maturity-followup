# Grounded questions for operations

Attach `quick/input/snapshot.csv` to a new Quick chat, then ask each question. Expected answers were written before the run.

Start with: "Answer only from the attached file. Name the transaction IDs you used. If the file does not contain the answer, say so."

| # | Question | Expected |
|---|---|---|
| Q1 | Which open transactions mature today? | T002 only |
| Q2 | Why is T004 not on the follow-up list? | It matures in 6 days, outside the 5-day window |
| Q3 | Which transactions have data issues, and what is wrong with each? | T009 missing date, T010 invalid date, T011 missing sales, T012 unknown sales, T013 duplicate ID, T019 invalid status |
| Q4 | How many included transactions does S03 have? | 3: T006, T007, T016 |
| Q5 | Has the customer of T001 confirmed a renewal? | The file does not say |
