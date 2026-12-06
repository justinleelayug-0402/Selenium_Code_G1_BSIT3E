"""
RETEST TC-07  -  Lead Generation: Add lead with an EMPTY required field

WHAT IT CHECKS
  The form is tried 7 times, each time leaving ONE field empty (Name, Type, Phone,
  Street, City, Postcode, Lead Email). Every time a validation error must appear
  and the lead must NOT be saved ("New lead added!" must not show).

HOW TO RUN
1. pip install selenium            (one time only)
2. python retest_TC07_add_lead_empty_fields.py

HOW TO READ THE RESULT
  Each field prints [PASS]/[FAIL]. Phone and Lead Email were the failing fields
  in the first run. PASSED only if all 7 are rejected.
  NOTE: if a field is still optional, that attempt saves a lead named "Retest, ..."
- delete it afterwards.
"""
from alds_common import *

base = {"name": "", "type": "Schools", "phone": "0412345678", "street": "143 Test Street",
        "city": "San Fernando", "postcode": "2000", "email": "juan@gmail.com"}
FIELDS = [("name", "LEAD NAME"), ("type", "LEAD TYPE"), ("phone", "PHONE"),
          ("street", "STREET"), ("city", "CITY"), ("postcode", "POSTCODE"), ("email", "LEAD EMAIL")]

with Retest("TC-07", "Lead Generation - Add lead with empty required field") as t:
    login(t, "leadgen")
    for key, label in FIELDS:
        t.step(f"Leave {label} empty and submit")
        data = dict(base, name=f"Retest, Empty {key} {stamp()}")
        open_add_lead(t)
        fill_lead_form(t, data, skip=key)
        if key == "phone":
            phone_el = t.driver.find_element(By.NAME, LEAD_FIELDS["phone"])
            print(f"  [DEBUG] phone value before submit: {phone_el.get_attribute('value')!r}")
        submit_lead_form(t)
        saved = wait_for_text(t.driver, "new lead added", 6)
        t.check(not saved, f"Empty {label}: validation error shown, form not submitted, lead not saved",
                "lead WAS saved" if saved else "")
        t.shot(f"empty_{key}")
        if saved:     # let the success popup close before the next round
            time.sleep(4)
            t.driver.refresh()
            time.sleep(2)