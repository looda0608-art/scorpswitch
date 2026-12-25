#!/usr/bin/env python3
"""Check the SCorpSwitch engine in index.html against an independent model.

    python3 tests/run_tests.py

The page's inline script runs headless (no DOM in QuickJS): it exports
window.SCorpSwitch and returns before any view code. Tests:
  1. 2026 constants against the primary sources,
  2. form-line checkpoints computed by hand,
  3. a grid of 2,160 input combinations against tests/reference.py,
  4. break-even consistency.
"""
import json
import os
import re
import sys

import quickjs

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import reference  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
INDEX = os.path.join(HERE, "..", "index.html")

html = open(INDEX, encoding="utf-8").read()
m = re.search(r"<script>\s*(\(function\(root\)\{.*?)</script>", html, re.S)
if not m:
    raise SystemExit("engine script not found in index.html")

ctx = quickjs.Context()
ctx.eval("var window = globalThis;")
ctx.eval(m.group(1))

passes, failures = 0, []


def check(name, ok, detail=""):
    global passes
    if ok:
        passes += 1
    else:
        failures.append(f"{name} {detail}")


def js(expr):
    return json.loads(ctx.eval(f"JSON.stringify({expr})"))


def close(a, b, tol=0.02):
    return abs(a - b) <= tol


# ---------------------------------------------------------------- 1. constants
C = js("SCorpSwitch.C")
check("SS wage base $184,500", C["SS_WAGE_BASE"] == 184500, C["SS_WAGE_BASE"])
check("std deduction 2026", C["STD_DED"] == {"single": 16100, "mfj": 32200}, C["STD_DED"])
check("additional Medicare thresholds", C["ADDL_MED_THRESHOLD"] == {"single": 200000, "mfj": 250000}, C["ADDL_MED_THRESHOLD"])
check("QBI thresholds", C["QBI_THRESHOLD"] == {"single": 201750, "mfj": 403500}, C["QBI_THRESHOLD"])
check("QBI phase-in end", {"single": 276750, "mfj": 553500} == C["QBI_RANGE_END"], C["QBI_RANGE_END"])
check("single brackets", [b[0] for b in C["BRACKETS"]["single"]][:-1] == [12400, 50400, 105700, 201775, 256225, 640600], C["BRACKETS"]["single"])
check("joint brackets", [b[0] for b in C["BRACKETS"]["mfj"]][:-1] == [24800, 100800, 211400, 403550, 512450, 768700], C["BRACKETS"]["mfj"])

# ------------------------------------------------------- 2. hand checkpoints
# Schedule SE, profit $120,000: 120,000 x .9235 = 110,820; x .153 = 16,955.46
check("SE tax at 120k", close(js("SCorpSwitch.compute(120000,54000,2200,0,false).llc.payroll"), 16955.46),
      js("SCorpSwitch.compute(120000,54000,2200,0,false).llc.payroll"))

# Form 1040 single, taxable $100,000: 1,240 + 4,560 + 22% x 49,600 = 16,712
check("federal tax 100k single", close(js("SCorpSwitch.federalTax(100000)"), 16712.0), js("SCorpSwitch.federalTax(100000)"))

# S-Corp payroll tax, salary $250,000 single: 2 x (6.2% x 184,500 + 1.45% x 250,000) + 0.9% x 50,000 = 30,578
check("payroll tax at 250k salary",
      close(js("SCorpSwitch.compute(300000,250000,0,0,false).scorp.payroll"), 30578.0),
      js("SCorpSwitch.compute(300000,250000,0,0,false).scorp.payroll"))

# §199A: full 20% at the threshold, nothing at the end of the range for a no-wage business
check("QBI full at threshold", close(js("SCorpSwitch.qbiDeduction(100000,201750,0,false)"), 20000.0),
      js("SCorpSwitch.qbiDeduction(100000,201750,0,false)"))
check("QBI zero at range end (no wages)", close(js("SCorpSwitch.qbiDeduction(100000,276750,0,false)"), 0.0))
check("QBI zero past range (no wages)", close(js("SCorpSwitch.qbiDeduction(100000,300000,0,false)"), 0.0))
check("SSTB zero at range end", close(js("SCorpSwitch.qbiDeduction(100000,276750,0,true)"), 0.0))
check("SSTB halfway with no wages = 20% x QBI x (1 - frac)^2 = 5,000", close(js("SCorpSwitch.qbiDeduction(100000,239250,0,true)"), 5000.0),
      js("SCorpSwitch.qbiDeduction(100000,239250,0,true)"))
# 2026 eligibility floor: $1,000 of QBI needed for the $400 minimum; below that the ordinary 20% rule still applies
check("QBI under $1,000 QBI -> ordinary 20% (no $400 floor)", close(js("SCorpSwitch.qbiDeduction(999,2000,0,false)"), 199.8),
      js("SCorpSwitch.qbiDeduction(999,2000,0,false)"))
