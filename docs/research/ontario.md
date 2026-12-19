# Ontario corporate income tax for the MVP profile

Research note, written 2026-12-18 (end-of-week session). It covers what a CCPC with a permanent establishment **only in Ontario**, only active business income and no Ontario credits needs to calculate and report Ontario income tax for a tax year ending in 2026. Built the same night in `src/taxeroo/t2/ontario.py`. Ontario is the third jurisdiction after Nunavut and the Northwest Territories (`NIGHTLY.md`, the "Which jurisdiction next?" question, and [`docs/MVP.md`](../MVP.md), section 2, which already noted the 2026 rate change).

**How to read this note.** Statements are marked as in [`t2-lines.md`](./t2-lines.md): **(text)** read word for word, **(summary)** from the fetch tool's summary of a part it could not quote, **(inferred)** my reasoning. Unmarked statements with a quote are (text). Some sources were read through a fetch tool that limits quotes from pages it hasn't pre-approved to short passages, so a few formulas below are restated rather than quoted; each says so. The [Sources](#sources) table gives each page's date. This is research for building software, not tax advice.

## Summary

- **Ontario's lower rate changed during 2026.** The small business deduction rate rose from 8.3% to **9.3% for days after June 30, 2026**, taking the lower rate from 3.2% to 2.2%. It is enacted: the [Plan to Protect Ontario Act (Budget Measures), 2026][s26002], S.O. 2026, c. 2 ("Assented to April 24, 2026"), Schedule 15, s. 2, in force "on July 1, 2026" (Sched. 15, s. 9(4)). So **every 2026 calendar-year Ontario return straddles a rate change** and the deduction is prorated by days, which the Taxation Act's own formula does ([s. 31(4)][on-ta]) and the CRA requires ("you have to base your calculation on the number of days in the year that each rate is in effect", [CRA Ontario SBD page][cra-on-sbd]).
- **The calculation differs from the territories'.** Ontario doesn't tax income at a "lower" and a "higher" rate. It charges **basic income tax of 11.5% of Ontario taxable income** and then subtracts an **Ontario small business deduction (OSBD)** of the SBD rate times "Ontario small business income" ([Schedule 500][sch500-cch], Parts 1 and 2; [Taxation Act, 2007, ss. 29 and 31][on-ta]). The result is the same as 2.2%/3.2% on the SBD amount and 11.5% on the rest only when the Ontario and federal SBD amounts agree.
- **They can disagree:** Ontario's business limit "is not subject to the federal passive income business limit reduction" ([CRA Ontario SBD page][cra-on-sbd]; [Taxation Act s. 31(1)(b)][on-ta]). In the MVP profile the passive income reduction is nil anyway (a status answer), so the amounts agree there, but Taxeroo builds the Ontario amount from Schedule 500's own lines so that the difference is handled when that profile limit is lifted.
- **Reporting:** for an Ontario-only corporation claiming the OSBD, the tax goes through **Schedule 5**: line 270 (basic income tax) minus line 402 (OSBD) is amount 5A, which with no other Ontario items is line 290, then line 255, then **T2 line 760** ([Schedule 5][sch5-cch]; [T4012 ch. 8][t4012-ch8]). Schedule 500 itself is "a worksheet" that "you do not have to file" ([T4012 ch. 8][t4012-ch8]).
- **Out of the profile:** corporate minimum tax (total assets of $50 million or more **and** total revenue of $100 million or more), the special additional tax on life insurers, and every Ontario credit (the refundable co-operative education credit is the one a small service company is most likely to have). See [section 5](#5-out-of-the-profile).
- **No CRA worked example** for Ontario was found. The tests use hand-worked figures ([section 6](#6-figures-for-tests)).

## 1. Rates and their dates

| Parameter | Value | Effective | Source |
|---|---|---|---|
| Basic rate of tax | 11.5% | Days in the taxation year "after June 30, 2011" | [Taxation Act, 2007, s. 29(2)(c)][on-ta]: "11.5 per cent multiplied by the ratio of the number of days in the taxation year that are after June 30, 2011" to the days in the year (end of the sentence restated). Earlier: 14% before July 1, 2010 (cl. (a)) and 12% from July 1, 2010 to June 30, 2011 (cl. (b)) (summary). Current per [CRA Ontario page][cra-on]: "The Ontario basic income tax rate is 11.5%." |
| Small business deduction rate | 8% | Days after December 31, 2017 and before January 1, 2020 | [s. 31(4)(d)][on-ta] (summary) |
| | 8.3% | Days after December 31, 2019 and before July 1, 2026 | [s. 31(4)(e)][on-ta] (2019, c. 15, Sched. 38, s. 2), as amended by [S.O. 2026, c. 2, Sched. 15, s. 2][s26002]: "8.3 per cent multiplied by the ratio of the number of days in the taxation year" "that are after December 31, 2019 and before July 1, 2026" |
| | 9.3% | Days after June 30, 2026 | New [s. 31(4)(f)][s26002]: "9.3 per cent multiplied by the ratio of the number of days in the taxation year that are after June 30, 2026" (to the days in the year, restated). In force July 1, 2026 (Sched. 15, s. 9(4): "Sections 1 and 2 come into force on July 1, 2026."). [CRA Ontario SBD page][cra-on-sbd] (2026-10-20): "the small business deduction rate (9.3% effective July 1, 2026) for the year, resulting in a lower tax rate of 2.2%. These rates were previously 8.3% and 3.2%." |
| Ontario business limit | $500,000 | No change found | [s. 31(5)][on-ta]: "a corporation's Ontario business limit for a taxation year is $500,000 unless the corporation is associated" (with the rest of the sentence restated); [ontario.ca][on-cit]: "first $500,000 of active business income" |

The lower rate is 11.5% minus the SBD rate: 3.2% and then 2.2% ([CRA Ontario page][cra-on]: "resulting in a lower tax rate of 2.2% effective July 1, 2026. This rate was previously 3.2%."; [ontario.ca][on-cit]: "Effective July 1, 2026, the lower rate of Ontario corporate income tax is reduced from 3.2 per cent to 2.2 per cent."; the [2026 Budget annex][on-budget] announced it, with "The tax rate reduction would be prorated for taxation years straddling July 1, 2026"). The 2025 T2 guide still says 8.3% and 3.2% ([T4012 ch. 8][t4012-ch8]), because it predates the change.

**The e-Laws consolidation that was read is current only from May 16, 2024** (last amendment 2024, c. 12, Sched. 9), so the 2026 wording comes from the amending Act itself, not the consolidation. Nothing in Schedule 15 of the 2026 Act changes s. 29 or s. 31(3) or (5) (Schedule 15 read in full; it amends ss. 19.1, 31(4), 90(4.1), 97.1(4), 103.3, 104.16 and 112(2) and adds s. 151.1).

Since both rates are set by days in the taxation year, a parameter file with one dated value per clause and the engine's proration by days reproduces the statute exactly. Taxeroo's other parameters start in 2025, so only the values from 2011 (basic rate) and 2020 (SBD rate) matter, but the files carry the statute's dates.

## 2. How the tax is calculated

### Schedule 500, Ontario Corporation Tax Calculation

Read from a copy of the CRA form hosted by CCH ([third-party][sch500-cch]): **T2 SCH 500 E (20)**, "(2020 and later tax years)". The CRA's form page lists a **2023 edition** (`t2sch500-23e.pdf`, page details 2023-12-04) as the newest ([form page][sch500]); it couldn't be read (canada.ca PDFs refuse the fetch tool), and no edition reflecting the 2026 rate was found. Quotes from the copy were limited, so the lines below are restated, with the form's own line letters.

**Part 1, Ontario basic income tax**

- 1A, Ontario taxable income: for a corporation with a permanent establishment only in Ontario, "line 360" of the T2 (note 1, restated); otherwise the taxable income allocated to Ontario on Schedule 5.
- 1B, Ontario basic rate of tax for the year: 11.5%.
- 1C, Ontario basic income tax = 1A × 1B. Note 2 (restated): if the corporation has a permanent establishment in more than one jurisdiction, claims an Ontario tax credit or owes Ontario corporate minimum tax or the special additional tax on life insurers, enter 1C on **Schedule 5 line 270**; otherwise on T2 line 760.

This matches the Act: basic income tax is "calculated by multiplying its Ontario taxable income for the year by its basic rate of tax" ([s. 29(1)][on-ta]).

**Part 2, Ontario small business deduction** ("complete if the corporation claimed the federal small business deduction under subsection 125(1)", restated)

| Amount | What it is (restated from the 2020 copy) |
|---|---|
| 2A | T2 line 400 (income eligible for the SBD) |
| 2B | T2 line 405 (taxable income for the SBD) |
| 2C | T2 line 410 (business limit) |
| 2D | T2 line 415 (the taxable capital amount) |
| 2E | Taxable capital reduction. The 2020 copy shows 2C × 2D with a figure of 11,250 beside it, read as 2C × 2D ÷ 11,250 **(inferred)**, which matches the Act's formula for tax years beginning before April 7, 2022, "A × (B/$11,250) × C/E" ([s. 31(5.5)][on-ta]). For tax years beginning on or after April 7, 2022 the Act uses "A × (B/$90,000)" ([s. 31(5.5.1)][on-ta]), as the federal line 415 now does (t2-lines.md, section 3) |
| 2F | T2 line 515: the business limit assigned under subsection 125(3.2). *(Confirmed later on 2026-12-18 from the T2 E (22) copy: page 4's amount J is "Business limit the CCPC assigns under subsection 125(3.2) (from line 515 below)", and line 515 totals the assignments on line 505; `investment-income.md`, sources.)* This matches the Act reduces the Ontario business limit by what the corporation "assigns to another corporation all or any portion of its business limit for a taxation year under subsection 125 (3.2)" ([s. 31(5.6)][on-ta]) and [ontario.ca][on-cit] says the same) |
| 2G | 2C − 2E − 2F |
| 2H | The least of 2A, 2B and 2G ("whichever is the least") |
| 2I | Ontario domestic factor: Ontario taxable income (1A) ÷ taxable income for all provinces and territories |
| 2J | 2H × 2I |
| 2K | Ontario taxable income (1A) |
| 2L | Ontario small business income: the least of 2J and 2K |
| 2M, 2N | 2L × 8% × days before 2020 ÷ days in the year, and 2L × 8.3% × days after 2019 ÷ days in the year (2020 edition; a 2026 form would split at July 1, 2026 with 8.3% and 9.3%, **inferred** from s. 31(4)) |
| 2O | OSBD = 2M + 2N, entered on **Schedule 5 line 402** |

**The Act says the same** ([s. 31][on-ta], restated where not quoted): the deduction is "the amount determined by multiplying its Ontario small business income for the year by its small business deduction rate for the year" (s. 31(2)); Ontario small business income is the lesser of A and B, where A is C × D, C is the least of the amounts under paragraphs 125(1)(a) and (b) of the federal Act and the Ontario business limit, D is the Ontario domestic factor, and B is Ontario taxable income (s. 31(3)); the Ontario domestic factor is Ontario taxable income over taxable income earned in all provinces, with a denominator of $1,000 when taxable income isn't positive (s. 26(2)). The CRA: "Ontario small business income cannot exceed Ontario taxable income." ([CRA Ontario SBD page][cra-on-sbd])

**Passive income:** a corporation qualifies if it deducted the federal SBD, or would have been entitled to under section 125 if its business limit had been determined "without reference to subsection 125 (5.1) of that Act." ([s. 31(1)][on-ta], restated except the quoted words), and "The Ontario small business limit is not subject to the federal passive income business limit reduction." ([CRA Ontario SBD page][cra-on-sbd]). That is why 2G starts from line 410, not line 428: line 428 has the passive income reduction in it (via line 422).

**Taxable capital:** "The Ontario small business deduction is phased out for CCPCs (Canadian-controlled private corporations) (including associated corporations) with taxable capital employed in Canada of more than $10 million in the previous tax year." "It is completely eliminated when the taxable capital is $50 million or more in the previous tax year." ([CRA Ontario SBD page][cra-on-sbd]). In the MVP profile taxable capital is $10 million or less (a status answer), so 2E is nil.

**Short tax years (open):** Schedule 500 takes 2C from T2 line 410, which is prorated by days for a year "shorter than 51 weeks" (t2-lines.md, section 3), so following the form prorates the Ontario limit the same way **(inferred)**. The parts of s. 31 that were read don't mention a short year, and the CRA's Ontario pages don't either; whether another provision prorates the Ontario business limit is an open item.

### For the MVP profile (inferred from the above)

With a permanent establishment only in Ontario, the whole of taxable income is Ontario's (Reg. 402(1), t2-lines.md section 6), so 1A = line 360 and the domestic factor is 1 when taxable income is positive. With no taxable capital reduction and no assignment, 2G = line 410, so

```
ontario_basic_tax = line 360 × 11.5% (prorated by days if it changed)
ontario_sbi       = min(line 400, line 405, line 410, line 360)
osbd              = ontario_sbi × SBD rate (8.3% for days before July 1, 2026, 9.3% after)
ontario_tax       = ontario_basic_tax − osbd
```

## 3. Where it is reported

- **Schedule 5 (Tax Calculation Supplementary – Corporations)**, read from a copy hosted by CCH ([third-party][sch5-cch]): T2 SCH 5 E (21), "(2021 and later tax years)". The CRA lists a 2026 edition (`t2sch5-26e.pdf`, [form page][sch5], modified 2026-05-15), not read. The Ontario section (restated): line 270 "Ontario basic income tax (from Schedule 500)"; line 402 "Ontario small business deduction (from Schedule 500)"; **5A = line 270 minus line 402**; transitional tax debits (276) and the R&D recapture (277) give 5B; 5C = 5A + 5B; non-refundable credits (lines 404 to 415) total 5D; 5E = 5C − 5D (not below 0); line 416 (R&D credit) gives 5F; lines 418 (minimum tax credit) and 420 (food program donation credit) give 5G; lines 278 (corporate minimum tax) and 280 (special additional tax) give 5H; the refundable credits, lines 450 to 472, total 5J; and **line 290** is "Net Ontario tax payable or refundable tax credit" (5G + 5H − 5J; the copy's label says "amount 5I minus amount 5J" and its total line reads "amount 5G plus 5I amount 5H", an evident misprint), "Include this amount on line 255 on page 8." Then: "If the amount on line 255 is positive, enter the net provincial and territorial tax payable on line 760 of the T2 return."
- **Who completes Schedule 5:** the general conditions are more than one jurisdiction, provincial credits or rebates, or taxes other than income tax ([If you have to complete Schedule 5][cra-sch5], modified 2026-10-28; [T4012 ch. 8][t4012-ch8]). Both add: "Corporations with a permanent establishment in Ontario must also complete Part 2 of Schedule 5 if one of the three previous or five following conditions applies. The corporation:" "is claiming the Ontario small business deduction" (with the credit union reduction, additions to basic tax, corporate minimum tax and the special additional tax). So a CCPC claiming the OSBD completes Part 2 of Schedule 5 **(inferred from that wording, which presupposes the schedule; Schedule 500's note 2 points the same way only for credits)**. Either way line 760 holds the same figure; Taxeroo shows lines 270, 402 and 290 on the worksheet and puts line 290 on line 760.
- **T2 line 750:** the province, "ON" in Taxeroo's input (t2-lines.md, section 6).
- **Schedule 500** "is a worksheet and you do not have to file it with your return" ([T4012 ch. 8][t4012-ch8]; the copy of the form says the same).

## 4. Business limit and associated corporations

The Ontario business limit is nil for an associated corporation unless the group files the federal agreement, when it is "$500,000 multiplied by the percentage assigned to that corporation in the agreement" ([s. 31(5.1)][on-ta]). Associated corporations are already out of the MVP profile (line 410 is unsupported for them), so nothing more is needed.

## 5. Out of the profile

- **Corporate minimum tax (Schedule 510):** "A corporation is subject to corporate minimum tax if its total assets are $50 million or more and its total revenue is $100 million or more" (associated groups combined), at "2.7%", payable to the extent it "exceeds the Ontario corporate income tax" ([CRA Ontario corporate minimum tax page][cra-on-cmt], modified 2026-10-28). Schedule 510 is also needed for a minimum tax credit or loss carried forward. Taxeroo refuses the return as unsupported when the GIFI balance sheet and income statement reach both thresholds, and doesn't claim a minimum tax credit (line 418) carried forward from earlier years; the worksheet says so.
- **Special additional tax on life insurance corporations** (line 280, Schedule 512): not a CCPC with only active business income.
- **Ontario credits:** the [CRA Ontario page][cra-on] lists, among others, the co-operative education tax credit (refundable, Schedule 550, line 452), the regional opportunities investment tax credit (line 472; the 2026 Act limits it to expenditures "incurred before January 1, 2027", [Sched. 15, s. 4][s26002]), the research and development credits, the tax credit for manufacturing and processing (line 406, Schedule 502), the innovation tax credit, the media credits and the political contributions credit ("only carry-forward amounts are allowed"). None is claimed in the MVP profile. Unlike the territories', a refundable Ontario credit is plausible for a small service company (hiring co-op students), so the worksheet notes that any Ontario credit has to be claimed in certified software.
- **The Ontario adjusted small business income and credit union reduction** (Schedule 500 Parts 3 and 4): only for the M&P credit or a credit union.

## 6. Figures for tests

No CRA worked example for Ontario was found. Hand-worked cases for a calendar 2026 year (365 days: 181 before July 1, 184 after):

- **SBD rate for 2026:** 8.3% × 181/365 + 9.3% × 184/365 = 32.135/365 ≈ 8.80411%.
- **Taxable income 77,440, all eligible:** basic tax 77,440 × 11.5% = 8,905.60; OSBD 77,440 × 32.135/365 = 6,817.902…; Ontario tax 2,087.697… (2,087.70).
- **Taxable income 600,000, limit 500,000:** basic tax 69,000.00; OSBD 500,000 × 32.135/365 = 44,020.547…; Ontario tax 24,979.452… The equivalent dual-rate view: 500,000 × (3.2% × 181 + 2.2% × 184)/365 + 100,000 × 11.5% = 13,479.45 + 11,500 = 24,979.45, which checks the arithmetic.
- **A year entirely after June 30, 2026** (for example July 1, 2026 to June 30, 2027): SBD rate 9.3%, lower rate 2.2%.

## Open items

1. **Read a current Schedule 500** (2023 edition or later) to confirm line 2E's divisor (90,000) and how a 2026 form splits the rate. (Line 2F's T2 line 515 is now confirmed as the business limit assigned under 125(3.2), from the T2 E (22) copy.) Added to the CRA-files question in `NIGHTLY.md`.
2. **Short tax years:** whether the Taxation Act prorates the Ontario business limit for a year shorter than 51 weeks, or only Schedule 500's use of line 410 does.
3. **Schedule 5, 2026 edition:** re-check the Ontario line numbers (read from the 2021 edition).
4. **Whether Schedule 5 is required** for an Ontario-only CCPC whose only Ontario item is the OSBD (section 3).

## Sources

Read on 2026-12-18, several from cached copies the fetch tool took between 2026-12-01 and 2026-12-18. "Date" is the page's "Date modified" for canada.ca pages.

| Key | Page | Edition / applies to | Date |
|---|---|---|---|
| s26002 | [Plan to Protect Ontario Act (Budget Measures), 2026, S.O. 2026, c. 2 (e-Laws)][s26002] | Schedule 15 (Taxation Act, 2007) read in full; s. 2 amends s. 31(4) | Assented 2026-04-24; s. 2 in force 2026-07-01 |
| on-ta | [Taxation Act, 2007, S.O. 2007, c. 11, Sched. A (e-Laws)][on-ta] | Consolidation from 2024-05-16 (last amendment 2024, c. 12, Sched. 9); ss. 26, 29 and 31 read, partly restated | — |
| cra-on | [CRA, Ontario – Provincial corporation tax][cra-on] | Current | 2026-10-20 |
| cra-on-sbd | [CRA, Ontario small business deduction][cra-on-sbd] | Current | 2026-10-20 |
| cra-on-cmt | [CRA, Ontario corporate minimum tax][cra-on-cmt] | Current | 2026-10-28 |
| on-cit | [Ontario Ministry of Finance, Corporate income tax][on-cit] | Current (no date shown) | — |
| on-budget | [2026 Ontario Budget, Annex: Details of Tax Measures][on-budget] | Budget proposal | Published 2026-03-26 |
| sch500-cch | [T2 Schedule 500 form, copy hosted by CCH (third-party)][sch500-cch] | T2 SCH 500 E (20), 2020 and later tax years (superseded) | — |
| sch500 | [T2SCH500 Ontario Corporation Tax Calculation (form page)][sch500] | Newest edition 2023 (`t2sch500-23e.pdf`); PDF not read | 2023-12-04 (page details) |
| sch5-cch | [T2 Schedule 5 form, copy hosted by CCH (third-party)][sch5-cch] | T2 SCH 5 E (21), code 2101, 2021 and later tax years | — |
| sch5 | [T2SCH5 Tax Calculation Supplementary – Corporations (form page)][sch5] | 2026 edition listed; PDF not read | 2026-05-15 |
| cra-sch5 | [CRA, If you have to complete Schedule 5][cra-sch5] | Current | 2026-10-28 |
| t4012-ch8 | [T4012 – Chapter 8: Page 9 of the T2 return][t4012-ch8] | 2025 guide; Ontario section read word for word up to the credits | 2026-05-28 |

[s26002]: https://www.ontario.ca/laws/statute/s26002
[on-ta]: https://www.ontario.ca/laws/statute/07t11
[cra-on]: https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/corporations/provincial-territorial-corporation-tax/ontario-provincial-corporation-tax.html
[cra-on-sbd]: https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/corporations/provincial-territorial-corporation-tax/ontario-provincial-corporation-tax/ontario-small-business-deduction.html
[cra-on-cmt]: https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/corporations/provincial-territorial-corporation-tax/ontario-provincial-corporation-tax/ontario-corporate-minimum-tax.html
[on-cit]: https://www.ontario.ca/document/corporations-tax/corporate-income-tax
[on-budget]: https://budget.ontario.ca/2026/annex.html
[sch500-cch]: https://www.cchwebsites.com/content/pdf/tax_forms/ca/en/t2sch500_en.pdf
[sch500]: https://www.canada.ca/en/revenue-agency/services/forms-publications/forms/t2sch500.html
[sch5-cch]: https://www.cchwebsites.com/content/pdf/tax_forms/ca/en/t2sch5_en.pdf
[sch5]: https://www.canada.ca/en/revenue-agency/services/forms-publications/forms/t2sch5.html
[cra-sch5]: https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/corporations/provincial-territorial-corporation-tax/you-have-complete-schedule-5.html
[t4012-ch8]: https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/t4012/t2-corporation-income-tax-guide-chapter-8-page-9-t2-return.html
