"""
RETEST TC-17  -  Team Leader: Add User                    (Jira: KAN-14)

WHAT IT CHECKS
  A Team Leader can create a new user (Telemarketer role). The user is saved, the
  app returns to the Users page (/AdminUsers, "Chromagen Staffs") and the new user
  appears as a row in the Users grid with the Telemarketer role.

HOW TO RUN
  1. You were not given a Team Leader account. Put it in alds_common.py (ACCOUNTS ->
     "teamleader") or in PowerShell:
        $env:TL_EMAIL="teamleader@example.com"; $env:TL_PASSWORD="yourpassword"
  2. pip install selenium            (one time only)
  3. python retest_TC17_add_user.py   (creates a user with a unique email each run)
"""
from alds_common import *
from selenium.common.exceptions import StaleElementReferenceException

FIELD_JS = """
var e = arguments[0], t = [];
['name','id','placeholder','aria-label','type'].forEach(function(a){ t.push(e.getAttribute(a) || ''); });
if (e.labels) for (var i = 0; i < e.labels.length; i++) t.push(e.labels[i].innerText);
return t.join(' ').toLowerCase();
"""


def is_search_box(e):
    """True for the header search box (placeholder 'Search', 'Search...', 'Search…')."""
    return (e.get_attribute("placeholder") or "").strip().lower().startswith("search")


def fill_user_form(t, user):
    """Fill every visible field of the Add New User form by its name/label/placeholder."""
    d = t.driver
    count = 0
    for e in d.find_elements(By.CSS_SELECTOR, "input, textarea"):
        try:
            if not e.is_displayed() or is_search_box(e):
                continue
            ty = (e.get_attribute("type") or "text").lower()
            if ty in ("hidden", "checkbox", "radio", "file", "submit", "button"):
                continue
            if e.get_attribute("role") == "combobox" or "MuiSelect" in (e.get_attribute("class") or ""):
                continue
            info = d.execute_script(FIELD_JS, e)
        except StaleElementReferenceException:
            continue
        if "password" in info:
            val = user["password"]
        elif "email" in info:
            val = user["email"]
        elif "first" in info:
            val = "Retest"
        elif "last" in info or "surname" in info:
            val = "User" + user["email"][6:20]
        elif "name" in info:
            val = user["fullname"]
        elif any(k in info for k in ("phone", "mobile", "contact", "number")):
            val = AU_PHONE
        else:
            val = "Retest"
        print(f"  field [{info.strip()}] <- {val if 'password' not in info else '(password)'}")
        clear_and_type(e, val)
        count += 1
    # dropdowns: Role = Telemarketer, anything else = first option
    for cb in d.find_elements(By.CSS_SELECTOR, "[role='combobox']"):
        try:
            if not cb.is_displayed():
                continue
            click(d, cb)
            opts = t.wait.until(lambda x: [o for o in x.find_elements(By.CSS_SELECTOR, "li[role='option']") if o.is_displayed()])
            pick = next((o for o in opts if "telemarketer" in o.text.lower()), opts[0])
            print("  dropdown option chosen:", pick.text)
            click(d, pick)
            count += 1
            time.sleep(0.5)
        except (StaleElementReferenceException, TimeoutException):
            pass
    return count


def find_search_bar(driver):
    """The visible 'Search' input in the page header."""
    for e in driver.find_elements(By.CSS_SELECTOR, "input"):
        try:
            if e.is_displayed() and is_search_box(e):
                return e
        except StaleElementReferenceException:
            pass
    return None


def grid_texts(driver):
    out = []
    for r in lead_rows(driver):
        try:
            out.append((r.get_attribute("textContent") or "").strip())
        except StaleElementReferenceException:
            pass
    return out


def find_user_row(driver, email):
    """Return the grid row whose text contains `email` (rows are read via textContent,
    so the '...' cut-off of long names does not matter). None if not found."""
    email = email.lower()
    for r in lead_rows(driver):
        try:
            txt = (r.get_attribute("textContent") or "") + " " + (r.text or "")
            if email in txt.lower():
                return r
        except StaleElementReferenceException:
            pass
    return None


