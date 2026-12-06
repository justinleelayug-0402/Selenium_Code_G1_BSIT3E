"""
alds_common.py  -  shared helpers for all ALDS retest scripts.

DO NOT RUN THIS FILE DIRECTLY. It is imported by the retest_TCxx_*.py scripts.
Keep it in the SAME folder as the retest scripts.

Edit the SETTINGS block below only if the URL / accounts change.
Page locators that were not visible in your reference scripts are collected in
the LOCATORS block so you only need to fix them in ONE place if a script
cannot find a field.
"""
import os
import re
import sys
import csv
import time
import argparse
import datetime

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException,
    NoSuchElementException,
    ElementClickInterceptedException,
    StaleElementReferenceException,
)

# ======================================================================
# SETTINGS  (change here only)
# ======================================================================
BASE_URL = os.getenv("ALDS_URL", "https://automaticleaddistribution.onrender.com/")

ACCOUNTS = {
    "leadgen": (
        os.getenv("LG_EMAIL", "anamariebartolome23@gmail.com"),
        os.getenv("LG_PASSWORD", "ABCabc123!"),
    ),
    "telemarketer": (
        os.getenv("TM_EMAIL", "justinleelayug@gmail.com"),
        os.getenv("TM_PASSWORD", "Abcabc123!"),
    ),
    "teamleader": (
        os.getenv("TL_EMAIL", "bsit3e@gmail.com"),
        os.getenv("TL_PASSWORD", "ABCabc123!"),
    ),
}

AU_PHONE = "0412345678"      # valid Australian mobile number used in test forms
EXPECTED_BATCH = 10          # leads per distribution batch (TC-08, TC-11)
LONG_WAIT = 120              # seconds - Render free hosting wakes up slowly
EVIDENCE_DIR = "evidence"    # screenshots are saved here
RESULTS_CSV = "retest_results.csv"

# ======================================================================
# LOCATORS  (field name attributes; adjust if your form uses other names)
# ======================================================================
LEAD_FIELDS = {          # Add New Lead form (from your scenario2 script)
    "name": "name",
    "phone": "phonenumber",
    "street": "streetaddress",
    "city": "city",
    "postcode": "postcode",
    "email": "emailaddress",
}
UPDATE_FIELDS = {        # Telemarketer Update Lead form: key -> (name attr, label text)
    "name": ("name", "Name"),
    "phone": ("phonenumber", "Phone"),
    "street": ("streetaddress", "Street"),
    "city": ("city", "City"),
    "postcode": ("postcode", "Postcode"),
    "email": ("emailaddress", "Email"),
    "remarks": ("remarks", "Remarks"),
}
EMAIL_FIELDS = {         # Send An Email window: key -> (name attr, label text)
    "from": ("from", "From"),
    "to": ("to", "To"),
    "text": ("text", "Text"),
}
USER_FIELDS = {          # Add New User form: key -> (name attr, label text)
    "fullname": ("name", "Full Name"),
    "email": ("email", "Email"),
    "password": ("password", "Password"),
}

LOWER = "abcdefghijklmnopqrstuvwxyz"
UPPER = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def stamp():
    return datetime.datetime.now().strftime("%m%d%H%M%S")


