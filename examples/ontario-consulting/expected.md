# Expected results: Example Lakeshore Consulting Inc. (fictional)

Calendar 2026, Ontario, taxable income above the $500,000 business limit, a charitable donation and a reaccelerated investment incentive addition. Ontario's small business deduction rate changed on July 1, 2026, so the year has 181 days at 8.3% and 184 at 9.3%. Sources: [`../SOURCES.md`](../SOURCES.md).

**GIFI (RC4088).** Cash 666,099.60 → 666,100 and meals 6,000.40 → 6,000; the two roundings cancel, so no adjustment. Revenue 1,450,000 − expenses 791,000 = 659,000; − income taxes 110,000 = **9999 = 549,000**. Assets 857,100 = liabilities 58,000 + equity 799,100 (shares 100, retained earnings 250,000 + 549,000).

**Schedule 8** (Reg. 1100, RIIP, CCA rates). Class 8: opening UCC 20,000 + furniture 15,000 = 35,000. The furniture was acquired and available for use on 2026-09-15 and meets the incentive conditions, so it is RIIP with factor ½ (available before 2030): enhancement 7,500, no half-year rule. CCA = 20% × (35,000 + 7,500) = **8,500**; closing UCC 26,500.

**Schedule 1** (Sch 1 form). A 549,000 + 101 110,000 + 104 7,000 + 112 donations 5,000 + 121 half of 6,000.40 = 3,000.20 → line 500 125,000.20, B 674,000.20; − 403 8,500 = C **665,500.20** → line 300. (Line 121 uses the meals amount entered, 6,000.40, while amount A deducted the rounded GIFI 6,000, so the net meals deduction is 2,999.80; `docs/input-format.md` defines the adjustment that way.)

**Schedule 2** (T4012 ch. 3, line 311). Limit 2A = 75% × 665,500.20 = 499,125.15; donations 5,000 → line 260 = line 311 = **5,000**. No losses (line 331 = 0). **360 = 660,500.20.**

**T2.** 400 = 665,500.20 (before donations), 405 = 660,500.20, 410 = 428 = 500,000; SBD base 500,000; 430 = 95,000. 550 = 38% × 660,500.20 = 250,990.076; 608 = 66,050.02; 638 = 13% × 160,500.20 = 20,865.026. **700 = 69,075.03** (= 9% × 500,000 + 15% × 160,500.20).

**Ontario** (Ontario: Schedule 500, Taxation Act s. 31(4), S.O. 2026 c. 2).
- Part 1: 1A = line 360 = 660,500.20; 1C = 11.5% × 1A = **75,957.523** (Schedule 5 line 270).
- Part 2: 2A 665,500.20, 2B 660,500.20, 2C 500,000, 2E = 2F = 0, 2G 500,000; 2H = 500,000; domestic factor 2I = 1; 2J 500,000, 2K 660,500.20; **2L = 500,000**.
- Deduction (Schedule 5 line 402): 500,000 × 8.3% × 181/365 + 500,000 × 9.3% × 184/365 = 20,579.452 + 23,441.096 = **44,020.548** (exactly 16,067,500 / 365).
- Line 290 = line 760 = 75,957.523 − 44,020.548 = **31,936.975** → 31,936.98.
- Check by the dual-rate view: 500,000 × (3.2% × 181 + 2.2% × 184) / 365 + 11.5% × 160,500.20 = 13,479.452 + 18,457.523 = 31,936.975.

**Summary.** 770 = 69,075.03 + 31,936.975 = 101,012.005 → **101,012.01**; instalments 95,000; **balance owing 6,012.01**.

**Rounding.** Line 770 is exactly 101,012.0051, half a hundredth of a cent above the rounding point. A product that rounds lines 270 and 402 to the cent before subtracting gets line 290 = 75,957.52 − 44,020.55 = 31,936.97, so line 770 = 101,012.00 and a balance of 6,012.00. Rounding the federal lines doesn't change line 700. Rounding a blended Ontario rate would matter more (8.804% instead of 8.80411% gives a deduction of 44,020.00).

**Independent check (2026-12-18).** A separate reviewer that saw neither Taxeroo's code nor these expected files worked every line from the inputs and the research notes, and checked the 2026 rate change against the amending Act. Every figure agreed to the cent. Its other remarks: the net meals deduction (above); the 3-month balance-due extension can't be decided from the inputs (it depends on last year's taxable income); and the books' tax expense (110,000) is an over-accrual against the return's 101,012.01, which doesn't affect the return.
