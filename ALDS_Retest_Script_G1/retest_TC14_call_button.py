"""
RETEST TC-14  -  Telemarketer: Call button opens MicroSIP     (Jira: KAN-13)

WHAT IT CHECKS
  The Call button of a lead is a dialer link (callto:/tel:/sip:) that contains the
  lead's phone number, and clicking it does NOT open the "Send An Email" window.

HOW TO RUN
  1. Install MicroSIP on the test computer and set it as the handler for callto: links.
  2. pip install selenium            (one time only)
  3. python retest_TC14_call_button.py
  4. MANUAL PART: when Chrome asks "Open MicroSIP?", click Open, then take a screenshot
     showing MicroSIP with the lead's number in the dial field. DO NOT place the call.
     (A script cannot see a desktop program - the screenshot is the evidence.)
"""
from alds_common import *

HOOK_JS = """
window.__calls = [];
var _open = window.open;
window.open = function(u){ window.__calls.push(String(u)); return null; };
new MutationObserver(function(ms){ ms.forEach(function(m){ m.addedNodes.forEach(function(n){
  if (n.tagName === 'A' && n.href) window.__calls.push(n.href); }); }); })
  .observe(document.documentElement, {childList:true, subtree:true});
document.addEventListener('click', function(e){
  var a = e.target.closest && e.target.closest('a[href]'); if (a) window.__calls.push(a.href); }, true);
"""

with Retest("TC-14", "Telemarketer - Call button") as t:
    login(t, "telemarketer")
    open_leads_page(t)

    t.step("Locate the Call button of the first lead")
    scroll_grid_left(t.driver)
    row = lead_rows(t.driver)[0]
    row_digits = re.sub(r"\D", "", row.text)
    call_btn = row_button(row, "CallIcon")          # scrolls to the Actions column first
    holder = call_btn.find_elements(By.XPATH, "./ancestor-or-self::a[1]")
    print("  Call button HTML:", (holder[0] if holder else call_btn).get_attribute("outerHTML")[:400])
    t.check(call_btn is not None and call_btn.is_displayed(), "The Call button is displayed in the Actions column")

    t.step("Click the Call button and capture where it points")
    t.driver.execute_script(HOOK_JS)
    href = (holder[0].get_attribute("href") if holder else "") or ""
    click(t.driver, call_btn)
    time.sleep(2)
    calls = t.driver.execute_script("return window.__calls || [];")
    target = href or next((c for c in calls if re.match(r"(callto|tel|sip):", c, re.I)), "")
    print("  Link / navigation target:", target or calls or "(none captured)")
    t.check(re.match(r"(callto|tel|sip):", target, re.I) is not None,
            "The Call button uses a dialer protocol (callto/tel/sip), not an email handler",
            f"target={target or calls}")
    digits = re.sub(r"\D", "", target)
    t.check(len(digits) >= 8 and digits[-8:] in row_digits,
            "The link contains the lead's registered phone number", f"link digits={digits}")
    t.check("send an email" not in body_text(t.driver).lower(), "The Send An Email window is NOT opened")
    t.shot("after_call_click")
    print("\n  >> MANUAL: allow Chrome to open MicroSIP and screenshot the dial field (do not call).")