# ======================================================================
# Test runner / reporter
# ======================================================================
class Retest:
    """Context manager that opens Chrome, records checks, saves evidence,
    prints a PASSED / FAILED summary and appends it to retest_results.csv."""

    def __init__(self, tc_id, title):
        ap = argparse.ArgumentParser()
        ap.add_argument("--headless", action="store_true", help="run Chrome without a window")
        ap.add_argument("--no-pause", action="store_true", help="close the browser automatically")
        self.args, _ = ap.parse_known_args()
        self.tc_id, self.title = tc_id, title
        self.checks = []          # (passed?, text)
        self.blocked = None
        os.makedirs(EVIDENCE_DIR, exist_ok=True)

    # ---- browser -----------------------------------------------------
    def __enter__(self):
        opts = webdriver.ChromeOptions()
        opts.add_argument("--start-maximized")
        opts.add_argument("--force-device-scale-factor=1")
        if self.args.headless:
            opts.add_argument("--headless=new")
            opts.add_argument("--window-size=1920,1080")
        self.driver = webdriver.Chrome(options=opts)
        self.wait = WebDriverWait(self.driver, LONG_WAIT)
        print("\n" + "=" * 60)
        print(f"RETEST {self.tc_id}: {self.title}")
        print("=" * 60)
        return self

    def __exit__(self, exc_type, exc, tb):
        if exc_type is not None and exc_type.__name__ != "StopTest":
            self.shot("error")
            if exc_type is TimeoutException:
                self.fail("A required element did not appear in time "
                          f"(URL: {self.driver.current_url})")
            else:
                self.fail(f"Unexpected error: {exc_type.__name__}: {exc}")
                import traceback
                traceback.print_exception(exc_type, exc, tb)   # shows the exact failing line
        self._finish()
        return True   # error already reported; do not print a traceback

    # ---- recording ---------------------------------------------------
    def step(self, text):
        print(f"\n> {text}")

    def check(self, condition, expected, actual=""):
        ok = bool(condition)
        self.checks.append((ok, expected))
        print(f"  [{'PASS' if ok else 'FAIL'}] {expected}" + (f"  -> {actual}" if actual else ""))
        return ok

    def fail(self, text):
        self.checks.append((False, text))
        print(f"  [FAIL] {text}")

    def block(self, reason):
        self.blocked = reason
        print(f"  [BLOCKED] {reason}")

    def shot(self, name):
        path = os.path.join(EVIDENCE_DIR, f"{self.tc_id}_{name}.png")
        try:
            self.driver.save_screenshot(path)
            print(f"  (screenshot: {path})")
        except Exception:
            pass

    def _finish(self):
        passed = sum(1 for ok, _ in self.checks if ok)
        failed = len(self.checks) - passed
        if self.blocked:
            verdict = "BLOCKED"
        elif failed == 0 and passed > 0:
            verdict = "PASSED"
        else:
            verdict = "FAILED"
        print("\n" + "-" * 60)
        print(f"{self.tc_id} RETEST RESULT: {verdict}  "
              f"({passed} checks passed, {failed} failed)")
        if verdict == "FAILED":
            print("The defect is STILL PRESENT. Do not mark this case Passed;")
            print("attach the screenshots in the evidence folder to the Jira issue.")
        print("-" * 60)
        new = not os.path.exists(RESULTS_CSV)
        with open(RESULTS_CSV, "a", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            if new:
                w.writerow(["Date", "Test case", "Title", "Result", "Checks passed", "Checks failed", "Note"])
            w.writerow([datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), self.tc_id, self.title,
                        verdict, passed, failed, self.blocked or "; ".join(t for ok, t in self.checks if not ok)])
        self.verdict = verdict
        if not self.args.no_pause and not self.args.headless:
            input("\nPress Enter to close the browser...")
        self.driver.quit()


# ======================================================================
# Generic helpers
# ======================================================================
def body_text(driver):
    try:
        return driver.find_element(By.TAG_NAME, "body").text
    except Exception:
        return ""


def wait_for_text(driver, text, timeout=15):
    """True if `text` (case-insensitive) shows up on the page within timeout."""
    end = time.time() + timeout
    while time.time() < end:
        if text.lower() in body_text(driver).lower():
            return True
        time.sleep(0.3)
    return False


def text_never_appears(driver, text, seconds=5):
    """True if `text` does NOT show up during the next `seconds`."""
    return not wait_for_text(driver, text, seconds)


def present(driver, by, locator, timeout=3):
    try:
        WebDriverWait(driver, timeout).until(EC.visibility_of_element_located((by, locator)))
        return True
    except TimeoutException:
        return False


def click(driver, element):
    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", element)
    try:
        element.click()
    except (ElementClickInterceptedException, StaleElementReferenceException):
        driver.execute_script("arguments[0].click();", element)


def clear_and_type(element, value):
    element.click()
    element.send_keys(Keys.CONTROL, "a")
    element.send_keys(Keys.BACKSPACE)
    if value:
        element.send_keys(value)


def find_input(driver, name=None, label=None, timeout=10):
    """Find an <input>/<textarea> by name attribute, then by label text."""
    tries = []
    if name:
        tries.append((By.CSS_SELECTOR, f'input[name="{name}"], textarea[name="{name}"]'))
    if label:
        tries.append((By.XPATH,
                      f"//label[contains(normalize-space(.),'{label}')]/following::*[self::input or self::textarea][1]"))
        tries.append((By.CSS_SELECTOR, f'input[placeholder*="{label}" i], textarea[placeholder*="{label}" i]'))
    end = time.time() + timeout
    while time.time() < end:
        for by, loc in tries:
            shown = [el for el in driver.find_elements(by, loc) if el.is_displayed()]
            if shown:
                return shown[-1]        # newest = the one inside the dialog that is on top
        time.sleep(0.3)
    raise TimeoutException(f"Input not found (name={name}, label={label}). Fix LOCATORS in alds_common.py")


