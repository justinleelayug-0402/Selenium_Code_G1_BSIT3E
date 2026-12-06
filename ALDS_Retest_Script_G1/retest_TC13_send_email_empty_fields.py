"""
RETEST TC-13  -  Telemarketer: Send Email with EMPTY required fields   (Jira: KAN-12)

WHAT IT CHECKS
  The email icon opens the Send An Email window, and sending with FROM, TO, SUBJECT
  or TEXT left empty (one at a time) shows a validation message and does NOT send.
  Each round starts from a fresh Leads page. "Sent" means a NEW success notice appears
  or the window closes; "validation shown" means a message, a red field, or the
  browser's own required-field check.

HOW TO RUN
  1. pip install selenium            (one time only)
  2. python retest_TC13_send_email_empty_fields.py
  If it reports "Input not found", fix EMAIL_FIELDS in alds_common.py.
  NOTE: if a field is not validated the email IS sent - use a test lead.
"""
from alds_common import *

SUCCESS_WORDS = ("email sent", "sent successfully", "successfully sent", "has been sent", "success")


def open_email_window(t):
    if "send an email" in body_text(t.driver).lower():
        return True
    scroll_grid_left(t.driver)
    row = lead_rows(t.driver)[0]
    click(t.driver, row_button(row, "AttachEmailIcon"))
    return wait_for_text(t.driver, "send an email", 10)


def notices(driver):
    """Texts of toast / snackbar / alert elements currently visible (not page text)."""
    out = []
    sel = "[role='alert'], .MuiAlert-root, .MuiSnackbar-root, .Toastify__toast, .swal2-popup, [role='status']"
    for el in driver.find_elements(By.CSS_SELECTOR, sel):
        try:
            if el.is_displayed() and el.text.strip():
                out.append(el.text.strip())
        except Exception:
            pass
    return out


def browser_required_check(driver):
    """True when the browser's own HTML5 'required' check blocks an empty field."""
    return bool(driver.execute_script(
        "var f=document.querySelector('form'); return f ? !f.checkValidity() : false;"))


def window_open(driver):
    return "send an email" in body_text(driver).lower()


with Retest("TC-13", "Telemarketer - Send Email with empty required fields") as t:
    login(t, "telemarketer")

    for empty in ("from", "to", "subject", "text"):
        t.step(f"Leave {empty.upper()} empty and click Send")
        close_dialogs(t.driver)
        open_leads_page(t)                      # fresh page every round
        ok = open_email_window(t)
        t.check(ok, "The Send An Email window is displayed (user is not logged out)")
        if not ok:
            t.shot(f"no_window_{empty}")
            continue

        frm = find_input(t.driver, *EMAIL_FIELDS["from"])
        to = find_input(t.driver, *EMAIL_FIELDS["to"])
        clear_and_type(frm, "ana@gmail.com")
        clear_and_type(to, "example@gmail.com")
        if empty != "subject":                  # subject is a dropdown
            click(t.driver, mui_combo_by_label(t, "Subject"))
            opts = t.wait.until(lambda d: [o for o in d.find_elements(By.CSS_SELECTOR, "li[role='option']") if o.is_displayed()])
            click(t.driver, opts[0])
            time.sleep(1)
        text = find_input(t.driver, *EMAIL_FIELDS["text"])
        if empty == "subject":
            clear_and_type(text, "we are currently doing a test plan")
        elif empty == "text":
            clear_and_type(text, "")
        if empty == "from":
            clear_and_type(frm, "")
        if empty == "to":
            clear_and_type(to, "")

        before = set(notices(t.driver))
        send = t.wait.until(EC.element_to_be_clickable((By.XPATH, "//button[@type='submit' and normalize-space()='Send']")))
        click(t.driver, send)
        time.sleep(3)
        new = [n for n in notices(t.driver) if n not in before]
        toast_ok = any(w in n.lower() for n in new for w in SUCCESS_WORDS)
        closed = not window_open(t.driver)
        sent = toast_ok or closed
        shown = bool(invalid_fields(t.driver)) or bool(validation_messages(t.driver)) or browser_required_check(t.driver)
        print("  New notices:", new, "| window closed:", closed, "| validation shown:", shown)
        t.shot(f"empty_{empty}")
        t.check(shown and not sent,
                f"Empty {empty.upper()}: required-field validation shown and the email is not sent",
                "email WAS sent" if sent else ("no validation message" if not shown else ""))
