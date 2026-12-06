"""
RETEST TC-02  -  Login using an incorrect password      (Jira: KAN-15)

WHAT IT CHECKS
  A registered email + WRONG password must be rejected: an invalid-credentials
  message is shown, the user stays on the login page, the dashboard is NOT opened.

HOW TO RUN  (Windows, in the folder that holds these files)
  1. pip install selenium            (one time only)
  2. python retest_TC02_wrong_password.py
  Optional:  add --no-pause to close Chrome automatically.

HOW TO READ THE RESULT
  PASSED  -> the wrong password was rejected = defect fixed (set Passed in TestRail, close KAN-15).
  FAILED  -> the system still logged the user in = defect NOT fixed (reopen KAN-15).
Screenshots are saved in the "evidence" folder.
"""
from alds_common import *

WRONG_PASSWORD = "WrongPass#999"

with Retest("TC-02", "Login using an incorrect password") as t:
    email, _ = ACCOUNTS["leadgen"]
    t.step("Open login page and submit a registered email with an INCORRECT password")
    attempt_login(t, email, WRONG_PASSWORD)
    t.shot("after_login_click")

    t.step("Observe the system response")
    got_error = wait_for_text(t.driver, "incorrect email or password", 15) or \
                wait_for_text(t.driver, "invalid", 3)
    t.check(got_error, "An invalid-credentials message is displayed")

    dashboard = present(t.driver, By.XPATH, "//*[normalize-space()='DASHBOARD']", 3)
    t.check(not dashboard, "Access to the DASHBOARD is NOT granted")

    still_login = present(t.driver, By.CSS_SELECTOR, 'input[type="password"]', 3)
    t.check(still_login, "The user remains on the login page")
    t.shot("result")