def pick_mui_option(t, combobox, option_text):
    """Open a Material-UI dropdown and choose an option by its visible text or data-value."""
    click(t.driver, combobox)
    xp = (f"//li[@role='option'][normalize-space()='{option_text}' or @data-value='{option_text}']")
    opt = t.wait.until(EC.visibility_of_element_located((By.XPATH, xp)))
    click(t.driver, opt)


def mui_combo_by_label(t, label):
    xp = (f"//*[normalize-space()='{label}']/ancestor::div[contains(@class,'MuiFormControl-root')][1]"
          "//*[@role='combobox' or @aria-haspopup='listbox']")
    return t.wait.until(EC.element_to_be_clickable((By.XPATH, xp)))


# ======================================================================
# Login / navigation
# ======================================================================
def attempt_login(t, email, password):
    """Fill the login form and click Log In (does not wait for the dashboard)."""
    d = t.driver
    d.get(BASE_URL)
    e = t.wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, 'input[type="email"]')))
    clear_and_type(e, email)
    p = t.wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, 'input[type="password"]')))
    clear_and_type(p, password)
    btn = t.wait.until(EC.element_to_be_clickable((By.XPATH, "//button[normalize-space()='Log In']")))
    click(d, btn)


def login(t, role):
    email, password = ACCOUNTS[role]
    if not email or not password:
        t.block(f"No credentials set for role '{role}'. Edit ACCOUNTS in alds_common.py "
                "or set the environment variables.")
        raise StopTest()
    t.step(f"Log in as {role}")
    attempt_login(t, email, password)

    def logged_in(d):
        txt = body_text(d)
        if re.search(r"dashboard", txt, re.I):
            return True
        # fallback: login form is gone and the sidebar menu is shown
        return bool(d.find_elements(By.CSS_SELECTOR, "li.ps-menuitem-root")) and \
            not d.find_elements(By.CSS_SELECTOR, 'input[type="password"]')

    # The site is on free Render hosting: after a nap the server needs 1-3 minutes
    # and the page just says "Loading...". Wait, and refresh / retry if it is stuck.
    ok = False
    attempts = 0
    stuck_since = time.time()
    end = time.time() + 300
    while time.time() < end and not ok:
        ok = logged_in(t.driver)
        if ok:
            break
        txt = body_text(t.driver).strip()
        if txt and "loading" not in txt.lower():
            stuck_since = time.time()
        if time.time() - stuck_since > 150 and attempts < 1:     # really stuck (refreshing earlier restarts the load)
            attempts += 1
            print("  (server still on 'Loading...' after 150 s; refreshing once)")
            t.driver.refresh()
            time.sleep(5)
            if t.driver.find_elements(By.CSS_SELECTOR, 'input[type="password"]'):
                attempt_login(t, email, password)
            stuck_since = time.time()
        time.sleep(0.5)
    t.check(ok, f"{role} is logged in (DASHBOARD / sidebar is displayed)")
    t.shot(f"login_{role}")
    if not ok:
        print("  URL now :", t.driver.current_url)
        print("  Page says:", " | ".join(body_text(t.driver).split("\n")[:12]))
        print("  -> If this shows a login error, check the email/password in ACCOUNTS (alds_common.py).")
        raise StopTest()


class StopTest(Exception):
    """Raised to stop a script early; the result is already recorded."""


def open_menu(t, label):
    """Click a sidebar menu item such as 'Leads' or 'Users'."""
    xp = (f"//li[contains(@class,'ps-menuitem-root')][.//*[normalize-space()='{label}']]"
          f" | //a[.//*[normalize-space()='{label}']] | //*[normalize-space()='{label}']")
    el = t.wait.until(EC.element_to_be_clickable((By.XPATH, xp)))
    click(t.driver, el)


# ======================================================================
# Lead-list helpers
# ======================================================================
def lead_rows(driver):
    rows = driver.find_elements(By.CSS_SELECTOR, ".MuiDataGrid-row")
    if not rows:
        rows = [r for r in driver.find_elements(By.CSS_SELECTOR, "tbody tr") if r.is_displayed()]
    return rows


