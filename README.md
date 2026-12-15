# SCorpSwitch

**Live:** https://looda0608-art.github.io/scorpswitch/

A single-page 2026 calculator that answers one question: does electing S-Corp status
save an owner money compared with staying an LLC taxed as a sole proprietor?

It compares, for the same business profit:

- self-employment tax on 92.35% of profit (12.4% Social Security up to the 2026 wage base
  of $184,500, 2.9% Medicare, 0.9% Additional Medicare above $200,000 / $250,000, half of
  SE tax deductible);
- S-Corp payroll tax on a reasonable salary (employer and employee halves, same wage base,
  Additional Medicare, employer half and compliance cost deductible);
- 2026 federal income tax (IRS Rev. Proc. 2025-32 §4.01 / §4.14);
- the §199A deduction, including the 2026 thresholds ($201,750 / $403,500), the widened
  phase-in range ($75,000 / $150,000), the 50%-of-W-2-wages limit, the SSTB phase-out,
  the $1,000 QBI eligibility floor and the $400 minimum deduction;
- a simplified flat state income tax and $1,500–$3,000 of S-Corp compliance cost.

Outputs: a verdict, break-even profit at the chosen salary ratio, the payroll-tax saving,
the QBI change, a stacked cost chart, a savings-versus-profit curve, a line-by-line table,
and a downloadable copy of the calculator with the inputs baked in.

## Files

| Path | What it is |
|---|---|
| `index.html` | the whole app — markup, styles and engine inline so the download works offline |
| `404.html`, `robots.txt`, `sitemap.xml`, `.nojekyll` | GitHub Pages furniture |
| `tests/reference.py` | independent Python model written from the form lines |
| `tests/run_tests.py` | engine checks: constants, hand-computed form lines, 2,160-case grid, break-even, curve |
| `check_static.py` | head/SEO/JSON-LD/GA4/id/anchor/Pages checks |

## Running the checks

```sh
python3 tests/run_tests.py     # 25 checks, incl. 2,160 grid comparisons
python3 check_static.py        # 45 checks
```

No build step. Push to `main` and GitHub Pages serves the folder.

## Sources

- IRS Rev. Proc. 2025-32 — 2026 rate tables (§4.01), standard deduction (§4.14), QBI (§4.26), QBI minimum (§2.12)
- SSA 2026 COLA fact sheet — $184,500 taxable maximum, 15.3% SE rate, 0.9% Additional Medicare
- 26 U.S.C. §199A, including subsection (i) (P.L. 119-21 §70105)
- Schedule SE, Form 8959, Form 2553 instructions

Estimates for education only — not tax advice.