def find_user_in_grid(driver, email, max_scrolls=25):
    """Look for the user in the grid; scroll down page by page if the list is long."""
    driver.execute_script(
        "document.querySelectorAll('.MuiDataGrid-virtualScroller').forEach(function(s){s.scrollTop = 0;});")
    time.sleep(0.5)
    for _ in range(max_scrolls):
        row = find_user_row(driver, email)
        if row is not None:
            return row
        before = driver.execute_script(
            "var s=document.querySelector('.MuiDataGrid-virtualScroller'); return s ? s.scrollTop : -1;")
        driver.execute_script(
            "document.querySelectorAll('.MuiDataGrid-virtualScroller').forEach(function(s){s.scrollTop += s.clientHeight;});")
        time.sleep(0.6)
        after = driver.execute_script(
            "var s=document.querySelector('.MuiDataGrid-virtualScroller'); return s ? s.scrollTop : -1;")
        if after == before:          # reached the bottom
            break
    return find_user_row(driver, email)


def row_email(row):
    """Email shown in a grid row (looks for the cell that contains '@')."""
    for c in row.find_elements(By.CSS_SELECTOR, '[role="gridcell"], td'):
        try:
            txt = (c.get_attribute("textContent") or "").strip()
            if "@" in txt:
                return txt
        except StaleElementReferenceException:
            pass
    return None


def run_search(t, term, needle, wait=6):
    """Type `term` in the header Search bar and wait until a table row containing `needle`
    shows up. Tries: typing only -> Enter -> magnifier button. Returns True/False
    (None if the Search bar does not exist)."""
    d = t.driver
    if "adminusers" not in d.current_url.lower():
        open_menu(t, "Users")
        time.sleep(2)
    box = find_search_bar(d)
    if box is None:
        return None
    clear_and_type(box, term)

    def hit():
        return any(needle.lower() in x.lower() for x in grid_texts(d))

    def poll():
        end = time.time() + wait
        while time.time() < end:
            if hit():
                return True
            time.sleep(0.5)
        return False

    if poll():
        return True
    try:
        box.send_keys(Keys.ENTER)
    except Exception:
        pass
    if poll():
        return True
    try:                                              # magnifier icon next to the box
        for b in d.find_elements(By.XPATH, "//button[.//*[@data-testid='SearchIcon']]"):
            if b.is_displayed():
                click(d, b)
                break
    except Exception:
        pass
    return poll()


uid = stamp()
user = {"fullname": f"Retest User {uid}", "email": f"retest{uid}@gmail.com", "password": "ABCabc123!"}

