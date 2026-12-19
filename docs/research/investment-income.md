# Investment income of a CCPC: first slice, Canadian interest

Research note, written 2026-12-18 (end-of-week session). Investment income is the next post-MVP item in `NIGHTLY.md` (Later: "then investment income (Schedules 3 and 6, Part 1 of Schedule 7 and the refundable taxes)"). Today any interest, dividend, rental or capital gain in the GIFI makes line 400 unsupported (`src/taxeroo/t2/schedule7.py`), and bank interest is common even for a small service company. *(Both slices were built the same night: Canadian interest in `src/taxeroo/t2/schedule7.py` and `part1.py`, and RDTOH with the dividend refund in `rdtoh.py`, with Schedule 3 Part 3 from a third-party copy of T2 SCH 3 E (21).)* This note covers the whole structure and settles what the **first slice** needs: a CCPC whose only income other than active business income is **interest from Canadian sources**.

**How to read this note.** Statements are marked as in [`t2-lines.md`](./t2-lines.md): **(text)** read word for word, **(restated)** where the fetch tool limited quotes from a page it hadn't pre-approved, so the wording is close but not exact, **(inferred)** my reasoning. The forms were read from copies hosted by a tax publisher (CCH), as for Schedules 1, 2, 4 and 7 before: the **T2 return, T2 E (22)**, "(2021 and later tax years)", and **Schedule 7, T2 SCH 7 E (21)**, "(2019 and later tax years)". The CRA lists 2026 editions of both, so their line numbers are to be re-checked (open items). This is research for building software, not tax advice.

## Summary