def lead_total(driver):
    """Total leads from the pagination text, e.g. '1-8 of 8' -> 8 (None if not found)."""
    for sel in (".MuiTablePagination-displayedRows", ".MuiDataGrid-footerContainer"):
        for el in driver.find_elements(By.CSS_SELECTOR, sel):
            m = re.search(r"of\s+(\d+)", el.text)
            if m:
                return int(m.group(1))
    m = re.search(r"\d+\s*[–\-]\s*\d+\s+of\s+(\d+)", body_text(driver))
    return int(m.group(1)) if m else None


def open_leads_page(t, heading_regex=r"(ASSIGNED )?LEADS"):
    open_menu(t, "Leads")
    t.wait.until(lambda d: re.search(heading_regex, body_text(d)))
    t.wait.until(lambda d: lead_rows(d) or "no rows" in body_text(d).lower())
    time.sleep(1)


ACTION_POSITION = {"ViewIcon": 0, "EditIcon": 1, "CallIcon": 2, "AttachEmailIcon": 3}
# Actions column order seen in the Assigned Leads table: eye, pencil, phone, envelope


def scroll_grid_right(driver):
    """The lead table hides columns that are off-screen (the Actions column is the last one).
    Scroll the table to the far right so the Actions buttons exist in the page."""
    driver.execute_script(
        "document.querySelectorAll('.MuiDataGrid-virtualScroller').forEach(function(s){s.scrollLeft = s.scrollWidth;});")
    time.sleep(0.8)


def row_button(row, testid):
    """Return the clickable action in a lead row ('EditIcon', 'AttachEmailIcon', ...).
    1st try: MUI icon test-id.  2nd try: position inside the Actions cell."""
    driver = row.parent
    scroll_grid_right(driver)
    try:
        return row.find_element(
            By.XPATH, f".//*[local-name()='svg'][@data-testid='{testid}']/ancestor::*[self::button or self::a or @role='button'][1]")
    except NoSuchElementException:
        pass
    cell = None
    for _ in range(4):
        found = row.find_elements(By.CSS_SELECTOR, '[data-field="actions"], [data-field="action"]')
        cells = row.find_elements(By.CSS_SELECTOR, '[role="gridcell"], td')
        cell = found[0] if found else (cells[-1] if cells else row)
        items = cell.find_elements(By.CSS_SELECTOR, 'button, a, [role="button"]')
        if len(items) <= ACTION_POSITION.get(testid, 99):
            items = cell.find_elements(By.CSS_SELECTOR, "svg")
        idx = ACTION_POSITION[testid]
        if len(items) > idx:
            return items[idx]
        scroll_grid_right(driver)          # not rendered yet - scroll again and retry
    print("  Could not find the action button. Last cell HTML:")
    print("  ", cell.get_attribute("outerHTML")[:1500])
    raise NoSuchElementException(f"Action '{testid}' not found in the lead row")


# ======================================================================
# Add New Lead helpers (TC-06, TC-07)
# ======================================================================
def open_add_lead(t):
    d = t.driver
    try:
        t.wait.until(EC.invisibility_of_element_located((By.CSS_SELECTOR, ".MuiBackdrop-root")))
    except TimeoutException:
        pass
    # go through the Leads page first so the form is re-created EMPTY
    # (otherwise the values typed in the previous attempt stay in the form)
    try:
        open_menu(t, "Leads")
        time.sleep(1)
    except TimeoutException:
        pass
    open_menu(t, "Add New Lead")
    t.wait.until(EC.visibility_of_element_located((By.NAME, LEAD_FIELDS["name"])))


def fill_lead_form(t, data, skip=None):
    """Fill the Add New Lead form. `skip` = key to leave empty (name/type/phone/street/city/postcode/email)."""
    d = t.driver
    for key in ("name", "phone", "street", "city", "postcode", "email"):
        el = t.wait.until(EC.visibility_of_element_located((By.NAME, LEAD_FIELDS[key])))
        if key == skip:
            clear_and_type(el, "")          # make sure the tested field is really empty
            continue
        clear_and_type(el, data[key])
    if skip != "type":
        combo = t.wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, '[role="combobox"]')))
        pick_mui_option(t, combo, data["type"])


def submit_lead_form(t):
    btn = t.wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, 'button[type="submit"]')))
    click(t.driver, btn)


def validation_messages(driver):
    """Visible error / helper texts on the page (MUI helper text, alerts) for the evidence log."""
    out = []
    for el in driver.find_elements(By.CSS_SELECTOR, ".Mui-error, .MuiFormHelperText-root, [role='alert']"):
        try:
            if el.is_displayed() and el.text.strip():
                out.append(el.text.strip())
        except Exception:
            pass
    return sorted(set(out))


