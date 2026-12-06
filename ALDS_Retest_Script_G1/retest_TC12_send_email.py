"""
RETEST TC-12  -  Telemarketer: Send Email                (Jira: KAN-11)

WHAT IT CHECKS
  Clicking the EMAIL icon opens the "Send An Email" window (it must NOT log the user
  out). Then the template "Congratulations! You're Eligible for a Free Hot Water System
  Upgrade" is chosen, every [placeholder] is replaced with real values (customer name,
  contact info, website, telemarketer name), the email is sent, and it appears in
  "Emails Sent".

HOW TO RUN
  1. pip install selenium            (one time only)
  2. IMPORTANT: this sends a REAL email to the lead's address shown in the "To" field.
     Use a test lead whose email is YOUR OWN address, or set TEST_TO below.
  3. python retest_TC12_send_email.py
"""
from alds_common import *

TEST_TO = ""      # e.g. "myown@gmail.com" - leave "" to use the lead's own email
SUBJECT_KEY = "Congratulations"                 # the template subject to choose
TELEMARKETER_NAME = "Justin Lee Layug"
CONTACT_INFO = ACCOUNTS["telemarketer"][0] if isinstance(ACCOUNTS["telemarketer"], (tuple, list)) else "justinleelayug@gmail.com"
WEBSITE = BASE_URL


def fill_template(text, customer):
    """Replace every placeholder of the template with a real value."""
    rep = {
        "customer's name": customer, "customer": customer,
        "your contact information": CONTACT_INFO,
        "your website url": WEBSITE,
        "telemarketer name": TELEMARKETER_NAME,
    }
    def sub(m):
        key = m.group(1).strip().lower().replace("\u2019", "'")
        return rep.get(key, "Test")
    return re.sub(r"\[([^\]]+)\]", sub, text)


with Retest("TC-12", "Telemarketer - Send Email") as t:
    login(t, "telemarketer")
    open_leads_page(t)

    t.step("Click the email icon of the first lead")
    scroll_grid_left(t.driver)
    row = lead_rows(t.driver)[0]
    try:
        customer = row.find_element(By.CSS_SELECTOR, "[data-field='name']").text.strip() or "Customer"
    except Exception:
        customer = "Customer"
    print("  Customer name used in the email:", customer)
    click(t.driver, row_button(row, "AttachEmailIcon"))
    opened = wait_for_text(t.driver, "send an email", 10)
    logged_out = present(t.driver, By.CSS_SELECTOR, 'input[type="password"]', 1)
    t.check(not logged_out, "The email icon does NOT log the user out")
    t.check(opened, "The 'Send An Email' window opens")
    t.shot("email_window")
    if not opened:
        raise StopTest()

    t.step("Choose the template subject, fill the placeholders, then Send")
    if TEST_TO:
        clear_and_type(find_input(t.driver, *EMAIL_FIELDS["to"]), TEST_TO)
    subject_combo = mui_combo_by_label(t, "Subject")
    click(t.driver, subject_combo)
    opts = t.wait.until(lambda d: [o for o in d.find_elements(By.CSS_SELECTOR, "li[role='option']") if o.is_displayed()])
    chosen = next((o for o in opts if SUBJECT_KEY.lower() in o.text.lower()), opts[0])
    subject_text = chosen.text.strip()
    print("  Subject chosen:", subject_text)
    t.check(SUBJECT_KEY.lower() in subject_text.lower(), "The Free Hot Water System Upgrade template is selectable", subject_text)
    click(t.driver, chosen)
    text = find_input(t.driver, *EMAIL_FIELDS["text"])
    t.wait.until(lambda d: text.get_attribute("value").strip())
    original = text.get_attribute("value")
    t.check("free hot water system upgrade" in original.lower(), "Selecting the subject loads the template text")
    body = fill_template(original, customer)
    clear_and_type(text, body)
    t.check(not re.search(r"\[[^\]]+\]", text.get_attribute("value")), "No [placeholder] is left in the email text")
    t.shot("email_filled")
    send = t.wait.until(EC.element_to_be_clickable((By.XPATH, "//button[@type='submit' and normalize-space()='Send']")))
    click(t.driver, send)
    t.check(wait_for_text(t.driver, "email sent", 20) or wait_for_text(t.driver, "successfully", 2),
            "A successful email notification is displayed")
    t.shot("email_sent")

    t.step("Open Emails Sent and find the record")
    time.sleep(2)
    open_menu(t, "Emails")
    t.check(wait_for_text(t.driver, subject_text[:30], 20), "The sent email is listed in Emails Sent", subject_text[:40])
    t.shot("emails_sent_list")
