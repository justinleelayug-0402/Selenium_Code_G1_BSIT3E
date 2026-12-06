# ALDS Retest Scripts – How to Run

These Selenium (Python) scripts RETEST the 11 failed test cases of the ALDS project.
Each script performs the steps of the test case and checks the EXPECTED result.
They are written in the same style as your scenario1–5 reference scripts.

## One-time setup (Windows)
1. Install Python 3.10+ from python.org (tick "Add Python to PATH").
2. Install Google Chrome (Selenium 4.6+ downloads the matching driver by itself).
3. Open Command Prompt / PowerShell, go to this folder:  `cd path\to\ALDS_Retest`
4. `pip install selenium`

## Run one test case
| Failed case | Jira | Command |
|---|---|---|
| TC-02 Wrong password accepted | KAN-15 | `python retest_TC02_wrong_password.py` |
| TC-05 Forgot password email | – | `python retest_TC05_forgot_password.py` |
| TC-06 Add lead hidden (demoHidden) | – | `python retest_TC06_add_lead.py` |
| TC-07 Add lead, empty fields | – | `python retest_TC07_add_lead_empty_fields.py` |
| TC-08 Batch of 10 leads | – | `python retest_TC08_distribution_batch.py` |
| TC-10 Update lead, empty fields | – | `python retest_TC10_update_empty_fields.py` |
| TC-11 Update 10 leads / 2nd batch | KAN-10 | `python retest_TC11_update_10_leads.py` |
| TC-12 Send email | KAN-11 | `python retest_TC12_send_email.py` |
| TC-13 Send email, empty fields | KAN-12 | `python retest_TC13_send_email_empty_fields.py` |
| TC-14 Call button / MicroSIP | KAN-13 | `python retest_TC14_call_button.py` |
| TC-17 Add user | KAN-14 | `python retest_TC17_add_user.py` |

Run everything: `python run_all_retests.py`  (or only some: `python run_all_retests.py TC02 TC06`)
Options: `--no-pause` closes Chrome automatically, `--headless` hides the browser.

## Before you run
* Accounts are in `alds_common.py` (Lead Generation and Telemarketer already filled in).
  **TC-17 needs a Team Leader account** – add it in `ACCOUNTS["teamleader"]` or set
  `$env:TL_EMAIL="..."; $env:TL_PASSWORD="..."` in PowerShell.
* The site is hosted on Render – the first page load can take up to a minute (scripts wait 60 s).
* TC-08 and TC-11 need a Telemarketer account that just received a fresh batch of 10 leads.
* TC-12 sends a real email – use a test lead with your own email address (see the script).
* TC-14: MicroSIP must be installed; screenshot the MicroSIP dial field yourself.
* TC-05: check the inbox yourself and finish steps 5–10 manually.

## Reading the results
* The console prints `[PASS]` / `[FAIL]` for every check and a final **PASSED / FAILED**.
* Screenshots → `evidence\` folder (name them in the paper as Figures 10, 11, …).
* Every run adds a row to `retest_results.csv` (use it to fill Sections 15 and 16 of the paper).
* A script reports PASSED only when the system really shows the expected result. If one reports
  FAILED, the defect is still in the system – reopen the Jira issue instead of forcing a pass.

## If a script says "Input not found" / TimeoutException
The scripts reuse the locators from your scenario1–5 files. For forms they had not covered
(Update Lead, Send Email, Add User), open `alds_common.py` and correct the names in the
`UPDATE_FIELDS`, `EMAIL_FIELDS`, `USER_FIELDS` blocks (Chrome → right-click the field → Inspect → `name="..."`).