def update_succeeded(driver, timeout=10):
    """True when the app shows an 'updated / saved successfully' message.
    NOTE: the bare word 'updated' must NOT be used - the table header 'Updated At'
    and the form title 'Update Lead' are always on the page."""
    pattern = re.compile(r"(updated|saved)\s+successfully|successfully\s+(updated|saved)|"
                         r"lead\s+(has\s+been\s+)?updated|update\s+successful|\bsuccess\b", re.I)
    end = time.time() + timeout
    while time.time() < end:
        if pattern.search(body_text(driver)):
            return True
        time.sleep(0.3)
    return False


def pick_disposition(t, index=0):
    """Choose a Call Disposition in the Update Lead form (first, second, ... available option)."""
    d = t.driver
    combos = [c for c in d.find_elements(By.CSS_SELECTOR, '[role="combobox"]') if c.is_displayed()]
    target = None
    for c in combos:
        try:
            box = c.find_element(By.XPATH, "./ancestor::div[contains(@class,'MuiFormControl-root')][1]")
            if "disposition" in box.text.lower():
                target = c
                break
        except NoSuchElementException:
            pass
    if target is None and combos:
        target = combos[-1]
    if target is None:
        return None
    click(d, target)
    opts = t.wait.until(lambda x: [o for o in x.find_elements(By.CSS_SELECTOR, 'li[role="option"]')
                                   if o.is_displayed() and o.text.strip()
                                   and not re.match(r"(choose|select|none|--)", o.text.strip(), re.I)])
    choice = opts[index % len(opts)]
    name = choice.text.strip()
    click(d, choice)
    return name


def invalid_fields(driver):
    """names of the visible inputs the form marks as invalid (aria-invalid="true")."""
    out = []
    for el in driver.find_elements(By.CSS_SELECTOR, '[aria-invalid="true"]'):
        try:
            if el.is_displayed():
                out.append(el.get_attribute("name") or el.get_attribute("id") or el.tag_name)
        except Exception:
            pass
    return out


def close_dialogs(driver, tries=4):
    """Close any open dialog (a failed update leaves the form open)."""
    for _ in range(tries):
        if not driver.find_elements(By.CSS_SELECTOR, ".MuiDialog-root, .MuiModal-root:not(.MuiPopover-root)"):
            return
        for b in driver.find_elements(By.XPATH, "//button[normalize-space()='Cancel' or normalize-space()='Close' or normalize-space()='CANCEL' or normalize-space()='CLOSE']"):
            try:
                if b.is_displayed():
                    click(driver, b)
                    break
            except Exception:
                pass
        else:
            webdriver.ActionChains(driver).send_keys(Keys.ESCAPE).perform()
        time.sleep(0.8)


def wait_backdrop_gone(driver, timeout=40):
    """Wait until no dark overlay (MUI backdrop of a dialog / success popup) is visible."""
    end = time.time() + timeout
    while time.time() < end:
        try:
            shown = [b for b in driver.find_elements(By.CSS_SELECTOR, ".MuiBackdrop-root")
                     if b.is_displayed() and b.get_attribute("aria-hidden") is not None
                     and "MuiBackdrop-invisible" not in (b.get_attribute("class") or "")]
        except StaleElementReferenceException:
            continue                      # the overlay was just removed - check again
        if not shown:
            return True
        time.sleep(0.5)
    return False


def wait_update_result(driver, timeout=25):
    """After clicking UPDATE: 'saved' (success message, or the form closed),
    'rejected' (form still open and marks fields invalid) or 'unknown' (timeout)."""
    end = time.time() + timeout
    while time.time() < end:
        if update_succeeded(driver, 0.1):
            return "saved"
        form_open = any(e.is_displayed() for e in driver.find_elements(By.CSS_SELECTOR, 'input[name="phonenumber"]'))
        if not form_open:
            return "saved"
        if invalid_fields(driver):
            return "rejected"
        time.sleep(0.4)
    return "unknown"


def scroll_grid_left(driver):
    driver.execute_script(
        "document.querySelectorAll('.MuiDataGrid-virtualScroller').forEach(function(s){s.scrollLeft = 0;});")
    time.sleep(0.6)


def row_by_id(driver, lead_id):
    for r in lead_rows(driver):
        try:
            if r.get_attribute("data-id") == lead_id:
                return r
        except StaleElementReferenceException:
            pass
    return None
