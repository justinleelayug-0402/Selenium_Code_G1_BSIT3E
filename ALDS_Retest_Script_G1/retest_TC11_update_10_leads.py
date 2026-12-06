"""
RETEST TC-11  -  Telemarketer: update 10 leads and receive the 2nd batch of 10

WHAT IT CHECKS
  1st batch = 10 leads. After all 10 leads are updated (phone, remarks, call
  disposition), the system loads the 2nd batch so the list total becomes 20 (not 16).

HOW TO RUN
  1. pip install selenium            (one time only)
  2. Use a Telemarketer account whose list shows exactly 10 leads ("1-10 of 10").
     All 10 leads are (re)updated from lead 1 to lead 10, even if an earlier run updated some.
  3. python retest_TC11_update_10_leads.py      (takes several minutes)
  WARNING: this really updates leads on that account.

HOW TO READ THE RESULT
  PASSED -> 10 then 20.   FAILED -> 8 then 16 (batch-size defect still present).
  A lead counts as saved only when the list afterwards shows the chosen Call Disposition.
"""
from alds_common import *
from selenium.common.exceptions import StaleElementReferenceException

with Retest("TC-11", "Telemarketer - Update 10 leads x distribution") as t:
    login(t, "telemarketer")
    open_leads_page(t)
    first = lead_total(t.driver)
    t.check(first == EXPECTED_BATCH, f"1st batch contains {EXPECTED_BATCH} leads", f"total={first}")
    t.shot("first_batch")

    scroll_grid_left(t.driver)
    # Redo ALL 10 leads from lead 1: remember the ids of the current 10 rows
    all_ids = [r.get_attribute("data-id") for r in lead_rows(t.driver)]
    print(f"  Leads to update in this run: {len(all_ids)}")
    done_ids = set()

    for k, lead_id in enumerate(all_ids):
        n = k + 1
        t.step(f"Update lead {n} of {EXPECTED_BATCH}")
        print("  Lead row id:", lead_id)
        opened = False
        for attempt in range(4):                      # the grid re-renders: re-find the row each time
            try:
                wait_backdrop_gone(t.driver)
                scroll_grid_left(t.driver)
                row = row_by_id(t.driver, lead_id)
                if row is None:
                    time.sleep(1)
                    continue
                t.driver.execute_script("arguments[0].scrollIntoView({block:'center'});", row)
                time.sleep(0.5)
                click(t.driver, row_button(row, "EditIcon"))
                t.wait.until(lambda d: "update lead" in body_text(d).lower())
                opened = True
                break
            except StaleElementReferenceException:
                time.sleep(1)
        if not opened:
            t.check(False, f"Lead {n}: Update Lead form could be opened")
            continue
        clear_and_type(find_input(t.driver, *UPDATE_FIELDS["phone"]), AU_PHONE)
        clear_and_type(find_input(t.driver, *UPDATE_FIELDS["remarks"]), f"Retest remarks {stamp()} #{n}")
        chosen = pick_disposition(t, k)
        print("  Call Disposition chosen:", chosen)

        update_xp = "//button[normalize-space()='UPDATE' or normalize-space()='Update']"
        click(t.driver, t.wait.until(EC.element_to_be_clickable((By.XPATH, update_xp))))
        result = wait_update_result(t.driver, 10)
        if result == "rejected":
            bad = invalid_fields(t.driver)
            print("  Form marks these fields invalid:", bad, "- correcting them with valid test values")
            for name in bad:
                if "phone" in name.lower():
                    clear_and_type(find_input(t.driver, name), AU_PHONE)
                elif "email" in name.lower():
                    clear_and_type(find_input(t.driver, name), "retest@example.com.au")
            click(t.driver, t.wait.until(EC.element_to_be_clickable((By.XPATH, update_xp))))
            wait_update_result(t.driver, 10)
        t.shot(f"lead_{n}")

        wait_backdrop_gone(t.driver, 40)
        close_dialogs(t.driver)
        open_menu(t, "Dashboard")                     # leave and re-enter so the list is reloaded
        time.sleep(2)
        open_leads_page(t)
        scroll_grid_left(t.driver)
        saved = False
        for _ in range(3):
            try:
                saved_row = row_by_id(t.driver, lead_id)
                saved = bool(saved_row is not None and chosen and chosen in saved_row.text)
                break
            except StaleElementReferenceException:
                time.sleep(1)
        t.check(saved, f"Lead {n} is saved: the list shows Call Disposition '{chosen}'")
        done_ids.add(lead_id)

    t.step("Check that the 2nd batch was loaded")
    time.sleep(3)
    second = lead_total(t.driver)
    t.check(second == 2 * EXPECTED_BATCH, f"2nd batch loaded: total is {2 * EXPECTED_BATCH}",
            f"total={second}")
    t.shot("second_batch")
