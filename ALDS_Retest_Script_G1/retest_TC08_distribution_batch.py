"""
RETEST TC-08  -  Telemarketer: login and distribution of 10 leads per batch

WHAT IT CHECKS
  After logging in as the Telemarketer, the Dashboard and the Assigned Leads list
  must show exactly 10 distributed leads (no missing / duplicated records).

HOW TO RUN
  1. pip install selenium            (one time only)
  2. Use a Telemarketer account that has JUST received its first batch.
     (If the account already processed leads, the total will be higher - then
      change EXPECTED_BATCH in alds_common.py or use a fresh account.)
  3. python retest_TC08_distribution_batch.py

HOW TO READ THE RESULT
  PASSED -> 10 leads in the list (defect fixed).  FAILED -> e.g. 8 of 8 (still broken).
"""
from alds_common import *

with Retest("TC-08", "Telemarketer - login x distribution (10 per batch)") as t:
    login(t, "telemarketer")
    t.step("Check the Dashboard")
    dash = body_text(t.driver)
    print("  Dashboard text (for evidence):", " | ".join(dash.split("\n")[:25]))
    t.shot("dashboard")
    t.check(re.search(rf"\b{EXPECTED_BATCH}\b", dash) is not None,
            f"The Dashboard shows {EXPECTED_BATCH} distributed leads")

    t.step("Open the Assigned Leads list and count the leads")
    open_leads_page(t)
    total = lead_total(t.driver)
    rows = len(lead_rows(t.driver))
    t.check(total == EXPECTED_BATCH, f"The Lead List shows exactly {EXPECTED_BATCH} assigned leads",
            f"list reports total={total}, visible rows={rows}")
    names = [r.text.split("\n")[0] for r in lead_rows(t.driver)]
    t.check(len(names) == len(set(names)), "No duplicated lead records", f"{len(names)} rows read")
    t.shot("lead_list")
