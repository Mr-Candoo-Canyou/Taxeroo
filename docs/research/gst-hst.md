# GST/HST return: research and a proposed first version

Research note, written 2026-12-19 (end-of-week session), for the Later item "GST/HST return". Who must register and file, deadlines and filing methods are already in [`scope.md`](./scope.md), section 5. This note covers what the return calculates, line by line, the rates, the quick method, and a proposed design for Taxeroo, split into build tasks (added to `NIGHTLY.md`).

**How to read this note.** As in [`t2-lines.md`](./t2-lines.md): quotes are (text) unless marked **(restated)** or **(inferred)**. Several pages were read through a fetch tool that limits quotes from pages it hasn't pre-approved to short passages, so some instructions are restated. The [Sources](#sources) table gives each page's date. This is research for building software, not tax advice.

## Summary

- **The return is short and mostly arithmetic.** Regular method: line 101 revenue, 103 tax collected or collectible, 104 and 107 adjustments, 106 input tax credits (ITCs), 109 net tax = (103 + 104) − (106 + 107), then instalments (110) and rebates (111), self-assessed tax (205, 405), and a refund (114) or an amount owing (115) ([Instructions for preparing a GST/HST return][instr]). The value of software is in getting the inputs right: the rate for each supply's province, what goes on line 101, the meal and entertainment ITC adjustment, and the quick method.
- **Rates** (GST 5%; HST 13% in Ontario, 14% in Nova Scotia since April 1, 2025, 15% in New Brunswick, Newfoundland and Labrador and Prince Edward Island) and their history are on one CRA page, which suits dated parameters ([GST/HST calculator (and rates)][rates]).
- **The quick method** (revenue of $400,000 or less, not for accountants, lawyers, bookkeepers and the like) multiplies revenue *including* tax by a remittance rate from two published tables, gives a 1% credit on the first $30,000 of eligible supplies each fiscal year, and allows ITCs only on capital property ([RC4058][rc4058]). Many small service corporations use it.
- **No certification is needed** for NETFILE, My Business Account or TELEFILE ([`scope.md`](./scope.md), section 5), so a worksheet of the line figures is directly usable.
- **Proposed first version:** a separate input file per reporting period, the regular method first, then the quick method, with a worksheet and JSON like the T2's. Tasks in [section 6](#6-proposed-design-and-build-tasks).

## 1. The return, line by line (regular method)

From the [instructions page][instr] (modified 2021-04-27; read in full):

| Line | Instruction |
|---|---|
| 101 | "Enter the total amount of revenue from supplies of property and services, including zero-rated and exempt supplies, and other revenue for the reporting period." Not provincial sales tax, GST, HST, or "Any amounts you reported on a previous return". "Round off the amount to the nearest dollar. Enter "0" if you have no revenue to report." Electronic filers may instead report lines 90 (taxable sales, including zero-rated supplies other than zero-rated exports) and 91 (exempt supplies, zero-rated exports and other) and have line 101 filled from them **(restated)**. |
| 103 | "Enter all GST/HST you were required to collect as well as all amounts of GST/HST collected on your supplies of property and services." |
| 104 | "Complete this line only if you have to make adjustments to increase the amount of your net tax for the reporting period. Enter the total of all adjustments." Examples include recovered bad debts and, for meals: "once a year you have to add 50% (or 20% for long-haul truck drivers) of those credits to your net tax." |
| 105 | "add line 103 and line 104, and enter the result on line 105." (calculated automatically on electronic returns) |
| 106 | "Enter eligible ITCs for the GST/HST paid or payable on the value of property and services you acquired, imported, or brought into a participating province" "to the extent they are for consumption, use, or supply in the course of your commercial activities." |
| 107 | "Complete this line if you have adjustments that decrease the amount of your net tax for the reporting period. Enter the total of all adjustments." (bad debts written off, some rebates paid or credited) |
| 108 | "add line 106 and line 107, and enter the result on line 108." |
| 109 | "subtract line 108 from line 105 and enter the amount on line 109. This is your net tax." If negative, "put a minus sign (–) in the box to the left of the amount." |
| 110 | "Enter the total amount of the quarterly instalments you paid in the year." |
| 111 | "Enter the total amount of the rebate(s) you are claiming." |
| 112 | "Add line 110 and line 111, and enter the result on line 112." (paper only) |
| 113A | "Subtract line 112 from line 109, and enter the result on line 113 A." (paper only) |
| 113B | "Add line 205 and line 405, and enter the result on line 113 B." (paper only) |
| 113C | "Add line 113 A and line 113 B, and enter the result on line 113 C." (paper only) |
| 114 | "If the amount on line 113 C is negative, enter this amount on line 114 to claim your refund." "if an amount of $2 or less is owed to you, the amount will not be refunded." |
| 115 | "If the amount on line 113 C is positive, enter this amount on line 115." |
| 205 | GST/HST due on a purchase of taxable real property or emission allowances that the registrant pays directly, where commercial use will be "more than 50%" **(restated)**. |
| 405 | Other self-assessed GST/HST: "Enter on line 405 the total amount of the GST/HST due on imported property or services", and HST self-assessed on property brought into a participating province **(restated)**. |

