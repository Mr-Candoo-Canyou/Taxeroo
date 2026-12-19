# Expected results: Example First Light Consulting Ltd. (fictional)

A new corporation's first return: incorporated 2026-04-01, first year-end 2026-12-31 (275 days), Nunavut. Schedule 101 holds the opening balance sheet; the business limit and CCA are prorated for the short year; the new equipment is reaccelerated investment incentive property (RIIP). Sources: [`../SOURCES.md`](../SOURCES.md).

**Schedule 101 (opening balance sheet, RC4088).** Bank 1002 = 100; 1599 = 2599 = **100**; liabilities 3499 = **0**; common shares 3500 = 100, retained earnings 3600 = 0, 3620 = **100**; 3640 = 100.

**GIFI (RC4088).** Revenue 90,000 − operating expenses 45,000 (salaries 40,000, office 3,000, meals 1,000, amortization 1,000) = 45,000; − income taxes 2,500 = **9999 = 42,500**. Balance sheet: 2599 = 48,100, 3499 = 5,500, 3620 = 42,600, 3849 = 42,500 (retained earnings start at nil, so 3660 isn't reported, matching Schedule 101's 3849 of nil). The tax provision of 2,500 is the bookkeeper's estimate; it is added back on Schedule 1, so it doesn't change taxable income.

**Schedule 8** (Reg. 1100(2) and 1100(3), CCA rates). Class 8, opening UCC nil (a new corporation), addition 6,000 available for use 2026-05-01. Acquired after 2024 and available before 2030, so RIIP: factor 1/2 adds 3,000 (column 16) and the half-year rule doesn't apply. 275 days is less than 12 months: CCA = 9,000 × 20% × 275 / 365 = **1,356.1644** (1,356.16); UCC at the end 4,643.84.

**Schedule 1.** A 42,500 + 101 2,500 + 104 1,000 + 121 500 (50% of 1,000) = B 46,500; − 403 1,356.1644 = C **45,143.8356** (45,143.84) → line 300.

**T2.** 311 and 331 nil; 360 = 45,143.84. 275 days is shorter than 51 weeks, so 410 = 500,000 × 275 / 365 = 376,712.33. SBD base = least of 400, 405, 410, 428 = 45,143.84; 430 = 8,577.33. 550 = 17,154.66; 608 = 4,514.38; 638 = 13% × 0 = 0. **700 = 4,062.95** (9% of 45,143.8356).

**Nunavut.** 3% × 45,143.8356 = **1,354.32**; nothing at 12%.

**Summary.** 770 = 5,417.26; no instalments in the first year; **balance owing 5,417.26**.

**Independent check (2026-12-18).** A separate calculation from the inputs alone, without Taxeroo's code or these files, agreed on every figure above to the cent except line 770 and the balance: adding the rounded lines 700 and 760 gives 5,417.27, where 12% of the exact taxable income gives 5,417.26, as here. It also noted that some products round CCA to the dollar (1,356), which would give 5,417.28. Both are rounding conventions for the certified-software cross-check (`docs/research/t2-lines.md`, open item 6).

**Also with a first return:** Schedule 24 (not prepared by Taxeroo yet) and, if they apply, details of shares issued for anything other than cash and the closing balance sheet of a business the corporation took over (T4012, chapter 2).
