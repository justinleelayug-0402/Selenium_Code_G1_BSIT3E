"""
RETEST TC-10  -  Telemarketer: Update lead with EMPTY required fields

WHAT IT CHECKS
  In the Update Lead form each field is cleared one at a time (Name, Phone, Street,
  City, Postcode, Lead Email, Remarks). The form must show a validation error and
  must NOT save. (Phone, Lead Email and Remarks failed in the first run.)

HOW TO RUN
  1. pip install selenium            (one time only)
  2. python retest_TC10_update_empty_fields.py
  If the script says "Input not found", open alds_common.py and correct the
  field names in UPDATE_FIELDS (right-click the field in Chrome > Inspect > name="...").
  NOTE: it edits the FIRST assigned lead. If a field is still optional the update
  will save with that field blank - restore the lead's data afterwards.
"""
from alds_common import *

with Retest("TC-10", "Telemarketer - Update lead with empty required fields") as t:
    login(t, "telemarketer")
    open_leads_page(t)

    for key, (fname, flabel) in UPDATE_FIELDS.items():
        t.step(f"Edit the first lead, leave {key.upper()} empty and click UPDATE")
        row = lead_rows(t.driver)[0]
        click(t.driver, row_button(row, "EditIcon"))
        t.wait.until(lambda d: "update lead" in body_text(d).lower())
        if key != "phone":
            # the form also checks the phone FORMAT (Australian number), so give it a valid one;
            # otherwise a format error would be mistaken for the empty-field error
            clear_and_type(find_input(t.driver, *UPDATE_FIELDS["phone"]), AU_PHONE)
        field = find_input(t.driver, fname, flabel)
        clear_and_type(field, "")
        btn = t.wait.until(EC.element_to_be_clickable(
            (By.XPATH, "//button[normalize-space()='UPDATE' or normalize-space()='Update']")))
        click(t.driver, btn)
        saved = wait_for_text(t.driver, "updated", 5) or wait_for_text(t.driver, "success", 1)
        print("  Messages on screen:", validation_messages(t.driver) or "none",
              "| field validity:", t.driver.execute_script("return arguments[0].validationMessage", field) or "none")
        t.check(not saved, f"Empty {key.upper()}: validation error shown and the lead is not updated",
                "update was ACCEPTED" if saved else "")
        t.shot(f"empty_{key}")
        t.driver.get(BASE_URL.rstrip("/") + "/")      # reset the page state
        if saved:
            time.sleep(2)
        try:
            present(t.driver, By.XPATH, "//*[normalize-space()='DASHBOARD']", 15)
            open_leads_page(t)
        except TimeoutException:
            login(t, "telemarketer"); open_leads_page(t)
