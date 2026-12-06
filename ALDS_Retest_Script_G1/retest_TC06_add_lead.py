"""
RETEST TC-06  -  Lead Generation: Add New Lead and view it in the Lead List

WHAT IT CHECKS
  A valid lead is saved ("New lead added!") AND the new lead is visible in the
  Lead List when searched (it must not be hidden by demoHidden: true).

HOW TO RUN
  1. pip install selenium            (one time only)
  2. python retest_TC06_add_lead.py
  Each run creates a NEW lead with a unique name (Retest, Lead <timestamp>).

HOW TO READ THE RESULT
  PASSED  -> lead saved and visible in the list = defect fixed.
  FAILED  -> lead saved but not found in the list = demoHidden bug still present.
"""
from alds_common import *

name = f"Retest, Lead {stamp()}"
data = {"name": name, "type": "Schools", "phone": "0412345678", "street": "143 Test Street",
        "city": "San Fernando", "postcode": "2000", "email": "juan@gmail.com"}

with Retest("TC-06", "Lead Generation - Add New Lead") as t:
    login(t, "leadgen")

    t.step("Open Add New Lead and fill every field")
    open_add_lead(t)
    fill_lead_form(t, data)
    t.shot("form_filled")

    t.step("Submit the form")
    submit_lead_form(t)
    t.check(wait_for_text(t.driver, "new lead added", 30), "Success message 'New lead added!' is displayed")
    t.shot("saved")

    t.step("Open the Lead List and search for the new lead")
    try:
        t.wait.until(EC.invisibility_of_element_located((By.CSS_SELECTOR, ".MuiBackdrop-root")))
    except TimeoutException:
        pass
    open_menu(t, "Leads")
    search = t.wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, 'input[placeholder="Search"]')))
    clear_and_type(search, name)
    found = present(t.driver, By.XPATH, f"//*[normalize-space()='{name}']", 20)
    t.check(found, f"The new lead '{name}' appears in the Lead List with its information")
    t.shot("lead_list")
