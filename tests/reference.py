#!/usr/bin/env python3
"""Independent reference model for SCorpSwitch, written from the IRS form lines.

Kept deliberately literal so the JavaScript engine can be checked against it:
  Schedule SE lines 2-12   -> self-employment tax
  Form 1040 lines 1-15     -> AGI, standard deduction, taxable income
  Form 8995 / 8995-A       -> section 199A
  Form 8959                -> Additional Medicare Tax
Figures: IRS Rev. Proc. 2025-32 (2026), SSA 2026 fact sheet.
"""

SS_WAGE_BASE = 184500
STD = {"single": 16100, "mfj": 32200}
ADDL_MED = {"single": 200000, "mfj": 250000}
QBI_THRESHOLD = {"single": 201750, "mfj": 403500}
QBI_RANGE_END = {"single": 276750, "mfj": 553500}
QBI_MIN_QBI = 1000
QBI_MIN_DED = 400

BRACKETS = {
    "single": [(12400, .10), (50400, .12), (105700, .22), (201775, .24), (256225, .32), (640600, .35), (float("inf"), .37)],
    "mfj": [(24800, .10), (100800, .12), (211400, .22), (403550, .24), (512450, .32), (768700, .35), (float("inf"), .37)],
}


def federal_tax(taxable, status):
    if taxable <= 0:
        return 0.0
    tax, prev = 0.0, 0.0
    for cap, rate in BRACKETS[status]:
        if taxable > prev:
            tax += (min(taxable, cap) - prev) * rate
        prev = cap
        if taxable <= cap:
            break
    return tax


def qbi_deduction(qbi, ti_before_qbi, w2_wages, is_sstb, status):
    if qbi <= 0 or ti_before_qbi <= 0:
        return 0.0
    twenty = 0.20 * qbi
    thr, end = QBI_THRESHOLD[status], QBI_RANGE_END[status]
    wage_cap = 0.50 * w2_wages                 # no qualified property modelled
    if ti_before_qbi <= thr:
        ded = twenty
    elif ti_before_qbi >= end:
        ded = 0.0 if is_sstb else min(twenty, wage_cap)
    else:
        # Form 8995-A Part III, then §199A(d)(3): an SSTB first takes only the
        # applicable percentage (1 - frac) of QBI and wages, so the phased-in
        # result is scaled by (1 - frac).
        frac = (ti_before_qbi - thr) / (end - thr)
        ded = twenty - max(0.0, twenty - wage_cap) * frac
        if is_sstb:
            ded *= (1 - frac)
    ded = min(ded, 0.20 * ti_before_qbi)
    if ded > 0 and qbi >= QBI_MIN_QBI:          # §199A(i) $400 floor needs $1,000 of QBI
        ded = max(ded, min(QBI_MIN_DED, 0.20 * ti_before_qbi))
    return max(0.0, ded)


def compute(profit, salary, compliance, state_rate_pct, is_sstb, status):
    profit = max(0.0, profit)
    salary = max(0.0, salary)
    compliance = max(0.0, compliance)
    std = STD[status]
    addl = ADDL_MED[status]
    r = state_rate_pct / 100.0

    # --- LLC / sole proprietor: Schedule SE ---
    net_se = profit * 0.9235                    # line 4a
    se_ss = 0.124 * min(net_se, SS_WAGE_BASE)   # line 10 / 11
    se_med = 0.029 * net_se
    se_addl = 0.009 * max(0.0, net_se - addl)   # Form 8959 part II
    se_tax = se_ss + se_med + se_addl
    half_se = 0.5 * (se_ss + se_med)
    llc_qbi_base = max(0.0, profit - half_se)
    llc_ti = max(0.0, profit - half_se - std)
    llc_qbi = qbi_deduction(llc_qbi_base, llc_ti, 0.0, is_sstb, status)
    llc_fed = federal_tax(max(0.0, llc_ti - llc_qbi), status)
    llc_state = r * llc_ti
    llc_total = se_tax + llc_fed + llc_state

    # --- S corporation ---
    er_ss = 0.062 * min(salary, SS_WAGE_BASE)
    er_med = 0.0145 * salary
    employer_fica = er_ss + er_med
    ee_addl = 0.009 * max(0.0, salary - addl)
    payroll_tax = 2 * employer_fica + ee_addl
    pass_through = profit - salary - employer_fica - compliance
    s_ti = max(0.0, profit - employer_fica - compliance - std)
    s_qbi = qbi_deduction(max(0.0, pass_through), s_ti, salary, is_sstb, status)
    s_fed = federal_tax(max(0.0, s_ti - s_qbi), status)
    s_state = r * s_ti
    s_total = payroll_tax + s_fed + s_state + compliance

    return {
        "llc": {"payroll": se_tax, "fed": llc_fed, "state": llc_state, "compliance": 0.0,
                "total": llc_total, "qbi": llc_qbi},
        "scorp": {"payroll": payroll_tax, "fed": s_fed, "state": s_state, "compliance": compliance,
                  "total": s_total, "qbi": s_qbi},
        "savings": llc_total - s_total,
        "distribution": pass_through,
        "employerFica": employer_fica,
    }
