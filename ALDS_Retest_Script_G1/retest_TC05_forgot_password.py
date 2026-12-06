"""
RETEST TC-05  -  Forgot Password                        (Jira: see board)

WHAT IT CHECKS
  Forgot Password -> enter a registered email -> Submit: a CONFIRMATION that the
  reset email was sent must appear, and no raw SMTP error (535 / BadCredentials /
  "Invalid login") may be shown.

HOW TO RUN
  1. pip install selenium            (one time only)
  2. python retest_TC05_forgot_password.py
  3. MANUAL PART (the script cannot read your inbox): after the script says
     "check inbox", open the Gmail of the account below, confirm the reset email
     arrived, then do the reset-link / code / new-password steps (TC-05 steps 5-10)
     by hand and take screenshots.

HOW TO READ THE RESULT
  PASSED  -> confirmation shown and no SMTP error (backend mail credentials fixed).
  FAILED  -> still shows an error or no confirmation.
"""
from alds_common import *

with Retest("TC-05", "Forgot Password") as t:
    email, _ = ACCOUNTS["leadgen"]      # use any registered account whose inbox you can open
    t.step("Open the login page and click Forgot Password")
    t.driver.get(BASE_URL)
    link = t.wait.until(EC.element_to_be_clickable((
        By.XPATH,
        f"//*[self::a or self::button or self::span or self::p]"
        f"[contains(translate(normalize-space(.),'{UPPER}','{LOWER}'),'forgot password')]")))
    click(t.driver, link)

    t.step("Enter the registered email and submit")
    box = t.wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, 'input[type="email"], input[name="email"]')))
    clear_and_type(box, email)
    t.shot("forgot_form")
    submit = t.wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, 'button[type="submit"]')))
    click(t.driver, submit)

    t.step("Observe the response")
    sent = any(wait_for_text(t.driver, w, 20) for w in ("email sent", "reset link", "check your email", "has been sent", "sent"))
    t.check(sent, "A confirmation that the password-reset email was sent is displayed")
    txt = body_text(t.driver).lower()
    t.check(not any(w in txt for w in ("535", "badcredentials", "invalid login", "username and password not accepted")),
            "No raw SMTP / BadCredentials error is shown to the user")
    t.shot("result")
    print(f"\n  >> MANUAL: check the inbox of {email} for the reset email, then finish steps 5-10.")
