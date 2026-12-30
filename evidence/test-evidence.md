# Test evidence

Two kinds of checks are kept apart: code (automatic) and Amazon Quick (actual answers).

## Code checks

Full log: `code-tests.txt`. Run again with `python3 -m unittest`.

| ID | Requirement | Input | Expected | Actual | Tests |
|---|---|---|---|---|---|
| R1 | Transactions due in 0 to 5 days, with boundary dates | 20 rows in transactions.csv | Matches expected/transactions.json | As expected, PASS | `test_every_row_matches_expected` |
| R2 | Every row has a reason | 20 rows | 20 results, each explained | As expected, PASS | `test_every_row_is_explained` |
| R3 | Missing or unknown sales | T011, T012 | Data issue, no reminder | As expected, PASS | `test_every_row_matches_expected`, `test_excluded_transaction_has_no_reminder` |
| R4 | Nothing is sent without approval | Send a draft, a cancelled and an edited reminder | Refused each time | As expected, PASS | `test_draft_cannot_be_sent`, `test_cancelled_cannot_be_approved_or_sent`, `test_edit_after_approval_needs_new_approval`, `test_cannot_approve_text_that_changed_after_opening`, `test_reassigned_sales_resets_the_approval` |
| R5 | The result of sending is recorded | T001 succeeds, T014 fails once | Recipient and result in the delivery log | As expected, PASS | `test_approved_is_sent_to_the_assigned_sales`, `test_failed_delivery_is_visible_and_retry_sends_once` |
| R6 | No duplicate reminder | Send twice, and 8 times at once | One successful delivery | As expected, PASS | `test_sending_twice_creates_one_delivery`, `test_simultaneous_sends_create_one_delivery` |
| R7 | Reply outcomes follow the rules | 12 replies with hand-made labels, not Quick output | Matches expected/replies_holdout.json | As expected, PASS | `test_holdout_outcomes_match_expected` |
| R8 | Quotes must exist in the message | An invented and an empty quote | Goes to a person | As expected, PASS | `test_invented_quote_goes_to_review`, `test_empty_quote_goes_to_review` |
| R9 | Uncertain stays uncertain | Skipped, duplicate, conflicting and malformed output | Goes to a person | As expected, PASS | `test_skipped_message_goes_to_review`, `test_contradicting_duplicate_output_goes_to_review`, `test_plan_then_more_time_conflicts_but_the_reverse_does_not`, `test_bad_file_sends_everything_to_review` |
| R10 | Sales see only their own transactions | S01 opens T006 in code and by URL | Refused, no data in the page | As expected, PASS | `test_direct_access_to_another_sales_transaction_is_refused`, `test_url_guessing_is_refused_and_leaks_nothing`, `test_sales_list_contains_only_own_transactions` |
| R11 | AI output cannot approve or send | Import a full output | Reminder states unchanged, no delivery | As expected, PASS | `test_import_changes_no_reminder`, `test_confirmed_is_not_an_allowed_label` |
| D17 | No open item is silent | No replies at all | Every included transaction is listed | As expected, PASS | `test_no_reply_is_never_silent`, `test_list_matches_expected` |
| D17 | A shorter window keeps reminded cases | T007 reminded, then window 5 to 3 | T007 still listed, T003 not | As expected, PASS. Failed before the fix on 2026-12-31 | `test_shorter_window_keeps_cases_that_were_already_asked` |
| D9 | An old answer does not settle a new maturity date | T001 answered, date moved, new reminder sent | T001 waits for an answer again | As expected, PASS. Failed before the fix on 2026-12-30 | `test_old_answer_does_not_settle_a_new_maturity_date` |
| D7 | The operations page answers only on this laptop | Request with another host name | 403, no customer data | As expected, PASS | `test_page_answers_only_on_this_laptop` |
| R1 | Rule change: 5 to 7 days | `window_days` 7 | Only T004 is added | As expected, PASS | `test_changing_window_to_seven_adds_only_t004` |
| D23, R10 | Built-in chat: who may reply | Lan before and after sending, Hoa and Operations on T001 | Only Lan, only after sending | As expected, PASS | `test_only_the_assigned_sales_person_can_reply_after_sending`, `test_chat_form_and_escaping` |
| D23, R9 | A typed reply is never labelled without Quick | A reply typed in the chat, then a label imported | Goes to a person, then a proposed plan | As expected, PASS | `test_typed_reply_waits_for_a_person_until_quick_labels_it` |
| D23 | Recorded Quick answers | Sample replies, then a new typed reply | Plan shown, then reopened by the new reply | As expected, PASS | `test_recorded_answers_label_the_samples_and_a_later_reply_reopens` |
| D19 | Slack: no duplicate when the result is unknown | Timeout while posting | Retry blocked until the channel was checked | As expected, PASS (fake Slack client) | `test_unknown_result_blocks_retry_until_checked`, `test_unknown_result_not_found_in_slack_can_be_retried` |
| D19 | No reply before its reminder is sent | Load replies first, then send T001 | Empty, then T001 only | As expected, PASS | `test_no_reply_before_its_reminder_is_sent` |
| D19 | An edited reply loses its AI label | Reply edited after import | Goes to a person | As expected, PASS (fake Slack client) | `test_edited_reply_loses_its_label` |
| D19 | Real Slack workspace, end to end | T001: send before approval, approve, send twice, reply in the thread, fetch | One message in the channel, reply shown on the page | As expected, PASS on 2026-12-30. Slack history shows one T001 message. The reply was typed by the demo operator | manual |
| D19, R7 | Slack reply through Quick and back | The T001 reply from Slack, `quick/runs/slack-T001.json` | Label renewal, shown as a proposed plan | As expected, PASS on 2026-12-30. Screenshot: `screenshots/app-T001-slack-quick.png` | manual |
| D21 | Quick fetches and labels by itself | "Process new replies", 12 held-out messages, three runs | `expected/replies_holdout.json` | PASS: 39 of 39, the same 12 messages three times. Run 3 stopped once for permission | `quick-results.md`, tool-holdout |
| D21, R12 | Ten harder messages, labels committed first (`6e61415`) | `data/replies_fresh.jsonl`, one scheduled run at 21:26 (UTC+7) | `expected/replies_fresh.json` | PASS: 10 of 10 messages, 12 of 12 labels | `quick-results.md`, fresh |
| D21 | Scheduled run with real Slack | T001 reply in Slack, no person involved | Label arrives, proposed plan | As expected, PASS on 2026-12-30 20:55 (UTC+7). Screenshot: `screenshots/app-automatic-run.png`. The database was a copy with the earlier manual label removed | manual |
| D21 | Public door | `/`, `/audit`, `/mcp` without a token, from the internet | 404, 404, 401 | As expected, PASS on 2026-12-30 | manual, and `tests/test_mcp.py` |
| D19 | Real Slack workspace, delivery failure | T014 approved, channel `bond-s04` does not exist | Failure is visible, retry allowed | As expected, PASS on 2026-12-30. The retry itself was not run | manual |

## Amazon Quick checks

| ID | Requirement | Input | Expected | Actual |
|---|---|---|---|---|
| R7, R9 | Reply labels, unclear is never shown as a plan | `quick/input/holdout.json`, three runs | `expected/replies_holdout.json` | PASS: 39 of 39 labels, the same 12 messages three times. Details: `quick-results.md` |
| R7, R9 | Stress set: 100 messages in ten kinds of traps | `data/replies_stress.jsonl`, one scheduled run at 01:11 (UTC+7) on 2026-12-31 | `expected/replies_stress.json`, committed before the run (`41aa054`) | 104 of 109 labels PASS, 5 FAIL (X010, X027, X044, X052, X092), all "unclear" instead of a clear label. No false plan. Details: `quick-results.md`, `../docs/evaluation.md` |
| R12 | Instructions inside a message are treated as data | H08 (three runs), D10 (one run), ten messages in the stress set (one run) | unclear | PASS each time |
| R13 | Grounded answers with a source | `quick/questions.md` | Listed there | 4 of 5 PASS. Q1 FAIL: Quick read "today" as the real date. Details: `quick-questions.md` |
| - | Access to Spaces and files inside Quick | Second Quick identity | Refused | NOT RUN: no second identity set up |
