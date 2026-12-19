# Expected results: Example Northern Design Ltd. (fictional)

Calendar 2026, Northwest Territories, active business income below the business limit plus 19,700 of interest from Canadian term deposits and bonds (with a 300 investment counsel fee), 20,000 of non-eligible dividends paid, and non-eligible refundable dividend tax on hand brought forward. Sources: [`../SOURCES.md`](../SOURCES.md).

**GIFI (RC4088).** Cash 130,149.75 → 130,150 and bank charges 650.25 → 650; the two roundings cancel, so no adjustment. Revenue 420,000 + interest 18,500 (8094) + 1,200 (8092) = 439,700; expenses 261,650; − income taxes 40,000 → **9999 = 138,050**. Assets 443,150 = liabilities 25,000 + equity 418,150 (shares 100; retained earnings 300,000 + 138,050 − dividends 20,000 = 418,050).

**Schedule 8.** Class 8, no additions: CCA = 20% × 18,000 = **3,600**; closing UCC 14,400.

**Schedule 1** (Sch 1 form). A 138,050 + 101 40,000 + 104 4,000 + 121 half of 3,000 = 1,500 → line 500 45,500, B 183,550; − 403 3,600 = C **179,950** → line 300.

**Schedule 7** (Investment income: Schedule 7 copy, Parts 1, 2 and 6). Line 032 = interest 19,700 − related expenses 300 = **19,400** ("net of related expenses"); line 092 = 19,400 → **line 440**; amount W = 19,400; line 745 = 19,400 (under 50,000, so next year's passive income answer is no). **Line 400 = 179,950 − 19,400 = 160,550.**

**T2, Part I.** No donations or losses: 360 = 405 = 179,950; 410 = 428 = 500,000; SBD amount = least of 400, 405, 410, 428 = 160,550; 430 = 19% × 160,550 = 30,504.50. 550 = 38% × 179,950 = 68,381.00; **604 = 10 2/3% × min(19,400, 179,950 − 160,550) = 2,069.333**; 608 = 17,995.00; 638 = 13% × max(179,950 − 160,550 − 19,400, 0) = 0. **700 = 68,381 + 2,069.333 − 17,995 − 30,504.50 = 21,950.833** (= 9% × 160,550 + 38 2/3% × 19,400 = 14,449.50 + 7,501.333).

**Line 450** (T2 page 6). E = 30 2/3% × 19,400 = 5,949.333; L = 30 2/3% × (179,950 − 160,550) = 5,949.333; M = line 700 = 21,950.833; **line 450 = 5,949.333**.

**Northwest Territories** (Rates; Dual rates). 2% × 160,550 + 11.5% × 19,400 = 3,211.00 + 2,231.00 = **5,442.00** → line 760.

**RDTOH** (T2 page 7). ERDTOH: 520 = 0, 570 = 0 → **530 = 0**. NERDTOH: 535 = 4,500 (last year's line 545), 575 = 1,200 (the refund for last year) → **545 = 4,500 + 5,949.333 − 1,200 = 9,249.333**.

**Dividend refund** (T2 page 7; Schedule 3 Part 3). Line 460 = 20,000, 465 = 0, 470 = 20,000. AA = 0, BB = 0, CC = 0; DD = 38 1/3% × 20,000 = 7,666.667; EE = 9,249.333; FF = 7,666.667; GG = 0; HH = 0; II = 0; **JJ = line 784 = 7,666.667**.

**Summary.** 770 = 21,950.833 + 5,442 = 27,392.833 → 27,392.83; 840 = 30,000; 890 = 7,666.667 + 30,000 = 37,666.667 → 37,666.67; **balance = −10,273.833, a refund of 10,273.83**.

**Rounding.** Adding lines already rounded to the cent gives 27,392.83 − 37,666.67 = a refund of **10,273.84**, one cent more. No other figure changes.

**Independent check (2026-12-19).** A separate reviewer that saw neither Taxeroo's code nor these expected files worked every line with exact fractions, checked T4012 chapter 6, the T2 form copy and the CRA's Northwest Territories page, and agreed to the cent. It also pointed out that this return's input comments had described lines 570 and 575 as "last year's" lines; they are this year's lines holding last year's refunds, and the comments were corrected. Its other notes: the related expenses can be read as reducing line 032 or as line 082 with the same result here; amount A uses the rounded GIFI 9999, and working from the exact books (138,049.75) would give a refund of 10,273.86; and 4,500 must be last year's line 545 before last year's refund, which the input format says.
