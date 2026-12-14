"""Unit checks for tools/autotune_diff.py verdict logic. Run: python3 -I tools/test_autotune_diff.py"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from autotune_diff import verdict
f = {(35, 2000): (146, 0.99), (50, 1200): (300, 0.94), (60, 3100): (129, 0.966), (40, 900): (50, 0.9)}
ok = True
def chk(name, got, want):
    global ok
    good = got == want; ok &= good; print(("PASS" if good else "FAIL"), name, got)
chk("coast row rejected", verdict(25, 2600, -5.0, f), "REJECT-ROW")
chk("full-throttle row rejected", verdict(80, 2600, -14.5, f), "REJECT-ROW")
chk("autotune -15 % where the log says 0.99 is rejected", verdict(35, 2000, -14.3, f), "REJECT-DISAGREE")
chk("agreeing change accepted", verdict(50, 1200, -6.1, f), "ACCEPT")
chk("opposite direction rejected", verdict(60, 3100, +5.0, f), "REJECT-DISAGREE")
chk("thin data is no evidence", verdict(40, 900, -5.0, f), "NO-EVIDENCE")
chk("no data is no evidence", verdict(45, 1400, -5.0, f), "NO-EVIDENCE")
sys.exit(0 if ok else 1)