**Rounding.** Line 101 is in whole dollars; no other line has a rounding rule. Tax on a sale is rounded to the cent: "If the amount is less than half a cent, you may round down." "If the amount is equal to or more than half a cent, round up." ([RC4022][rc4022]).

**Meals and entertainment.** "When the deduction for income tax purposes is limited to 50% of the cost of meals and entertainment, you can claim 50% of the GST/HST you pay on those expenses as ITCs." Either claim 100% during the year and add back 50% once a year (line 104), or claim 50% each period ([RC4022][rc4022]). Taxeroo's T2 side already asks for meals and entertainment, so the two could share the figure later.

**ITC time limit.** "For most registrants, ITCs must be claimed by the due date of the return for the last reporting period that ends within four years after the end of the reporting period in which the ITCs could have first been claimed." ([RC4022][rc4022])

**Reporting periods.** Assigned by the previous fiscal year's taxable supplies: "$1,500,000 or less" annual (monthly or quarterly optional), "More than $1,500,000 up to $6,000,000" quarterly (monthly optional), "More than $6,000,000" monthly. "When you register for the GST/HST, the CRA generally assigns an annual reporting period." ([RC4022][rc4022]). Due dates are in [`scope.md`](./scope.md), section 5.

## 2. Rates

From the [GST/HST calculator (and rates)][rates] page (modified 2025-04-01): "As of April 1, 2025, the HST rate has decreased to 14% in Nova Scotia." Its history table:

| Province | On or after April 1, 2025 | October 1, 2016 to March 31, 2025 | July 1, 2016 to September 30, 2016 | April 1, 2013 to June 30, 2016 |
|---|---|---|---|---|
| New Brunswick | 15% | 15% | 13% | 13% |
| Newfoundland and Labrador | 15% | 15% | 15% | 13% |
| Nova Scotia | 14% | 15% | 15% | 15% |
| Ontario | 13% | 13% | 13% | 13% |
| Prince Edward Island | 15% | 15% | 14% | 14% |
| Every other province and territory | 5% (GST) | 5% | 5% | 5% |

The rate depends on where the supply is made (place-of-supply rules), not where the registrant is. A first version can ask the user to split taxable sales by rate (5%, 13%, 14%, 15%) and check line 103 against them, rather than apply the place-of-supply rules itself **(inferred)**.

## 3. The quick method

From [RC4058, Quick Method of Accounting for GST/HST][rc4058] (Rev. 25, modified 2025-07-21; read in full):