with Retest("TC-17", "Team Leader - Add User") as t:
    login(t, "teamleader")

    t.step("Open the Users page")
    open_menu(t, "Users")
    t.check(wait_for_text(t.driver, "staffs", 15) or "adminusers" in t.driver.current_url.lower(),
            "The Users page is displayed")

    t.step("Open the Create New User form and fill it in")
    open_menu(t, "Add New User")
    t.wait.until(lambda d: len([e for e in d.find_elements(By.CSS_SELECTOR, "input, textarea")
                                if e.is_displayed() and not is_search_box(e)]) >= 2)
    time.sleep(1)
    t.shot("form_opened")
    filled = fill_user_form(t, user)
    t.check(filled >= 3, "The Add New User form is displayed and filled in", f"{filled} fields filled")
    t.shot("form_filled")

    t.step("Click Add New User")
    btn = t.wait.until(EC.element_to_be_clickable(
        (By.XPATH, "//button[contains(translate(normalize-space(.),'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz'),'add new user') or @type='submit']")))
    click(t.driver, btn)
    time.sleep(3)
    t.check(wait_for_text(t.driver, "success", 3) or wait_for_text(t.driver, "created", 3) or wait_for_text(t.driver, "added", 3),
            "A success confirmation is displayed")
    try:                                   # the redirect can be slow on Render: wait up to 15 s
        WebDriverWait(t.driver, 15).until(lambda d: "adminusers" in d.current_url.lower())
    except TimeoutException:
        pass
    t.check("adminusers" in t.driver.current_url.lower(),
            "The app returns to the Users page (not the Leads page)", t.driver.current_url)
    t.shot("after_submit")

    t.step("Open the Users page and search for the new user in the Search bar")
    wait_backdrop_gone(t.driver)
    close_dialogs(t.driver)
    open_menu(t, "Users")
    t.check(wait_for_text(t.driver, "staffs", 15) or "adminusers" in t.driver.current_url.lower(),
            "The Users page is displayed again")
    t.wait.until(lambda d: lead_rows(d))
    time.sleep(2)
    d = t.driver
    email = user["email"]
    rows_before = len(grid_texts(d))
    print(f"  rows shown before searching: {rows_before}")

    # --- what we know about the new user from the full list (employee ID) and a control user
    base_row = find_user_in_grid(d, email)
    emp_id, other_email = "", None
    if base_row is not None:
        base_text = (base_row.get_attribute("textContent") or "")
        emp_id = base_text.split("Retest User")[0].strip()
    for r in lead_rows(d):
        try:
            if email.lower() not in (r.get_attribute("textContent") or "").lower():
                other_email = row_email(r)
                if other_email:
                    break
        except StaleElementReferenceException:
            pass
    d.execute_script("document.querySelectorAll('.MuiDataGrid-virtualScroller').forEach(function(s){s.scrollTop = 0;});")
    time.sleep(0.5)

    # --- control: does the Search bar find an EXISTING user at all?
    control_ok = None
    if other_email:
        control_ok = run_search(t, other_email, other_email)
        print(f"  [INFO] Control search for an existing user '{other_email}': "
              f"{'found' if control_ok else 'NOT found'} ({len(grid_texts(d))} row(s) shown)")
        t.shot("users_search_control")

    # --- search for the new user: full name -> email -> employee ID
    terms = [("full name", user["fullname"]), ("email", email)]
    if emp_id:
        terms.append(("employee ID", emp_id))
    found_term, row = None, None
    for label, term in terms:
        ok = run_search(t, term, email)
        if ok is None:
            t.fail("The Search bar was not found on the Users page")
            break
        print(f"  search by {label} '{term}': {len(grid_texts(d))} row(s) shown -> "
              f"{'FOUND' if ok else 'not found'}")
        t.shot("users_search_" + label.replace(" ", "_"))
        if ok:
            found_term, row = (label, term), find_user_row(d, email)
            break

    if found_term:
        t.check(True, "Searching the new user in the Search bar shows it in the table",
                f"found by {found_term[0]}")
    else:
        t.check(False, "Searching the new user in the Search bar shows it in the table",
                "no search term returned the new user")
        if control_ok:
            print("  [INFO] The Search bar works for existing users but NOT for the newly added one.")
        elif control_ok is False:
            print("  [INFO] The Search bar did not find the existing control user either: "
                  "it may not filter this table.")
        # no search result: clear the box and check the user exists in the full list
        box = find_search_bar(d)
        if box is not None:
            clear_and_type(box, "")
            time.sleep(2)
        row = find_user_in_grid(d, email)
        t.check(row is not None, f"The new user '{email}' exists in the Users list (checked without search)")

    if row is not None:
        d.execute_script("arguments[0].scrollIntoView({block:'center'});", row)
        d.execute_script("arguments[0].style.outline='3px solid #00c853';", row)
        row_text = (row.get_attribute("textContent") or "")
        print("  Row text:", row_text.strip())
        t.check("telemarketer" in row_text.lower(), "The new user has the Telemarketer role")
        t.check("retest user" in row_text.lower(), "The new user's full name is shown in the list")
    t.shot("users_list")