check("QBI $400 minimum", close(js("SCorpSwitch.qbiDeduction(1000,2000,0,false)"), 400.0),
      js("SCorpSwitch.qbiDeduction(1000,2000,0,false)"))
check("QBI minimum capped at 20% of TI", close(js("SCorpSwitch.qbiDeduction(1000,1500,0,false)"), 300.0),
      js("SCorpSwitch.qbiDeduction(1000,1500,0,false)"))

# Additional Medicare Tax line: profit 270,709.26 -> netSE 250,000, so
# 22,878 SS + 7,250 Medicare + 0.9% x 50,000 = 30,578
check("SE tax with additional Medicare at 250k netSE",
      close(js("SCorpSwitch.compute(250000/0.9235,0,0,0,false).llc.payroll"), 30578.0),
      js("SCorpSwitch.compute(250000/0.9235,0,0,0,false).llc.payroll"))

# ------------------------------------------------------ 3. grid vs reference
cases = []
for status in ("single", "mfj"):
    for profit in (20000, 40000, 60000, 80000, 120000, 180000, 250000, 300000, 400000, 500000):
        for ratio in (0.0, 0.3, 0.45, 0.5, 0.6, 1.0):
            for comp in (1500, 2200, 3000):
                for rate in (0, 5, 9.3):
                    for sstb in (False, True):
                        cases.append([status, profit, round(profit * ratio), comp, rate, sstb])

ctx.eval("var CASES = " + json.dumps(cases) + ";")
out = json.loads(ctx.eval("""
(function(){
  var res = [];
  for (var i = 0; i < CASES.length; i++){
    var c = CASES[i];
    SCorpSwitch.setFiling(c[0]);
    var r = SCorpSwitch.compute(c[1], c[2], c[3], c[4], c[5]);
    res.push([r.llc.payroll, r.llc.fed, r.llc.state, r.llc.qbi, r.llc.total,
              r.scorp.payroll, r.scorp.fed, r.scorp.state, r.scorp.qbi, r.scorp.total,
              r.savings, r.distribution, r.employerFica]);
  }
  return JSON.stringify(res);
})()
"""))

worst = 0.0
bad = 0
for case, got in zip(cases, out):
    status, profit, salary, comp, rate, sstb = case
    exp = reference.compute(profit, salary, comp, rate, sstb, status)
    want = [exp["llc"]["payroll"], exp["llc"]["fed"], exp["llc"]["state"], exp["llc"]["qbi"], exp["llc"]["total"],
            exp["scorp"]["payroll"], exp["scorp"]["fed"], exp["scorp"]["state"], exp["scorp"]["qbi"], exp["scorp"]["total"],
            exp["savings"], exp["distribution"], exp["employerFica"]]
    for a, b in zip(got, want):
        d = abs(a - b)
        if d > worst:
            worst = d
        if d > 0.02:
            bad += 1
            if bad <= 5:
                failures.append(f"grid mismatch {case}: js={a:.2f} ref={b:.2f}")
check(f"grid {len(cases)} cases within $0.02 (worst {worst:.4f})", bad == 0, f"{bad} values off")

# ------------------------------------------------------- 4. break-even sanity
ctx.eval("SCorpSwitch.setFiling('single');")
for ratio, comp, rate, sstb in ((0.45, 2200, 5, False), (0.45, 3000, 0, False), (0.5, 1500, 9.3, True)):
    be = js(f"SCorpSwitch.breakEven({ratio},{comp},{rate},{'true' if sstb else 'false'})")
    if be is None:
        check(f"break-even exists ({ratio}, {comp}, {rate}, sstb={sstb})", False)
        continue
    s = reference.compute(be, ratio * be, comp, rate, sstb, "single")["savings"]
    below = reference.compute(be - 50, ratio * (be - 50), comp, rate, sstb, "single")["savings"]
    check(f"break-even {be:,.0f} straddles zero at ratio {ratio}", abs(s) < 250 and below <= 0,
          f"savings={s:.2f} below={below:.2f}")

# ------------------------------------------------------------ 5. curve shape
# The saving is not monotone: bracket edges and the point where the LLC's profit
# passes the Social Security cap both bend it. Check the curve the page draws
# against the reference at every sample point instead.
curve_bad = 0
for i in range(0, 47):
    p = 20000 + (400000 - 20000) * i / 46.0
    got = js(f"SCorpSwitch.compute({p}, {0.45*p}, 2200, 5, false).savings")
    want = reference.compute(p, 0.45 * p, 2200, 5, False, "single")["savings"]
    if abs(got - want) > 0.02:
        curve_bad += 1
check("savings curve matches the reference at 47 points", curve_bad == 0, f"{curve_bad} off")
check("saving is positive at $400k", reference.compute(400000, 180000, 2200, 5, False, "single")["savings"] > 10000)

print(f"SCorpSwitch tests: {passes} passed, {len(failures)} failed")
for f in failures:
    print("  x " + f)
sys.exit(1 if failures else 0)