- **Who:** revenues "are not more than $400,000" (with those of associates) for either four-quarter period within the last five fiscal quarters **(restated)**, a permanent establishment in Canada, and "You have been in business continuously throughout the 365-day period ending immediately before your current reporting period" **(partly restated)**. Not for "persons that provide book keeping, financial consulting, tax consulting or tax return preparation services" or "persons that provide legal, accounting or actuarial services in the course of their professional practice", nor financial institutions, charities, qualifying non-profits and public bodies.
- **Election:** Form GST74 or My Business Account; annual filers "by the first day of your second fiscal quarter", others "by the due date of the return for the reporting period in which you begin using the quick method".
- **Net tax:** "multiply the revenue from your supplies (including the GST/HST) for the reporting period by the quick method remittance rate". Line 101 is that revenue "rounded off to the nearest dollar"; line 103 is line 101 × the rate (plus tax on supplies that aren't eligible); line 106 takes ITCs only for capital property such as "computers and vehicles" (and land), because "The quick method remittance rates already take into account the ITCs for operating expenses and inventory purchases"; line 107 takes "a 1% credit on the first $30,000 of revenue from your eligible supplies (including the GST/HST)" each fiscal year, used up period by period and not carried forward.
- **Rates for service businesses**, by the province of the permanent establishment (column) and the rate on the supply (row):

| Supplies taxed at | PE where GST 5% applies | PE where HST 13% applies | PE where HST 14% applies | PE where HST 15% applies |
|---|---|---|---|---|
| GST 5% | 3.6% | 1.8% | 1.6% | 1.4% |
| HST 13% | 10.5% | 8.8% | 8.6% | 8.4% |
| HST 14% | 11.3% | 9.6% | 9.4% | 9.2% |
| HST 15% | 12.0% | 10.4% | 10.2% | 10.0% |

- **Rates for businesses that buy goods for resale** (goods for resale "at least 40%" of revenue from taxable supplies): GST 5% supplies 1.8% / 0% (and a 2.8% credit) / 0% (3.4%) / 0% (4.0%); HST 13% supplies 8.8% / 4.4% / 3.9% / 3.3%; HST 14% 9.6% / 5.3% / 4.7% / 4.2%; HST 15% 10.4% / 6.1% / 5.6% / 5.0%.
- **Which column:** Alberta, British Columbia, Manitoba, the territories and Saskatchewan column 1; Ontario column 2; Nova Scotia column 3 "On or after April 1, 2025" (column 4 before); New Brunswick, Newfoundland and Labrador and Prince Edward Island column 4. When 90% or more of eligible supplies are in one kind of province, only that rate is used **(restated)**.
- **Worked example** (usable as a test): Al and Bob's Lumber Yard, Hamilton, Ontario, first quarter of 2025, a goods-for-resale business: eligible sales $9,000 in Manitoba and $36,000 in Ontario, line 101 = $45,000; Ontario sales × 4.4% = $1,584 on line 103; the 2.8% credit on the Manitoba sales, $(252), on line 106; the 1% credit on the first $30,000, $(300), on line 107; remittance $1,032.

## 4. What Taxeroo would need from the books

- Revenue by kind (taxable at each rate, zero-rated, exempt) for the period: line 101, and, for the quick method, revenue including tax by rate.
- GST/HST collected or collectible (the books' GST/HST payable account): line 103 under the regular method, checked against taxable sales × rate.
- GST/HST paid on purchases (the books' ITC account), less any for exempt or personal use: line 106; the meal and entertainment portion for the line 104 adjustment.
- Instalments, rebates claimed, and self-assessed amounts.

GIFI doesn't record any of these, so the T2 inputs can't supply them; a period's figures would come from the GST/HST accounts in the books **(inferred)**.

## 5. Out of a first version

Real property sales and purchases (line 205 beyond entering an amount), imports and self-assessment rules (line 405 beyond an amount), place-of-supply rules (the user gives sales by rate), bad debts beyond entered adjustments, the streamlined ITC method, public service bodies' rebates and the special quick method for them, financial institutions, Quebec (QST is administered by Revenu Québec), and electronic filing itself (Taxeroo prepares the figures; NETFILE or My Business Account files them).

## 6. Proposed design and build tasks

**Design (proposed; Will can change it).** A separate input file per reporting period, `gst-hst.toml`, next to the T2's `return.toml` or on its own: the registrant's business number (RT program account), the period's dates, the method (`regular` or `quick`), the province of the permanent establishment, revenue by rate (5%, 13%, 14%, 15%, zero-rated, exempt), tax collected or collectible, ITCs, the meal and entertainment ITCs claimed at 100%, other adjustments, instalments, rebates and self-assessed tax. Rates live in `data/` as dated parameters (`data/ca/gst_rate.toml`, `data/ca-on/hst_rate.toml` and so on), and the quick method's tables as parameters keyed by column and row. The same engine (named, cited rules over dated parameters, with the trace) runs a `gst.` rule set, and the worksheet and JSON follow the T2's. Due dates use the period end and the filing frequency.

Build tasks, in order (added to `NIGHTLY.md`, Up next). *(All three were built the same night (due dates and the assigned period in `gst/prepare.py`): `src/taxeroo/gst/`, `taxeroo gst-hst`, and the quick method in `gst/quick.py` with its tables in `data/gst-quick/`.)*

1. **GST/HST regular method:** the input file and its validation, rate parameters with their dates, rules for lines 101 to 115 (101 in whole dollars), the meal and entertainment adjustment on line 104, the $2 rule noted on line 114, a check of line 103 against taxable sales × rate (a warning, not a recalculation), a worksheet and JSON, and `taxeroo gst-hst DIR`. Tests with hand-worked periods, including a Nova Scotia period that straddles April 1, 2025 (two rates on one return, from the user's split).
2. **GST/HST quick method:** the eligibility checks that can be checked ($400,000, excluded professions as a status answer), both remittance-rate tables as dated parameters, the 1% credit across a fiscal year's periods (needs the earlier periods' eligible revenue as an input), capital ITCs only, and RC4058's lumber yard example as a test.
3. **GST/HST due dates and reporting periods:** the assigned period by revenue, due dates (monthly and quarterly filers one month after the period; most annual filers three months after the year-end; `scope.md`, section 5), and the next-business-day rule shared with the T2.

## Open items

0. The rates table's New Brunswick row (as read) shows 13% until September 30, 2016 and 15% from October 1, 2016, while RC4058's column table puts New Brunswick in the 15% column "On or after July 1, 2016"; the rate files therefore start at October 1, 2016, after both readings agree, with `effective_known = false`.
1. Line 101 on electronic returns (lines 90, 91, 102): whether to produce those too.
2. Whether a corporation with a non-calendar fiscal year and quarterly periods needs anything special for the 1% quick-method credit (it runs by fiscal year).
3. The instructions page is dated 2021-04-27; the [Calculate the net GST/HST][net] page notes that as of May 13, 2024 lines 105 and 108 are no longer fillable on electronic forms and lines 103, 104, 106 and 107 were added there **(restated)**; check the current electronic form when building.

## Sources

Read on 2026-12-18 and 2026-12-19, several from cached copies the fetch tool took on 2026-12-18.

| Key | Page | Edition / applies to | Date |
|---|---|---|---|
| instr | [Instructions for preparing a GST/HST return][instr] | Read in full | 2021-04-27 |
| net | [Calculate the net GST/HST][net] | Read; no date shown in the copy | — |
| rates | [GST/HST calculator (and rates)][rates] | Current and historical rates | 2025-04-01 |
| rc4058 | [RC4058 Quick Method of Accounting for GST/HST][rc4058] | RC4058(E) Rev. 25; read in full | 2025-07-21 |
| rc4022 | [RC4022 General Information for GST/HST Registrants][rc4022] | RC4022(E) Rev. 25; rounding, reporting periods, ITC time limits, meals | 2026-01-07 |

[instr]: https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/gst-hst-businesses/complete-file-instructions.html
[net]: https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/gst-hst-businesses/complete-file-calculate-net-tax.html
[rates]: https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/gst-hst-businesses/charge-collect-which-rate/calculator.html
[rc4058]: https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/rc4058/quick-method-accounting-gst-hst.html
[rc4022]: https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/rc4022/general-information-gst-hst-registrants.html