- **Aggregate investment income (AII)** is Schedule 7, Part 1: "Aggregate investment income is all world source income." For Canadian interest only, line 032 "Total income from property" is the interest, and line 092 (amount E minus line 082) is the same figure; it goes on **T2 line 440** ([Schedule 7 copy][sch7-cch]; [T4012 ch. 6][t4012-ch6]: line 440 is "the amount of aggregate investment income that you determined on line 092 of Schedule 7").
- **The interest leaves line 400.** Schedule 7 Part 6 takes amount W, "Net property income (line 032 minus the total of lines 042, 052 and 082 in Part 1)" (restated), out of net income, so line 400 becomes line 300 minus the interest (not below 0) ([Schedule 7 copy][sch7-cch]). The interest is then taxed at the full rates federally and provincially.
- **Line 604, refundable tax on a CCPC's investment income:** "An additional refundable tax of 10 2/3% (ten and two thirds percent) is levied on the investment income (other than deductible dividends) of a corporation that is a CCPC (Canadian-controlled private corporation) throughout a tax year" ([T4012 ch. 7][t4012-ch7], text). The T2's calculation box: D = line 440, E = line 360, F = the least of lines 400, 405, 410 and 428, G = E − F, and **line 604 = "10 2/3% of whichever is less: amount D or amount G"** ([T2 copy][t2-cch], page 8, restated). It is added in amount I of Part I tax, before the deductions.
- **Line 638:** amount F of the general tax reduction is AII from line 440, so interest gets no general tax reduction ([T2 copy][t2-cch], page 5; already in `t2-lines.md`, section 3, where F is nil for the MVP).
- **Line 450, refundable portion of Part I tax** = the least of E = 30 2/3% × line 440 minus a foreign tax credit adjustment, L = 30 2/3% × (line 360 − the least of lines 400, 405, 410, 428 − foreign tax credit gross-ups), and M = line 700 − line 780 ([T2 copy][t2-cch], page 6, restated). It is added to the **non-eligible refundable dividend tax on hand (NERDTOH)**, line 545 ([T4012 ch. 6][t4012-ch6]: "For years starting after 2018, enter the amount from line 450 at amount H in the "Refundable dividend tax on hand" area on page 7").
- **The net federal rate on a CCPC's interest** is 38% − 10% + 10 2/3% = 38 2/3%, of which 30 2/3% is refundable when taxable dividends are paid **(inferred from the lines above)**. This gives a cross-check like the 9% and 15% net rates used for the MVP.
- **RDTOH and the dividend refund** (lines 520 to 575, amounts AA to JJ, **line 784**) need last year's balances and this year's taxable dividends paid (Schedule 3, Part 3). They are a separate slice: see [section 5](#5-rdtoh-and-the-dividend-refund-second-slice).
- **Provincial tax** follows without new rules: the interest is in taxable income but not in the federal SBD amount or Ontario's small business income, so Nunavut and the Northwest Territories tax it at their higher rates and Ontario at 11.5% with no deduction **(inferred from `t2-lines.md` section 6 and `ontario.md`)**.

## 1. Schedule 7, Part 1: aggregate investment income

From the [Schedule 7 copy][sch7-cch] (restated, line numbers as printed):

| Line or amount | What it is |
|---|---|
| 002 | Eligible portion of taxable capital gains for the year |
| 012 | Eligible portion of allowable capital losses for the year (including allowable business investment losses) |
| 022 | Net capital losses of previous years claimed on line 332 of the T2 |
| A, B | A = 012 + 022; B = 002 − A, not below 0 |
| 032 | Total income from property (including income from a specified investment business carried on in Canada, other than income from a source outside Canada) |
| 042, 052, 062, 072 | Exempt income; AgriInvest Fund No. 2 amounts included in income; taxable dividends deductible (Schedule 3 column F, less related expenses); business income from a trust that is property income under paragraph 108(5)(a) |
| C, D, E | C = 042 + 052 + 062 + 072; D = 032 − C; E = B + D |
| 082 | Total losses from property |
| **092** | "Amount E minus line 082 (if negative, enter "0") (enter on line 440 of the T2 return)" |

[T4012 ch. 6][t4012-ch6] describes the same add and deduct items (text: "total losses for the year from property (including losses from a specified investment business carried on in Canada other than losses from a source outside Canada)"), and adds that capital gains and losses count only for the time the property was held by a CCPC or certain other corporations.

**Canadian interest only (inferred):** lines 002 to 022 and 042 to 082 are nil, so line 032 = line 092 = the interest = line 440. Line 032 is income from property for tax purposes, net of related expenses (Part 6's note 10 says "Net of related expenses"); the first slice assumes there are none (for example no interest paid on money borrowed to invest), and asks.

**Part 3, foreign investment income** (lines 001 to 079, "all income from only sources outside of Canada"), goes on line 445. Nil for Canadian interest.

**Part 2, adjusted aggregate investment income (AAII)** (lines 705 to 745; [T4012 ch. 6][t4012-ch6]: "is used to calculate the small business deduction for tax years starting after 2018"): line 715 "Total income from property", less 720 to 735 and 740, plus 741, gives **line 745**. For Canadian interest only, line 745 = the interest **(inferred)**. This year's line 745 is what next year's return uses on line 417 for the passive income business limit reduction ("between $50,000 and $150,000"; `t2-lines.md` section 3). Taxeroo asks that as a status answer about last year (`investment_income_over_50000_last_year`), so showing this year's line 745 on the worksheet helps the user answer it next year.

## 2. Schedule 7, Part 6: line 400

Amounts S to Y ([Schedule 7 copy][sch7-cch], restated): S net income from line 300; T allowable business investment losses; U = S + T; line 500 foreign business income; V taxable capital gains; **W "Net property income (line 032 minus the total of lines 042, 052 and 082 in Part 1)"**; line 520 personal services business and other income; X = 500 + V + W + 520; Y = U − X; and, after the partnership and specified corporate income amounts, DD on line 400, not below 0 (`t2-lines.md` section 3).

For Canadian interest only: **line 400 = max(line 300 − interest, 0)** (inferred from the above). A business loss larger than the interest gives line 400 = 0 and line 440 = the interest.

## 3. Part I tax: lines 604, 638 and 700

- **Line 604** ([T2 copy][t2-cch], page 8, restated): "Calculation for the refundable tax on the Canadian-controlled private corporation's (CCPC) investment income (if it was a CCPC throughout the tax year)": D "Aggregate investment income from line 440 on page 6"; E "Taxable income from line 360 on page 3"; F "Amount from line 400, 405, 410, or 428 on page 4, whichever is the least"; G "Net amount (amount E minus amount F)"; **604 (amount H) "Refundable tax on CCPC's investment income – 10 2/3% of whichever is less: amount D or amount G."** Amount I adds amounts A (line 550), B, C (line 602) and H. The guide: "A CCPC (Canadian-controlled private corporation) with investment income has to calculate this additional tax on page 8 and enter the amount on line 604." and, for tax years starting after April 6, 2022, also "a substantive CCPC" ([T4012 ch. 7][t4012-ch7], text; Income Tax Act s. 123.3). Taxeroo's profile is a CCPC throughout the year, so the substantive-CCPC rule adds nothing.
- **Line 638:** amount F is "aggregate investment income (line 440)" (`t2-lines.md`, section 3), so H = line 360 − (the SBD amount + line 440), not below 0.
- **Line 700** = amount I − amount K = 550 + 604 − 608 − 430 − 638 for the profile **(inferred, extending the stated MVP formula)**.

**Net rates (inferred):** on interest within taxable income, 38% − 10% (abatement) + 10 2/3% = **38 2/3%**, with no SBD and no general tax reduction; active business income stays at 9% and 15%.

## 4. Line 450: refundable portion of Part I tax

From the [T2 copy][t2-cch], page 6 (restated): A "Aggregate investment income from Schedule 7" (line 440) × 30 2/3%; B the foreign non-business income tax credit (line 632); C foreign investment income (line 445) × 8%; D = B − C, not below 0; E = A − D, not below 0; F taxable income (line 360); G the least of lines 400, 405, 410 and 428; H line 632 × 75/29; I line 636 × 4; J = G + H + I; K = F − J; L = K × 30 2/3%; M "Part I tax payable minus investment tax credit refund (line 700 minus line 780 from page 9)"; **line 450 (N) "Refundable portion of Part I tax – Amount E, L, or M, whichever is the least."**

With no foreign income and no investment tax credit refund: **line 450 = least of 30 2/3% × line 440, 30 2/3% × (line 360 − SBD amount), and line 700** (inferred). The guide adds only that it applies to corporations that were CCPCs "throughout the tax year" and goes to NERDTOH ([T4012 ch. 6][t4012-ch6]).

## 5. RDTOH and the dividend refund (second slice)

From the [T2 copy][t2-cch], page 7 (restated):

- **NERDTOH, line 545** = B (line 535, last year's line 545, not below 0) + H (line 450) + M (line 540, amalgamation or wind-up) + P (Part IV tax allocated to NERDTOH, net of losses) − N (line 575, "NERDTOH dividend refund for the previous tax year"), not below 0.
- **ERDTOH, line 530** = A (line 520, last year's line 530) + F (line 525) + Q (Part IV tax allocated to ERDTOH) − G (line 570, "ERDTOH dividend refund for the previous tax year"), not below 0.
- **Dividend refund (line 784)**: AA = 38 1/3% of eligible dividends paid (Schedule 3, amount 3A); CC = the lesser of AA and line 530; DD = 38 1/3% of non-eligible taxable dividends paid (amount 3B); FF = the lesser of DD and line 545; II = the lesser of DD − EE and BB − CC (each not below 0); **JJ = CC + FF + II**, "Enter amount JJ on line 784 on page 9." The guide: "You have to complete parts 3 and 4 (if they apply) of Schedule 3 to claim a dividend refund" ([T4012 ch. 6][t4012-ch6]).

Schedule 3, Part 3 ([copy hosted by CCH, third-party][sch3-cch], T2 SCH 3 E (21); the CRA's [form page][sch3-page], modified 2026-11-17, lists a 2026 edition): line 460 "Total taxable dividends paid in the tax year that qualify for a dividend refund (total of column O plus line 450)", line 465 "Total eligible dividends paid in the tax year (total of column P plus line 455)", line 470 "Total non-eligible taxable dividends paid in the tax year (line 460 minus line 465)", amount 3A "Line 465 multiplied by 38 1/3%" and 3B "Line 470 multiplied by 38 1/3%" (restated); Part 4 lists the dividends that don't qualify (lines 510 to 540: capital dividends, capital gains dividends, shares described in subsection 129(1.2), a bankrupt controlling corporation).

So the second slice needs, as inputs, last year's lines 530 and 545 and dividend refunds (570, 575), and this year's taxable dividends paid split into eligible and non-eligible (Schedule 3, Part 3). It changes the balance owing (line 784 is a credit on page 9). **Until it is built, Taxeroo doesn't calculate line 784**; a corporation with RDTOH that paid taxable dividends must claim the refund in certified software. This was already true of the MVP profile, which could carry RDTOH from earlier years; the worksheet should say so whenever the books show dividends declared (GIFI 3700).

## 6. Which GIFI items are Canadian interest

From Taxeroo's GIFI table (RC4088 Rev. 23): **8092** "Interest from Canadian bonds and debentures", **8093** "Interest from Canadian mortgage loans", **8094** "Interest from other Canadian sources" (bank interest belongs here). Not in the first slice: **8090** "Investment revenue" (generic, may hold dividends), **8091** "Interest from foreign sources" (Part 3 and foreign tax credits), **8095 to 8103** (dividends: Schedule 3, Part IV tax, deductions under s. 112), rentals (8140 to 8142), gains (8210 to 8212) and income from other entities (8232 to 8235).

Interest that pertains to the business itself (for example on overdue trade receivables) can be business income rather than income from property; the first slice treats 8092 to 8094 as income from property and documents that the user should classify such interest elsewhere **(inferred; the Act's definitions in s. 125(7) and 129(4) were not read)**.

## 7. The first slice, as a build task

Inputs: no new section needed beyond what the GIFI shows, except an answer that there are **no expenses related to the interest** (or their amount), since Part 1 wants income net of related expenses. New or changed rules:

- `sch7.line_032` (= `sch7.line_092` = T2 line 440): the GIFI 8092 + 8093 + 8094 total; 8090, 8091 and the other non-active items stay unsupported.
- `t2.line_400`: max(line 300 − amount W, 0), with W = line 032.
- `t2.line_440`, `t2.line_445` (nil), `t2.line_604`, `t2.line_450`; line 638 with amount F = line 440; line 700 with line 604 added.
- `sch7.line_745` (AAII) on the worksheet for next year's line 417.
- A worksheet warning when GIFI 3700 is non-zero (dividends declared): the dividend refund isn't calculated.

Hand-worked test (calendar 2026, Nunavut): the `nunavut-services` example plus 10,000 of bank interest. Line 300 = 87,440; line 400 = 77,440; line 360 = 87,440; SBD amount 77,440; line 440 = 10,000; **line 604 = 10 2/3% × min(10,000, 87,440 − 77,440) = 1,066.67**; 550 = 33,227.20; 608 = 8,744.00; 430 = 14,713.60; 638 = 13% × max(87,440 − 77,440 − 10,000, 0) = 0; **line 700 = 33,227.20 + 1,066.67 − 8,744.00 − 14,713.60 = 10,836.27** (= 9% × 77,440 + 38 2/3% × 10,000 = 6,969.60 + 3,866.67); **line 450 = least of 3,066.67, 3,066.67 and 10,836.27 = 3,066.67**; Nunavut 3% × 77,440 + 12% × 10,000 = 3,523.20.

## 8. Eligible dividends paid: the general rate income pool and Part III.1 tax (added 2026-12-19)

"A Canadian-controlled private corporation (CCPC) or a deposit insurance corporation may pay eligible dividends to the extent of its general rate income pool (GRIP) without incurring Part III.1 (Part 3.1) tax." "The GRIP (general rate income pool) is calculated at the end of the tax year. However, a corporation can pay eligible dividends over the course of the year as long as, at the end of the year, the eligible dividends paid do not exceed its GRIP (general rate income pool)." "Use Schedule 53, General Rate Income Pool (GRIP) Calculation, to determine the GRIP (general rate income pool) and file it with your T2 return." ([CRA, GRIP][cra-grip], modified 2026-09-11)

**Schedule 53, Part 1** ([copy hosted by CCH, third-party][sch53-cch], T2 SCH 53 E (19), "(2019 and later years)"; the CRA's [form page][sch53-page], modified 2023-02-23, lists a 2022 edition, not read), restated: line 100 GRIP at the end of the previous tax year; line 110 taxable income; line 130 the least of lines 400, 405, 410 and 428 ("If your tax year starts after 2018, use line 428"); line 140 "For a CCPC, the lesser of aggregate investment income (line 440 of the T2 return) and taxable income"; line 150 "Income taxable at the general corporate rate (line 110 minus amount A)" (A = 130 + 140), not below 0; line 190 "After-tax income (line 150 multiplied by 0.72 (the general rate factor for the tax year))"; lines 200 and 210 dividends received; lines 220 to 290 becoming a CCPC, amalgamations and wind-ups; C = 100 + 190 + 290 + B; line 300 "Eligible dividends paid in the previous tax year"; line 310 "Excessive eligible dividend designations made in the previous tax year"; D = 300 − 310; line 490 = C − D "(amount can be negative)"; line 560 the adjustment for specified future tax consequences (Part 2, when an earlier year's taxable income was changed by a carryback from this year); **line 590 "GRIP at the end of the tax year (line 490 minus line 560)"**, "Enter this amount on line 160 of Schedule 55". It is filed when "an eligible dividend was paid in the tax year or there was a change in the GRIP balance".

**Schedule 55, Part 1** ([copy hosted by CCH, third-party][sch55-cch], T2 SCH 55 E (19)): "Every corporation resident in Canada that pays a taxable dividend" (other than a capital gains dividend) files it. Line 100 "Total taxable dividends paid in the tax year"; line 150 "Total eligible dividends paid in the tax year"; line 160 "GRIP at the end of the tax year (line 590 of Schedule 53) (if negative, enter "0")"; **A "Excessive eligible dividend designation (line 150 minus line 160)"**; line 180 designations elected under subsection 185.1(2) to be treated as ordinary dividends (the election is due "on or before the day that is 90 days after the day the notice of assessment for Part III.1 tax was sent"); B = A − 180; **line 190 = B × 20%**, "Enter the amount from line 190 on line 710 of the T2 return." The [CRA's Part III.1 page][cra-iii1] (modified 2025-05-26): "The tax is equal to 20% of the excessive eligible dividend designation", plus "an additional 10% tax" on the whole designation when it is part of a tax avoidance scheme.

**Built (2026-12-19, `src/taxeroo/t2/grip.py`):** lines 100 to 590 for a CCPC with nothing received, amalgamated or carried back (those are unsupported), from a new `[schedule53]` input with last year's line 590 and last year's lines 300 and 310 (this year's line 300 is last year's eligible dividends paid); Schedule 55 line 160 and amount A against Schedule 3 line 465; and T2 line 710, which line 770 now adds. The 185.1(2) election and the extra 10% aren't modelled. A worksheet notice asks for `[schedule53]` whenever line 150 is positive, since the GRIP then changes and Schedule 53 is filed.

## Open items

1. The 2026 editions of the T2 and Schedule 7 (the CRA lists both): re-check lines 440, 450, 604 and Part 1's numbering. Added to the CRA-files question in `NIGHTLY.md` (the T2 and Schedule 7 are already there).
2. Income Tax Act s. 123.3 (line 604), 129(4) (definitions of aggregate investment income and the refundable portion) and 125(7): not read (Justice Laws refuses the fetch tool for Act sections).
3. No CRA worked example for line 604 or line 450 was found; T4012 chapters 6 and 7 have none.
4. Whether interest on trade receivables is income from property or business income for Schedule 7 (section 6).

## Sources

Read on 2026-12-18, from cached copies the fetch tool took on 2026-12-18.

| Key | Page | Edition / applies to | Date |
|---|---|---|---|
| t4012-ch6 | [T4012 – Chapter 6: Pages 6 and 7 of the T2 return][t4012-ch6] | 2025 guide; read in full | 2026-05-28 |
| t4012-ch7 | [T4012 – Chapter 7: Page 8 of the T2 return][t4012-ch7] | 2025 guide; line 604 read word for word | 2026-05-28 |
| t2-cch | [T2 return, copy hosted by CCH (third-party)][t2-cch] | T2 E (22), code 2102, 2021 and later tax years; pages 4 to 8 read | — |
| sch7-cch | [T2 Schedule 7, copy hosted by CCH (third-party)][sch7-cch] | T2 SCH 7 E (21), code 1902, 2019 and later tax years; read in full | — |
| sch7-page | [T2SCH7 (form page)][sch7-page] | Current edition 2026; PDF not read | 2026-11-06 |
| sch3-cch | [T2 Schedule 3, copy hosted by CCH (third-party)][sch3-cch] | T2 SCH 3 E (21), code 1903, 2019 and later tax years; read in full | — |
| sch3-page | [T2SCH3 (form page)][sch3-page] | Current edition 2026 (`t2sch3-26e.pdf`); PDF not read | 2026-11-17 |
| cra-grip | [CRA, General rate income pool (GRIP)][cra-grip] | Current | 2026-09-11 |
| cra-iii1 | [CRA, Part III.1 tax][cra-iii1] | Current | 2025-05-26 |
| sch53-cch | [T2 Schedule 53, copy hosted by CCH (third-party)][sch53-cch] | T2 SCH 53 E (19), code 1901, 2019 and later years; read in full | — |
| sch53-page | [T2SCH53 (form page)][sch53-page] | Current edition 2022 (`t2sch53-22e.pdf`); PDF not read | 2023-02-23 |
| sch55-cch | [T2 Schedule 55, copy hosted by CCH (third-party)][sch55-cch] | T2 SCH 55 E (19), code 0606, 2006 and later tax years; read in full | — |
| cloudtax | [CloudTax, T2 Schedule 7 explained (third-party)][cloudtax] | Product help: "Investment income reported on Schedule 125 flows directly into Schedule 7." | — |
| gifi | `data/gifi/rc4088-rev23-items.csv` | RC4088 Rev. 23, Appendix A | 2023-08-24 |

[t4012-ch6]: https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/t4012/t2-corporation-income-tax-guide-chapter-6-pages-6-7-t2-return.html
[t4012-ch7]: https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/t4012/t2-corporation-income-tax-guide-chapter-7-page-8-t2-return.html
[t2-cch]: https://www.cchwebsites.com/content/pdf/tax_forms/ca/en/t2_en.pdf
[sch7-cch]: https://www.cchwebsites.com/content/pdf/tax_forms/ca/en/t2sch7_en.pdf
[sch7-page]: https://www.canada.ca/en/revenue-agency/services/forms-publications/forms/t2sch7.html
[sch3-cch]: https://www.cchwebsites.com/content/pdf/tax_forms/ca/en/t2sch3_en.pdf
[sch3-page]: https://www.canada.ca/en/revenue-agency/services/forms-publications/forms/t2sch3.html
[cra-grip]: https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/corporations/eligible-dividends/general-rate-income-pool-grip.html
[cra-iii1]: https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/corporations/eligible-dividends/part-1-tax.html
[sch53-cch]: https://www.cchwebsites.com/content/pdf/tax_forms/ca/en/t2sch53_en.pdf
[sch53-page]: https://www.canada.ca/en/revenue-agency/services/forms-publications/forms/t2sch53.html
[sch55-cch]: https://www.cchwebsites.com/content/pdf/tax_forms/ca/en/t2sch55_en.pdf
[cloudtax]: https://help.cloudtax.ca/en/articles/13611241-t2-schedule-7-explained-how-aggregate-investment-income-is-calculated-in-cloudtax
