# T2 line inventory for the MVP profile

Research note, written 2026-12-18. It lists every T2 and schedule line that the MVP profile in [`docs/MVP.md`](../MVP.md#1-the-mvp-profile) uses: a CCPC that is not associated with any other corporation, has a permanent establishment only in **Nunavut**, earns only active business income in Canada, is not on its first return, and claims capital cost allowance. For each line it gives the name, how it is calculated, and where that comes from. It also closes, or narrows, the gaps listed under "Open items" in the MVP proposal.

**How to read this note**

- Every statement links to its source. The [Sources](#sources) table gives each page's edition and date. Line numbers are from the **2025 T2 guide** (T4012(E) Rev. 25, modified 2026-05-28), the latest edition. Tax years ending in 2026 are the target (`NIGHTLY.md`, Known constraints), so the build tasks re-check each line when the 2026 guide is published.
- Pages were read through a fetch tool that sometimes returns a summary of the middle of a long page instead of its text. Each claim is marked:
  - **(text)**: read word for word on the page;
  - **(summary)**: from the tool's summary of a part of the page that could not be read word for word, so it needs checking before code relies on it;
  - **(inferred)**: my reasoning from the sources, not stated by them.
  Unmarked statements with a quote are (text).
- **The CRA's PDF forms and the full-guide PDF could not be read.** canada.ca refuses the fetch tool for PDFs under `/content/dam/` (robots rules), and Justice Laws refuses it for Income Tax Act sections. So the exact layout of Schedule 1, page 5 of the T2, Schedule 5 and Schedule 8 comes only from the guide's descriptions. A question for Will about this is in `NIGHTLY.md`.
- This is research for building software. It is not tax advice.

## Summary

- **General tax reduction (line 638):** "A general tax reduction of 13% is available on qualifying income", and only on "taxable income that is subject to a rate of 38%"; it excludes "income eligible for the small business deduction" ([T4012 ch. 5][t4012-ch5]). For the MVP profile that makes line 638 = 13% × (line 360 − the amount the SBD was calculated on) **(inferred)**. The page 5 calculation itself (amounts A to F) is on the T2 form, which could not be read. See [section 5](#5-part-i-tax-lines-550-to-700).
- **Part I tax (line 700)** is "the basic Part I tax (amount A)" plus five added taxes (amounts B, C, D, E and J), minus "any allowable deductions and credits (amount M)", entered "at amount N, and also on line 700" ([T4012 ch. 7][t4012-ch7]). For the MVP profile: line 700 = line 550 − line 608 − line 430 − line 638 **(inferred)**, which gives the CRA's published net rates of 9% and 15%.
- **Nunavut tax:** a corporation with a permanent establishment in only one province or territory (not Quebec or Alberta) and no territorial credits does not need Schedule 5 and enters the tax on **line 760** ([T4012 ch. 8][t4012-ch8], text). The tax is 3% of the amount the federal SBD was calculated on and 12% of the rest of its taxable income, the method of the CRA's [Dual tax rates, Example 1][dual-ex1]. The whole of its taxable income is deemed earned in Nunavut ([Reg. 402(1)][reg-402]). The 3% rate applies to "a taxation year that includes July 1, 2019, and subsequent taxation years"; it was 4% before ([S.Nu. 2019, c. 20][nu-2019-c20]). No change for 2026 was found. See [section 6](#6-nunavut-territorial-tax).
- **Schedule 1 line numbers:** the guide gives the ranges ("lines 101 to 199" add, "lines 401 to 499" deduct, "lines 101 to 132 and 401 to 418" are the most common) and names lines 295, 296, 396, 203 and 302, but **not** the line numbers of individual common adjustments such as meals and entertainment ([T4012 ch. 3][t4012-ch3]). Those are on the Schedule 1 form, which could not be read. See [section 2](#2-schedule-1-net-income-for-tax-purposes).
- **Summary lines:** line 770 is "total tax payable", the credits run from line 780 to line 840 (instalments on line 840) and total on line 890, and the difference is a refund or a balance owing; neither of those two has a line number in the text read. Amounts of "$2 or less" are neither charged nor refunded ([T4012 ch. 8][t4012-ch8]). See [section 7](#7-summary-lines-after-700).
- **Rounding:** no rule for rounding T2 lines was found in any guide chapter read. GIFI amounts are whole dollars ([RC4088][rc4088]). Taxeroo should keep exact cents in the engine and round only in form maps, as `docs/MVP.md` (section 3) already proposes. See [section 1](#1-return-wide-rules).
- **Schedule 8 short year:** CCA is prorated by "the number of days in the taxation year" over 365 when the year is less than 12 months (Reg. 1100(3), **summary**). This test differs from the business limit's, which applies to years "shorter than 51 weeks" ([T4012 ch. 4][t4012-ch4]). For 2026, property acquired after 2024 is generally **reaccelerated investment incentive property (RIIP)**, with a first-year factor of 1/2 for property available for use before 2030 ([Reg. 1100(2)][reg-1100]). See [section 8](#8-schedule-8-capital-cost-allowance).
- **Worked examples found:** two CRA Schedule 8 examples whose figures check out ([T4012 ch. 3][t4012-ch3], Examples 5 and 6) and the CRA's one-jurisdiction dual-rate example ([Dual tax rates, Example 1][dual-ex1]). None for the SBD, the general tax reduction or line 700. See [section 10](#10-worked-examples-for-tests).

---

## 1. Return-wide rules

### Rounding

- **T2 lines:** no rounding rule was found. The chapters read for lines 400 to 999 (chapters 4, 5, 7 and 8 of [T4012][t4012-ch4]) contain no statement about rounding, cents or whole dollars, except one for British Columbia's foreign tax credit ("round off the prorated rates to the nearest one-thousandth of one percent", [T4012 ch. 8][t4012-ch8]). The "Before you start" chapter was read word for word only in its first part; the tool's summary of the rest reports nothing on entering amounts ([T4012, Before you start][t4012-before], summary).
- **GIFI:** "Report your financial statement amounts in actual dollars. Do **not** report cents" ([RC4088][rc4088], read for the MVP proposal).
- **Small balances:** "if the total amount owing at that time is $2 or less, you will not have to pay that amount", and a refund of that size "will not be refunded" ([T4012 ch. 8][t4012-ch8]).

**For Taxeroo (inferred):** compute every line in exact decimal cents; round to whole dollars only in the GIFI form map (citing RC4088); show T2 lines in dollars and cents until a CRA rule or a certified-software cross-check says otherwise. Record this as an open item rather than a rule.

### Deadlines

- Filing: "File your return within six months of the end of each tax year" ([T4012, Before you start][t4012-before]).
- Balance due: two months after the tax year end, or three months for Part I tax if the corporation was a CCPC throughout the year, claims the SBD for the year or was allowed it for the previous year, and (if not associated) its taxable income for the previous year did not exceed its business limit for that year ([T4012, Before you start][t4012-before], summary of the conditions; "the balance of tax is due three months after the end of the tax year" is text). Line 896 records whether the corporation qualifies for the extra month ("Tick the yes or no box", [T4012 ch. 8][t4012-ch8]).

---

## 2. Schedule 1: net income for tax purposes

### What the guide says

- Starting amount: "Enter net income or loss after income tax and extraordinary items at amount A, page 1 of Schedule 1" ([T4012 ch. 3][t4012-ch3]). The guide does not mention GIFI item 9999. RC4088 names 9999 "Net income/loss after taxes and extraordinary items" ([RC4088][rc4088], as quoted in the MVP proposal), so amount A should equal GIFI 9999 **(inferred, still to confirm on the Schedule 1 form)**.
- "Add the taxable items and the non-allowable expenses listed on lines 101 to 199 and subtract from this the non-taxable items and eligible expenses listed on lines 401 to 499" ([T4012 ch. 3][t4012-ch3]).
- "Additions and deductions identified on lines 101 to 132 and 401 to 418 of Schedule 1 are the most common additions and subtractions" ([T4012 ch. 3][t4012-ch3]).
- Items without their own line go in "columns 605 and 295, and line 296, "Other additions"", and in line 396, "Other deductions", with columns 705 and 395 ([T4012 ch. 3][t4012-ch3]).
- Line 295: "enter the non-deductible amount for non‑compliant short-term rentals" ([T4012 ch. 3][t4012-ch3]). Not in the MVP profile.
- "Only complete lines 203 and 302 if you are converting from an accrual basis to a cash basis" ([T4012 ch. 3][t4012-ch3]). Not in the MVP profile.
- Meals and entertainment: "The deductible portion of expenses you incurred for food, beverages, and entertainment is only 50% of whichever is less" of the amount incurred and a reasonable amount; long-haul truck drivers' food is 80% deductible ([T4012 ch. 3][t4012-ch3], 80% in summary). **No line number is given.**
- Charitable donations are "deducted (afterward) from net income for tax purposes to arrive at taxable income", on line 311 with Schedule 2, not on Schedule 1 ([T4012 ch. 3][t4012-ch3]).
- Schedule 8 results go to Schedule 1: CCA on line **403**, recapture on line **107**, terminal loss on line **404** ([T4012 ch. 3][t4012-ch3], **summary** only). On Schedule 8 itself these are lines 217, 213 and 215 (text, see [section 8](#8-schedule-8-capital-cost-allowance)).
- The result is "the net income or loss for income tax purposes, as you calculated on Schedule 1", entered on line 300 ([T4012 ch. 3][t4012-ch3], summary).

### The Schedule 1 form (added 2026-12-18, later the same day)

The canada.ca PDF can't be fetched, but a copy of the CRA's form hosted by a tax publisher could be: **T2 SCH 1 E (19), code 1901, "2019 and later tax years"** ([copy hosted by CCH, third-party][sch1-cch]). It is not the 2026 edition, so its lines must be checked against the current form when that can be read; the 2025 guide's line 295 for non-compliant short-term rentals (2024 onward) shows the form has changed since. What it gives:

- **Amount A**: "Net income (loss) after taxes and extraordinary items from line 9999 of Schedule 125." This confirms amount A is GIFI 9999.
- **Additions**: 101 Provision for income taxes – current; 102 – deferred; 103 Interest and penalties on taxes; 104 Amortization of tangible assets; 105 natural resource assets; 106 intangible assets; 107 Recapture of capital cost allowance from Schedule 8; 110–132 (losses, donations from Schedule 2, taxable capital gains, political contributions, reserves, 120 Non-deductible club dues and fees, **121 Non-deductible meals and entertainment expenses**, 122 automobile expenses, 128 fines and penalties under section 67.6, partnerships, and so on). Lines 201 to 249 and 296 (other additions) total amount D, entered on line 199. **Line 500** is "Total (lines 101 to 199)", and **amount B** is "Amount A plus line 500".
- **Deductions**: 401 Gain on disposal of assets per financial statements; 402; **403 Capital cost allowance from Schedule 8**; **404 Terminal loss from Schedule 8**; 406–418. Lines 300 to 349 and 396 (other deductions) total amount E, entered on line 499. **Line 510** is "Total (lines 401 to 499)".
- **Amount C**: "Net income (loss) for income tax purposes (amount B minus line 510)". "Enter amount C on line 300 on page 3 of the T2 return."

The Schedule 1 rules (`src/taxeroo/t2/schedule1.py`) use these line numbers and cite this edition. Which GIFI item feeds lines 101, 102, 104 and 106 (9990, 9995, 8670 with 8459, and 8570) is my reading, marked "inferred" in the rules.

### Schedule 1 items the MVP profile needs (inferred)

For an active-business CCPC with CCA, the adjustments that almost always arise are: income tax expense added back, amortization added back, CCA deducted (line 403), recapture added (107) or terminal loss deducted (404), and the non-deductible half of meals and entertainment added. Everything else goes through "other additions" (296) and "other deductions" (396) with the user's explanation, as `docs/MVP.md` (section 2) proposes.

---

## 3. Schedule 7 and the small business deduction (lines 400 to 430)

All from [T4012 ch. 4][t4012-ch4] (text unless marked).

| Line | Name | Calculation | Notes |
|---|---|---|---|
| 400 | Income from active business carried on in Canada | "On line 400, enter the total active business income you calculated on Schedule 7." | Schedule 7 is "to determine" active business income for the SBD, among other amounts (summary). The chapter does not say which Schedule 7 lines feed line 400, nor that a CCPC with only active business income must file Schedule 7. |
| 405 | Taxable income for the SBD | "is usually the amount entered on line 360", reduced for foreign tax credits (lines 632 and 636) and by "any amount that, because of federal law, is exempt from Part I (part 1) tax" | No foreign income in the MVP, so line 405 = line 360. |
| 410 | Business limit | "The maximum allowable business limit for a corporation that is not associated with any other corporation is $500,000." For a tax year "shorter than 51 weeks", prorate it "based on the number of days in the tax year divided by 365" (summary of the sentence, quoted fragment is text). | Associated corporations use Schedule 23 (out of MVP). |
| 422 | Business limit reduction | "the greater of its taxable capital business limit reduction and its passive income business limit reduction for the year" | Taxable capital ≤ $10 million and no investment income in the MVP, so nil. *(2026-12-18: the passive income part uses the previous calendar year's investment income, so it is now a status answer; see below.)* |
| 426 | Reduced business limit | Line 410 minus line 422 (summary) | = line 410 in the MVP. |
| 428 | Business limit after assignment | "Deduct from line 426 the amount you assign and enter the result on line 428." | No assignment in the MVP, so = line 426. |
| 430 | Small business deduction | "Multiply the least of lines 400, 405, 410, and 428 by 19%." "Enter the result on line 430 and at amount L on page 8 of the return." | |

**Schedule 7 (open):** for a CCPC whose only income is active business income, line 400 should equal net income for tax purposes (line 300), or nil when that is a loss **(inferred; the rule uses max(line 300, 0))**, but the Schedule 7 form, which shows how active business income is built, could not be read. The Schedules 1 and 7 task should treat line 400 = line 300 as a checked assumption (the engine flags any input that would break it, such as interest income) until the form is read. *(2026-12-18, later: the form has been read; see the next subsection.)*

### The T2 return and Schedule 7 forms (added 2026-12-18, later the same day)

Read from copies hosted by a tax publisher, like Schedules 1, 2 and 4: the **T2 return, T2 E (22), code 2102, "(2021 and later tax years)"** ([copy hosted by CCH, third-party][t2-cch]), and **Schedule 7, T2 SCH 7 E (21), code 1902, "(2019 and later tax years)"** ([copy hosted by CCH, third-party][sch7-cch]). The CRA lists 2026 editions of both ([Schedule 7 form page][sch7-page], modified 2026-11-06), so these are older editions and their wording is still to be checked. What they settle:

- **Line 400 (Schedule 7, Part 6, "Income eligible for the small business deduction"):** amount S is "Net income for income tax purposes from line 300 of the T2 return"; T adds allowable business investment losses; X takes off foreign business income (line 500), taxable capital gains, net property income and personal services business and other income (line 520); BB takes off partnership income, income under subsection 96(1.1) and clauses 125(1)(a)(i)(B) and (C); CC adds specified corporate income from Part 7; and amount DD, "Income eligible for the small business deduction (amount Y minus amount BB, plus amount CC)", goes on line 400, "if negative, enter "0"". In the MVP profile every amount but S is nil, so line 400 = max(line 300, 0) is now **stated**, not inferred. The T2 copy labels line 400 "Income eligible for the small business deduction from Schedule 7".
- **Who uses Schedule 7:** "Use this schedule if you are a Canadian-controlled private corporation (CCPC) to calculate:" ... "your income from an active business carried on in Canada eligible for the small business deduction". With the guide's "Complete Schedule 7 ... to determine" that amount, a CCPC claiming the SBD completes it (open item 7).
- **Line 405:** "Taxable income from line 360 on page 3, minus 100/28 of the amount on line 632* on page 8, minus 4 times the amount on line 636** on page 8", and minus income exempt from Part I tax.
- **Lines 415 to 428:** amount E (taxable capital reduction) uses line 415, "(total taxable capital employed in Canada for the prior year minus $10,000,000) x 0.225%." for a corporation not associated in this or the previous year (the current year if it was associated only last year; Schedule 23 if associated now). Amount G (passive income reduction) uses line 417: "Enter the total adjusted aggregate investment income of the corporation and all associated corporations" "for each tax year that ended in the preceding calendar year.", less $50,000. Line 422 is "The greater of amount E and amount G"; line 426 "Reduced business limit (amount C minus amount H) (if negative, enter "0")"; line 428 is I minus J, the business limit assigned. The guide (ch. 4) adds that the taxable capital reduction uses "the previous year" and, for tax years starting after April 7, 2022, runs from $10 million to $50 million.
- **Line 638 (page 5):** amount A "Taxable income from line 360 on page 3"; B and C from Schedule 27; D personal services business income (line 432); E "Amount from line 400, 405, 410, or 428 on page 4, whichever is the least"; F aggregate investment income (line 440); G their total; H "Amount A minus amount G (if negative, enter "0")"; I "Amount H multiplied by 13%", which goes on line 638. The rule now follows this, **stated**, with B, C, D and F nil.
- **Line 700 (page 8):** "Part I tax payable – Amount I minus amount K", where K totals lines 608 to 652 and amount J, the small business deduction from line 430. **Stated** for the MVP: 550 − 608 − 430 − 638.
- **Lines 360, 770 to 890:** amount C is "Subtotal (amount A minus amount B) (if negative, enter "0")" and line 360 "Taxable income (amount C plus amount D)". The balance is "Balance (amount A minus amount B)"; "Generally, we do not charge or refund a difference of $2 or less."

**Two gaps in the MVP profile, now closed with status answers.** The profile assumed that "only active business income" this year made amount G nil, but line 417 uses the *previous* calendar year's investment income. And the guide says income from "providing property or services to another private corporation" in which the CCPC, "one of its shareholders" or a non-arm's-length person "holds a direct or indirect interest" is not "eligible for the SBD (small business deduction) unless certain conditions are met" (specified corporate income, ch. 4, line 400). Neither shows in the year's books, so `return.toml` now asks both (`investment_income_over_50000_last_year`, `specified_corporate_income`), and a yes is out of scope.

---

## 4. Taxable income (lines 300 to 360)

From [T4012 ch. 3][t4012-ch3]. The headings are text (from the chapter's table of contents); the body text of lines 300 and 360 is **summary**.

| Line | Name | In the MVP |
|---|---|---|
| 300 | Net income or (loss) for income tax purposes | From Schedule 1. "Show the amount of any loss in brackets." (summary) |
| 311 | Charitable donations | Out of MVP (nil). *(2026-12-18: now from Schedule 2, line 260; see below.)* |
| 313, 314 | Cultural gifts; ecological gifts | Out of MVP (nil) |
| 320 | Taxable dividends deductible under section 112 or 113, or subsection 138(6) | Out of MVP (nil) |
| 325 | Part VI.1 tax deduction | Out of MVP (nil) |
| 331–335 | Losses of previous tax years (non-capital, net capital, restricted farm, farm, limited partnership) | Out of MVP (nil); Schedule 4 is the first post-MVP addition. *(2026-12-18: line 331, non-capital losses, now comes from Schedule 4 line 130; lines 332 to 335 stay nil. See below.)* |
| 340, 350, 352 | Other deductions (credit union allocations, prospector's shares, non-qualified securities) | Out of MVP (nil) |
| 355 | Section 110.5 additions | Out of MVP (nil) |
| 360 | Taxable income | "subtract all the deductions you entered on lines 311 to 352 … from the net income for income tax purposes on line 300", add line 355; "If the result is a loss, enter "0" on line 360." (summary) |

In the MVP profile, line 360 = max(line 300, 0) **(inferred)**. A loss year leaves a non-capital loss for Schedule 4, which is out of scope; the engine should still report it so the user knows a carryforward exists.

### Schedule 2, Parts 1 and 2 (added 2026-12-18, later the same day)

Read from a copy hosted by a tax publisher: **T2 SCH 2 E (20), code 2001, "Charitable Donations and Gifts (2020 and later tax years)"** ([copy hosted by CCH, third-party][sch2-cch]). The CRA's [form page][sch2-page] (modified 2023-11-27) lists a 2023 edition as current, so this copy is one edition behind and its lines are to be checked against the 2023 form. What Taxeroo uses:

- Part 1: amount 1A, "Charitable donations at the end of the previous tax year"; line 239, "Charitable donations expired after five tax years"; line 240 (1A minus 239); line 250, transfers on amalgamation or wind-up (nil); line 210, "Total charitable donations made in the current year", with the note "(include this amount on line 112 of Schedule 1, Net Income (Loss) for Income Tax Purposes)"; line 255, "Adjustment for an acquisition of control" (nil); amount 1D, "Total charitable donations available (amount 1C minus line 255)"; line 260, "Amount applied in the current year against taxable income (cannot be more than amount 2H in Part 2)", "(enter this amount on line 311 of the T2 return)"; line 280, the closing balance (1D minus 260).
- Part 2: amount 2A, "Net income for tax purposes Note 1 multiplied by 75%"; lines 225 to 235 and amounts 2B to 2F add 25% of taxable capital gains and recapture from gifts of property (nil: the MVP doesn't handle gifts of property); amount 2H, "Maximum allowable deduction for charitable donations (enter amount 1D from Part 1, amount 2G, or net income for tax purposes, whichever is the least)".
- The [Schedule 1 copy][sch1-cch] confirms line 112 is "Charitable donations and gifts from Schedule 2".

The guide's line 311 section ([T4012, ch. 3][t4012-ch3]) gives the same 75% limit ("equal to 75% of its net income (line 300)"), the order ("Charitable donations are deducted in the order they were made (first-in, first-out rule)"), the loss rule ("If you are reporting nil net income or a loss for the year, you cannot claim donations to create or increase a loss") and the carry-forward ("you can carry forward unused charitable donations and claim them in any of the five following tax years"). The 75% is in `data/ca/charitable_donation_limit_rate.toml`.

**Inferred:** expiry counted by year-end dates (as for losses); and, when both are claimed at the maximum, donations before non-capital losses. The guide doesn't order lines 311 to 352 ("You can deduct losses in any order" is about losses); Taxeroo claims donations first because they expire sooner, and the user can enter amounts instead.

### Schedule 4, Part 1 (added 2026-12-18, later the same day)

Read from a copy of the CRA form hosted by a tax publisher: **T2 SCH 4 E (21), code 2101, "Corporation Loss Continuity and Application (2021 and later tax years)"** ([copy hosted by CCH, third-party][sch4-cch]). Like the Schedule 1 copy, it is not necessarily the newest edition. What Taxeroo uses from Part 1, non-capital losses:

- Amount 1A, "Net income (loss) for income tax purposes"; amounts 1B to 1F, 1I and 1K are nil in the MVP profile, so 1L is line 300 and "If amount 1L is negative, enter it on line 110 as a positive."
- Amount 1M, "Non-capital loss at the end of the previous tax year"; line 100, "Non-capital loss expired" (note 1: "A non-capital loss expires after 20 tax years"); line 102, amount 1M minus line 100.
- Line 130, "Non-capital losses of previous tax years applied in the current tax year (enter on line 331 of the T2 return)"; line 180, the closing balance to carry forward.
- From the introduction: "A corporation can choose whether or not to deduct an available loss from income in a tax year", and "for each type of loss, deduct the oldest loss first."
- Amount 1Q, "Non-capital losses before any request for a carryback"; lines 901, 902 and 903, carrybacks to the "First", "Second" and "Third previous tax year to reduce taxable income" (911 to 913 do the same for Part IV tax); amount 1R, "Total of requests to carry back non-capital losses (total of lines 901 to 913)"; line 180 = 1Q minus 1R.

The guide's Schedule 4 section adds the carry periods: "The current-year non-capital loss can reduce any kind of income or taxable dividends subject to Part IV (part 4) tax for the 20 following tax years and for the 3 previous tax years." Under "Losses carryback": "Use Schedule 4 to request the carryback of any losses to prior years." Under "Applying losses": "for each type of loss, make sure to deduct the oldest available loss first." ([T4012, ch. 3][t4012-ch3], page modified 2026-05-28.) The CRA's [reassessment page][t2-reassess] (modified 2026-09-11) says the schedule can go "with the return on which you report the loss", or separately to the tax centre.

Line 360 is now max(line 300 − line 311 − line 331, 0) **(inferred: the other deductions are nil in the MVP profile)**. Counting the 20 tax years by year-end dates is **inferred** and assumes 12-month years in between. Limiting the carrybacks to this year's loss (line 110) is **inferred** from the guide's wording. Lines 105, 135, 140, 150 and 911 to 913, and Parts 2 to 6 other than the year-of-origin balances, aren't supported yet.

---

## 5. Part I tax (lines 550 to 700)

From [T4012 ch. 7][t4012-ch7] (read in full, text) and [T4012 ch. 5][t4012-ch5] (read in full, text).

| Line | Name | Calculation | In the MVP |
|---|---|---|---|
| 550 | Base amount of Part I tax | "calculate 38% of the taxable income from line 360 of page 3" | 38% × line 360 |
| 560 | Personal services business income tax | "5% of the corporation's taxable income for the year from a personal services business" | Nil (out of scope) |
| 565, 580, 602 | Banks and life insurers; labour requirements; recapture of ITC | — | Nil |
| 604 | Refundable tax on CCPC investment income | 10 2/3% of investment income | Nil (no investment income) |
| 608 | Federal tax abatement | "The federal tax abatement is equal to 10% of taxable income earned in the year in a Canadian province or territory." "Income earned outside Canada is not eligible". | 10% × line 360: the whole of the taxable income is deemed earned in Nunavut ([Reg. 402(1)][reg-402]; see section 6) |
| 616 | Manufacturing and processing profits deduction | 13% of qualifying income | Nil (out of scope) |
| 620, 632, 636 | Investment corporation deduction; foreign tax credits | — | Nil |
| 638 | General tax reduction for CCPCs | See below | 13% × (line 360 − least of lines 400, 405, 410 and 428) **(inferred; 2026-12-18: confirmed by the T2 form's page 5, see section 3)** |
| 639 | General tax reduction (other corporations) | "Do not complete this area if you are a CCPC" ([T4012 ch. 5][t4012-ch5]) | Not applicable |
| 640, 641, 648, 652 | Logging credit; bank deduction; qualifying environmental trust credit; investment tax credit | — | Nil |
| 700 | Part I tax payable | See below | Line 550 − 608 − 430 − 638 **(inferred; 2026-12-18: confirmed by the T2 form's page 8, see section 3)** |

### Line 638, general tax reduction

What the guide says ([T4012 ch. 5][t4012-ch5], text):

- "A general tax reduction of 13% is available on qualifying income."
- "Corporations benefit from the general tax reduction only on taxable income that is subject to a rate of 38%."
- "The reduction does not apply to income that benefits from preferential corporate tax treatment, such as: income eligible for the small business deduction and Canadian manufacturing and processing profits", income from generating electrical energy or steam for sale, "investment income subject to the refundable tax provisions", and income "from a personal services business".
- "If you are a CCPC … throughout the tax year, complete this area of page 5 to calculate the reduction." "Enter the resulting amount on line 638 on page 8."
- References: subsections 123.4(1) and (2) of the Income Tax Act.

What could not be read: the page 5 calculation itself (amounts A to F), which is on the T2 form, and section 123.4 of the Act ("full rate taxable income", "general rate reduction percentage"), which Justice Laws refused to the fetch tool.

**For the MVP profile (inferred):** every excluded category except SBD income is nil, so the qualifying income is line 360 minus the income eligible for the SBD. The income eligible for the SBD is the amount line 430 multiplies, the least of lines 400, 405, 410 and 428; the CRA uses the same amount as "income eligible for the federal small business deduction" in its dual-rate examples ([Dual tax rates, Example 1][dual-ex1]). The rule should cite both pages and stay marked "formula inferred" until the page 5 calculation is read.

### Line 700, Part I tax payable

"Part I (Part 1) tax payable for the year is: the basic Part I (part 1) tax (amount A) plus the personal services business income tax, the additional tax on banks and life insurers, the total labour requirements addition to tax, the amount of recapture of ITC …, and the refundable tax on the CCPC's … investment income (amounts B, C, D, E, and J) minus any allowable deductions and credits (amount M). Enter this amount at amount N, and also on line 700" ([T4012 ch. 7][t4012-ch7]; quoted in parts, with the CRA's repeated parenthetical expansions left out).

Which lines make up amount M is not listed. It must include the abatement (608), the SBD (430, entered "at amount L on page 8") and the general tax reduction (638), since the guide says each reduces Part I tax **(inferred)**.

### Cross-check

With S = the income eligible for the SBD and R = the rest of taxable income: 38% − 10% − 19% = 9% on S, and 38% − 10% − 13% = 15% on R. The CRA states: "The basic rate of Part I (Part 1) tax is 38% of your taxable income, 28% after the federal tax abatement", "After the general tax reduction, the net tax rate is 15%", and with the SBD "the net tax rate is 9%" ([corporation tax rates][rates]). The inferred formulas for lines 638 and 700 reproduce both net rates, which is the invariant test proposed in `docs/MVP.md` (section 7).

---

## 6. Nunavut territorial tax

### Rates and their dates

| Parameter | Value | Effective | Source |
|---|---|---|---|
| Lower rate (income eligible for the federal SBD) | 3% | Taxation years that include July 1, 2019, and later. A year that includes both June 30 and July 1, 2019 is split into two notional years, with taxable income apportioned by days (section 5 of the amending Act, summary) | [S.Nu. 2019, c. 20][nu-2019-c20], s. 3(1)(b) ("replacing "4%" wherever it appears with "3%"") and s. 6(2); current per [CRA rates][rates] (2026-10-21) and [CRA Nunavut page][nu-cra] (2026-10-28) |
| Lower rate, earlier | 4% | Until the 2019 change | [S.Nu. 2019, c. 20][nu-2019-c20]; [EY, 2019, third-party][ey-nu-2019] (4.0% in its 2019 table) |
| Higher rate (all other income) | 12% | No start date found; 12% in 2019 and now | [CRA rates][rates]; [CRA Nunavut page][nu-cra]; [EY, 2019, third-party][ey-nu-2019] |
| Business limit | $500,000 | No change found | [CRA rates][rates]; [EY, 2019, third-party][ey-nu-2019] ("No changes are proposed to the corporate tax rates or the $500,000 small-business limit") |

The amending Act changes subsection 4(2.11) of Nunavut's Income Tax Act and repeals 4(2.2); the consolidated Act itself was not read, so the section that sets the 12% rate is not cited yet. TaxTips reports no corporate tax changes in Nunavut's 2024-25, 2025-26 and 2026-27 budgets, and an "Act to Amend the Income Tax Act" (Bill 4) assented to on June 11, 2026, whose content it does not describe ([TaxTips, third-party][taxtips-nu]). The CRA's table, modified after that date, still shows 3% and 12% ([CRA rates][rates]).

For a tax year ending in 2026 neither rate changes during the year, so no proration is needed. The parameter files should still carry the 2019 change, so the engine's proration by days is exercised by real data (with the straddle rule of the 2019 Act noted).

### How it is calculated

- "The lower rate applies to the income eligible for the federal small business deduction." "The higher rate applies to all other income." ([Dual tax rates][dual]; same wording on [CRA rates][rates]).
- The CRA's one-jurisdiction example uses "least of lines 400, 405, 410, and 428 in the federal small business deduction calculation" as the amount taxed at the lower rate, and taxable income minus that amount as the amount taxed at the higher rate ([Dual tax rates, Example 1][dual-ex1]; figures in [section 10](#10-worked-examples-for-tests)).
- Where the corporation has a permanent establishment in one province and none outside it, its whole taxable income for the year is deemed earned in that province ([Reg. 402(1)][reg-402], paraphrased from the version in force 2011-10-12 to 2026-06-14; the opening words are text: "Where, in a taxation year, a corporation had a permanent establishment in a particular province and had no permanent"). Whether "province" there includes Nunavut, and the current version of s. 402, are open items; the CRA's own Nunavut pages treat Nunavut the same way as the provinces ([dual-tax-rates example 2][dual-ex2] allocates income between Newfoundland and Labrador and Nunavut).

So, for the MVP profile **(inferred, by the CRA's Example 1 method)**:

```
nunavut_tax = 3% × least(line 400, 405, 410, 428)
            + 12% × (line 360 − least(line 400, 405, 410, 428))
```

### Where it is reported

- Line 750: "On line 750, give the name of the province or territory where you earned your income." "Complete this line even if no tax is payable" ([T4012 ch. 8][t4012-ch8]).
- Schedule 5 is required when "there is a permanent establishment of the corporation or its partnerships in more than one province or territory", when "the corporation is claiming provincial or territorial tax credits, or rebates", or when "the corporation has to pay taxes other than income tax" ([T4012 ch. 8][t4012-ch8]).
- Otherwise: "If your provincial or territorial jurisdiction is not Quebec or Alberta, and you do not need to complete Schedule 5," "enter your provincial or territorial tax payable on line 760" ([T4012 ch. 8][t4012-ch8], confirmed word for word on a later reading the same day).
- When Schedule 5 is completed, Nunavut tax goes on its line 260: "On line 260 of Schedule 5, enter the amount of tax calculated" ([T4012 ch. 8][t4012-ch8]; [CRA Nunavut page][nu-cra]). The net from Schedule 5 line 255 goes on line 760 when positive or line 812 when negative ([T4012 ch. 8][t4012-ch8]).
- Schedule 481, Nunavut Corporation Tax Calculation, is a worksheet: "You do not have to file it with your return" ([CRA Nunavut page][nu-cra]). Its newest edition is 2021 ([form page][sch481]).

**For the MVP (inferred):** report Nunavut tax on line 760 and show the Schedule 5 line 260 figure in the worksheet for reference, since certified software may complete Schedule 5 anyway.

### Northwest Territories (added 2026-12-18)

The second jurisdiction, chosen because it has Nunavut's shape. The CRA's [Northwest Territories page][nt-cra] (modified 2024-04-16): "The lower rate of Northwest Territories income tax is 2%. This lower rate applies to taxable income earned in the Northwest Territories that qualifies for the federal small business deduction." "The higher rate of the Northwest Territories income tax is 11.5%." "On line 250 of Schedule 5, Tax Calculation Supplementary – Corporations, enter the amount of tax calculated." Schedule 461 is an optional worksheet. Its credits are a foreign tax credit and a political contribution tax credit, neither of which arises in the MVP profile. The [Corporation tax rates][rates-cra] table (modified 2026-10-21) shows 2%, 11.5% and a $500,000 business limit with no footnote of a change. The start dates and the Northwest Territories Income Tax Act weren't researched, so the data files say `effective_known = false`. The calculation is the same as Nunavut's (`src/taxeroo/t2/territories.py`).

Yukon was considered too: "The lower rate of Yukon income tax is 0%" and "The higher rate of tax is 12%", with a $500,000 Yukon business limit and the tax on Schedule 5 line 245 ([CRA Yukon page][yt-cra], modified 2026-10-28). It was left out for now because its credits (manufacturing and processing profits, research and development, the business carbon price rebate) are common enough that assuming none could overstate tax. *(2026-12-19: added. The [CRA's Yukon carbon rebate page][yt-carbon] (modified 2026-10-28): "The Yukon business carbon price rebate no longer applies to tax years ending after March 31, 2025." The [manufacturing and processing profits tax credit][yt-mp] (modified 2026-07-22) is for "Corporations that have earned taxable income and manufacturing and processing profits in the Yukon", a "non-refundable credit" at "9.5%" (Schedule 440, Schedule 5 line 677). So the remaining credits are as specialized as the provinces', and Yukon is a `Territory` entry: "The lower rate of Yukon income tax is 0%.", "The higher rate of tax is 12%.", "the Yukon business limit of $500,000", Schedule 5 line 245, worksheet Schedule 443.)*

### Other provinces (added 2026-12-19)

The [Corporation tax rates][rates-cra] table (modified 2026-10-21) lists four provinces with the territories' shape and the federal $500,000 business limit: British Columbia "2%" and "12%", Manitoba "nil" and "12%", New Brunswick "2.5%" and "14%", and Newfoundland and Labrador "2.0%" ("Reduced from 2.5%, effective January 1, 2026") and "15%". Each CRA provincial page (all modified 2026-10-28) confirms its rates and Schedule 5 line, and lists a worksheet that isn't filed:

| Province | Rates on the CRA page | Business limit | Schedule 5 line | Worksheet |
|---|---|---|---|---|
| [British Columbia][bc-cra] | "The lower rate of British Columbia income tax is 2%." "The higher rate of British Columbia income tax is 12%. This rate applies to all income not eligible for the lower rate." | "is determined using the British Columbia business limit of $500,000." | "On line 240 of Schedule 5" | Schedule 427 |
| [Manitoba][mb-cra] | "The lower rate of Manitoba income tax is 0%." "The higher rate of Manitoba income tax is 12%." | "The income eligible for the lower rate is determined using the Manitoba business limit of $500,000." | line 230 | Schedule 383 |
| [New Brunswick][nb-cra] | "The lower rate of New Brunswick corporation income tax is 2.5%." "The higher rate of New Brunswick corporation income tax is 14%." | "use the New Brunswick business limit of $500,000." "The New Brunswick business limit is not subject to the federal passive income business limit reduction." | line 225 | Schedule 366 |
| [Newfoundland and Labrador][nl-cra] | Lower rate "2.5%, effective January 1, 2024", 2% from January 1, 2026, "1.5% effective January 1, 2027", "1% effective January 1, 2028"; "The higher rate of income tax is 15%." The lower rate "applies to taxable income earned in Newfoundland and Labrador that qualifies for the federal small business deduction." | Not on the page; $500,000 in the rates table | "On line 200 and/or 205 of Schedule 5" (205 is the offshore area) | Schedule 307 |

The calculation is the territories' (lower rate on the least of lines 400, 405, 410 and 428, higher rate on the rest), and Newfoundland and Labrador's scheduled cuts are dated parameters prorated by days ("If the rate changes during the tax year, you have to base your calculation on the number of days in the year that each rate is in effect", its CRA page). New Brunswick, like Ontario, doesn't apply the passive income reduction; within the MVP profile (a status answer of no) that makes no difference. The provinces' own Acts weren't read, so the unchanged rates carry `effective_known = false` from 2025-01-01.

Credits on the pages, none claimed by Taxeroo: British Columbia lists sixteen, including the training tax credit (apprentices), the small business venture capital credit, and a new manufacturing and processing investment tax credit announced in its 2026 budget; Manitoba sixteen, including the paid work experience tax credit and the manufacturing investment tax credit; New Brunswick three (foreign tax, research and development, small business investor); Newfoundland and Labrador eleven, including the manufacturing and processing investment tax credit. A credit that applies must be claimed in certified software.

**Prince Edward Island, Nova Scotia and Saskatchewan (added later on 2026-12-19)** have business limits above the federal one, so their lower rate reaches income the federal SBD doesn't cover. Each CRA page (modified 2026-10-28) says so: "The income eligible for the lower rate is determined using the $600,000 Prince Edward Island business limit. Before July 1, 2025, the limit was $500,000."; "The income eligible for the lower rate is determined using the $700,000 Nova Scotia business limit. Before April 1, 2025, the limit was $500,000."; "Income eligible for this lower rate is determined using the Saskatchewan business limit of $600,000." Rates: Prince Edward Island 1% and "15% since July 1, 2025. It was previously 16%." (Schedule 5 line 210, Schedule 322); Nova Scotia "1.5% since April 1, 2025. It was previously 2.5%." and 14% (lines 215 and 220, Schedule 346); Saskatchewan 1% and 12% (line 235, Schedule 411). For a change during the year: "If the rate or the business limit changes during the tax year, you have to base your calculation on the number of days in the year that each rate or business limit is in effect." Taxeroo's rule for them **(inferred)**: the lower rate applies to the least of lines 400 and 405 and the province's limit for the year (each limit for its days, then prorated by days ÷ 365 for a year shorter than 51 weeks, as line 410 is); the provinces' Acts and worksheets weren't read, so whether they reduce the limit for taxable capital or passive income is open (both are outside the profile). Credits listed include Nova Scotia's corporate tax reduction for new small businesses and Saskatchewan's manufacturing and processing profits tax reduction; none is claimed.

### Ontario (added 2026-12-18)

Ontario's calculation is different (basic income tax less an Ontario small business deduction, through Schedule 500 and Schedule 5) and has its own note: [`ontario.md`](./ontario.md).

### Nunavut credits (out of the MVP)

- Nunavut political contribution tax credit: non-refundable, for contributions to candidates for the Legislative Assembly; 100% of the first $100 plus 50% of the next $800, so at most $500. "On line 899 of Schedule 5, enter the total amount of qualifying contributions. On line 725, enter the amount of the credit you are claiming." ([T4012 ch. 8][t4012-ch8]). Claiming it would require Schedule 5.
- Nunavut foreign tax credit ([CRA Nunavut page][nu-cra]). No foreign income in the MVP.

---

## 7. Summary lines after 700

From [T4012 ch. 8][t4012-ch8] (text unless marked). Lines that are nil for the MVP profile are grouped.

| Line | Name | Calculation or entry | In the MVP |
|---|---|---|---|
| 700 | Part I tax payable | "enter the amount of Part I (part 1) tax payable that you determined at amount N of page 7" | From section 5 |
| 705, 710, 712, 716, 720, 724, 725, 726, 727, 728 | Parts II.2, III.1, IV, IV.1, VI, VI.1, VI.2, XII.7, XIII.1 and XIV taxes | Each from its own schedule | Nil |
| 750 | Province or territory of permanent establishment | Name of the jurisdiction; "multiple" with Schedule 5 if more than one | "Nunavut" |
| 760 | Net provincial and territorial tax payable | Tax payable directly, or Schedule 5 line 255 if positive | Nunavut tax (section 6) |
| 770 | Total tax payable | Named "total tax payable on line 770"; no line-770 instruction in the text read | Sum of lines 700 to 760 **(inferred)** |
| 780 | Investment tax credit refund | "enter the amount of the investment tax credit refund, including the clean economy ITCs" | Nil |
| 784, 788, 792, 795, 796, 797, 798 | Dividend refund, capital gains refund, environmental trust refund and refundable credits | Each from its own schedule or form | Nil |
| 800 | Tax withheld at source | "enter the total amount of income tax deducted from all your information slips" | Nil unless the user has slips (out of MVP) |
| 801 | Total payments on which tax has been withheld | "enter the total payments on which tax has been withheld" | Nil |
| 808, 812 | Provincial capital gains refund; provincial refundable credits (Schedule 5 line 255 if negative) | — | Nil |
| 840 | Tax instalments paid | "report all instalment payments you made for the tax year"; the CRA uses its own account balance if it differs | User input |
| 890 | Total credits | Named "your total credits (line 890)"; the refund or balance is found by "subtracting all the credits on lines 780 to 840 from the total tax payable on line 770" | Sum of lines 780 to 840 **(inferred)**, so = line 840 in the MVP |
| (none found) | Refund / Balance owing | If line 770 is less than line 890 the difference is a refund, otherwise a balance owing (summary); "$2 or less" is neither paid nor refunded | Line 770 − line 890 |
| 894 | Refund code | "enter "1" or leave this line blank" for a refund, "enter "2"" to transfer it to next year's instalment account | User input |
| 896 | One-month extension of the balance-due date | "Tick the yes or no box." | From the conditions in section 1 |
| 920, 925, 990 | Preparer's EFILE number and RepID; language of correspondence | — | Identification, not calculated |

---

## 8. Schedule 8: capital cost allowance

### Columns

The guide's examples show Schedule 8's columns (text, [T4012 ch. 3][t4012-ch3]):

- Column 2 "Undepreciated capital cost (UCC) at the beginning of the year"
- Column 3 "Cost of acquisitions during the year (new property must be available for use)"
- Column 4: accelerated investment incentive property (AIIP) or pre-2025 property in classes 54 to 56; column 5: reaccelerated investment incentive property (RIIP) or post-2024 property in classes 54 to 56
- Column 6 "Adjustments and transfers (show amounts that will reduce the UCC in brackets)"; columns 7 and 8: assistance received and repaid
- Column 9 "Proceeds of disposition"
- Column 10 "UCC (column 2 plus column 3 plus or minus column 6 minus column 9)"
- Columns 15 and 16: the enhanced first-year allowances for AIIP and RIIP (inferred from Examples 5 to 7; their headings were not read word for word)
- Column 17 "UCC adjustment for property acquired during the year other than AIIP, RIIP, and property included in classes 54 to 56 (0.5 multiplied by the result of column 3 minus column 4 minus column 5 plus column 8 minus column 7 minus column 9) (if negative, enter "0")"
- Column 18 "CCA rate %"; column 19 "Recapture of CCA" (line 213); column 20 "Terminal loss" (line 215)
- Column 21 "CCA (for declining balance method, the result of column 10 plus column 15 plus column 16 minus column 17, multiplied by column 18, or a lower amount)" (line 217)
- Column 22 "UCC at the end of the year (column 10 minus column 21)" (line 220)

### The 2020 form (added 2026-12-18, later the same day)

A third-party copy of the form was read: **T2 SCH 8 E (20), code 2001, "(2020 and later tax years)"** ([copy hosted by CCH, third-party][sch8-cch]). It is two editions out of date: the CRA's [form page][sch8-page] (modified 2026-05-25) lists a 2026 edition, and the 2020 form has 18 columns, from before RIIP, so its column numbers don't match the guide's 22-column examples that Taxeroo follows. Taxeroo's columns are unchanged. Four things in it are still useful:

- Its column 10, "Proceeds of disposition available to reduce the UCC of AIIP and ZEV (column 8 plus column 6 minus column 3 plus column 4 minus column 7) (if negative, enter "0")", and column 11, "Net capital cost additions of AIIP and ZEV acquired during the year (column 4 minus column 10) (if negative, enter "0")", show how proceeds beyond the year's other additions reduced the enhanced first-year amount. That is the case Taxeroo leaves unsupported (dispositions larger than the other additions when there are AIIP or RIIP additions). How the current form splits such proceeds between AIIP and RIIP is still to be read, so the case stays unsupported.
- Its half-year column has the same shape as the guide's column 17: "0.5 multiplied by the result of column 3 minus column 4 minus column 6 plus column 7 minus column 8" (if negative, nil), with "(formerly known as the half-year rule or 50% rule)".
- Note 14: "If the tax year is shorter than 365 days, prorate the CCA claim." Reg. 1100(3) says "less than 12 months". The two tests differ only for a 365-day year that is less than 12 months because it spans February 29, and there the proration, 365/365, changes nothing.
- The totals: "Enter the total of column 15 on line 107 of Schedule 1", column 16 "on line 404", column 17 "on line 403" (recapture, terminal loss and CCA in the 2020 numbering), as Taxeroo does.

### First-year factors (Reg. 1100(2))

The CCA formula is "A(B) + A.1(B.1) − 0.5(C)" ([Reg. 1100(2)][reg-1100], version in force 2026-03-26 to 2026-06-17; a newer version exists and must be checked). A applies to AIIP and A.1 to RIIP. Quoted factors (text):

| Property | Factor for… | Values |
|---|---|---|
| AIIP, general case (para. (a)) | A | "1/2, for property that became available for use by the taxpayer before 2024"; "nil, for property that became available for use by the taxpayer after 2023" |
| AIIP, Class 43.1 | A | 2 1/3 before 2024; 1 1/2 in 2024 or 2025; 5/6 after 2025 |
| RIIP, general case | A.1 | "1/2, for property that became available for use by the taxpayer before 2030"; "nil, for property that became available for use by the taxpayer after 2029" |
| RIIP, Class 43.1 | A.1 | 2 1/3 before 2030; 1 1/2 in 2030 or 2031; 5/6 after 2031 |
| RIIP, Class 55 | A.1 | 1 1/2 before 2030; 7/8 in 2030 or 2031; 3/8 after 2031 |
| Any other case | A.1 | "nil" |

The factors for classes 53, 54, 56 and 43.2 and the definitions of AIIP and RIIP were not read word for word. The 2025 guide says the accelerated investment incentive "is available for qualifying property acquired before January 1, 2025" and available for use before 2028, and the reaccelerated incentive "is available for qualifying property acquired on or after January 1, 2025" and available for use before 2034, with "a four-year phase out for property that becomes available for use after 2029" ([T4012, What's new][t4012-whatsnew]).

**For a 2026 tax year (inferred):** most property bought in 2025 or 2026 is RIIP with A.1 = 1/2, so its first-year CCA is 1.5 times the normal amount and the half-year rule does not apply. AIIP that becomes available for use in 2026 gets no enhancement (A = nil) but, being AIIP, is outside column 17's half-year adjustment.

### Short tax year

Reg. 1100(3), **summary only**: "Where a taxation year is less than 12 months", the CCA "shall not exceed that proportion of the maximum amount otherwise allowable … that the number of days in the taxation year is of 365", except deductions under subsection 1100(0.1) and paragraphs 1100(1)(c), (e), (f), (g), (m), (w), (x), (y) and (ya) ([Reg. 1100][reg-1100]; the guide's summary says the same, [T4012 ch. 3][t4012-ch3]). None of the excepted paragraphs is in the MVP's "few common classes" **(inferred, to confirm when the classes are chosen)**.

Note the different tests: the business limit is prorated for a year "shorter than 51 weeks", CCA for a year "less than 12 months". They need separate rules.

### Other rules

- Half-year rule: AIIP "is not subject to the half-year rule while properties bought during the year that are not AIIP … are subject to the half-year rule calculation in column 17"; RIIP "is also not subject to the half-year rule" ([T4012 ch. 3][t4012-ch3], Examples 5 and 6).
- Available for use, recapture and terminal loss: described in the guide, but only its summary was read. Recapture arises when the UCC in column 10 is negative, and a terminal loss when it is positive after all property in the class is gone (summary).
- Immediate expensing (designated immediate expensing property) was not researched. Leave it out of the MVP and record it as an open item.
- A proposed 100% first-year deduction for manufacturing and processing buildings acquired after November 3, 2025 is "Under proposed changes" ([T4012, What's new][t4012-whatsnew]). Out of the MVP.
- The Accelerated investment incentive page linked in `docs/MVP.md` could not be re-read tonight (the fetch permission was not granted in time).

---

## 9. Short-year and date rules, in one place

| Item | When it applies | Rule | Source |
|---|---|---|---|
| Business limit (line 410) | Tax year shorter than 51 weeks | × days in the tax year ÷ 365 | [T4012 ch. 4][t4012-ch4] |
| CCA (Schedule 8) | Taxation year less than 12 months | Maximum CCA × days ÷ 365, with exceptions | [Reg. 1100(3)][reg-1100] (summary) |
| Nunavut rates | A rate changes during the tax year | Each rate for the days it is in effect ("you have to base your calculation on the number of days in the year that each rate is in effect") | [CRA rates][rates]; for 2019, the straddle rule in [S.Nu. 2019, c. 20][nu-2019-c20] |
| Federal rates (38%, 10%, 19%, 13%) | — | No change in or near 2026 found; no proration needed | [T4012 ch. 4][t4012-ch4], [ch. 5][t4012-ch5], [ch. 7][t4012-ch7] |
| AIIP / RIIP factors | By the year the property becomes available for use | Table in section 8 | [Reg. 1100(2)][reg-1100] |

---

## 10. Worked examples for tests

| Example | What it tests | Figures | Status |
|---|---|---|---|
| [Dual tax rates, Example 1][dual-ex1] (2025, one jurisdiction) | Lower/higher territorial rates on the SBD amount and the rest | Taxable income $90,000; least of lines 400, 405, 410, 428 = $78,000; higher-rate amount $12,000; at 2.5% and 15% (Newfoundland and Labrador): $1,950 + $1,800 = $3,750 | Usable as a test of the dual-rate rule with Newfoundland and Labrador's rates as test parameters. The same structure with Nunavut's 3% and 12% gives $2,340 + $1,440 = $3,780 (my arithmetic) |
| [Dual tax rates, Example 2][dual-ex2] (2025, NL and Nunavut) | Allocation of SBD income between jurisdictions | NL: $60,000 of $90,000; SBD income $78,000 × 60/90 = $52,000; NL tax $1,300 + $1,200 = $2,500. Nunavut figures not given | For the later multi-jurisdiction milestone |
| [T4012 ch. 3][t4012-ch3], Example 5 (tax year July 1, 2024 to June 30, 2025) | AIIP with factor nil plus the half-year rule | Col. 2 $450,000; col. 3 $200,000, of which col. 4 (AIIP) $150,000; col. 10 $650,000; col. 17 $25,000; rate 30%; col. 21 $187,500; col. 22 $462,500. Checks: 0.5 × (200,000 − 150,000) = 25,000; 30% × (650,000 − 25,000) = 187,500 | Usable (table read word for word; column 15 blank in the extract, consistent with A = nil) |
| [T4012 ch. 3][t4012-ch3], Example 6 (2025) | RIIP with a full write-off | Col. 3 and col. 5 $1,200,000; col. 10 $1,200,000; col. 16 $1,200,000; rate 50%; col. 21 $1,200,000; col. 22 $0 | Usable once the class and its factor are confirmed (the text says the base is $2.4 million and the "maximum CCA deduction of $1,200,000") |
| [T4012 ch. 3][t4012-ch3], Example 4 | Basic declining balance | Col. 10 $65,000; col. 21 $13,000 at 20%; col. 22 shown as $52,200, but $65,000 − $13,000 = $52,000 | **Do not use** until re-read: the page or the extract has an error |
| [T4012 ch. 3][t4012-ch3], Examples 1–3 and 7 | Terminal loss, recapture, AIIP and RIIP together | Summary only | Re-read before use |

No CRA worked example was found for lines 400 to 430, line 638 or line 700 ([T4012 ch. 4][t4012-ch4], [ch. 5][t4012-ch5] and [ch. 7][t4012-ch7] have none). Those rules are tested by hand-worked cases and the net-rate invariant ([section 5](#cross-check)).

---

## 11. First return after incorporation (added 2026-12-18)

- [RC4088][rc4088], "First year after incorporation": "You may be filing for the first year after incorporation." "complete two balance sheets: an opening and a closing." Schedule 100 "is for the closing balance sheet information" and Schedule 101 "is for the opening balance sheet information". "Schedule 101 shows the corporation's opening balance sheet information for the first return of a new corporation." The guide doesn't give the date of the opening balance sheet; Taxeroo uses the first day of the tax year **(inferred)**.
- Schedule 101 form, T2 SCH 101 E (20), "(1998 and later tax years)" ([copy hosted by CCH, third-party][sch101-cch]; the CRA's [form page][sch101-page] lists the 2020 edition as current): "Use this schedule to report the corporation's opening balance sheet information." It uses the GIFI balance sheet codes, with 2599, 3499, 3620 and 3849 marked "This field code must be reported."
- [T4012 ch. 2][t4012-ch2], attachments: "When preparing the first return for a new corporation, attach all of the following documents:" Schedule 101, "copies of all relevant agreements or the full details on shares issued for anything other than cash consideration," "if they apply", and, if it applies, the closing balance sheet of a business the new corporation took over.
- Schedule 24: "This schedule must be filed by corporations for the first year of filing after incorporation, amalgamation," or by a parent after winding up a subsidiary ([CRA form page][sch24-page], 2023 edition current). The only copy found is the 2004 edition ([copy hosted by CCH][sch24-cch]); its Part 1 asks for the "type of operation" by code, but the text extraction doesn't pair the codes with their labels, so Taxeroo doesn't prepare Schedule 24 yet.

## Implications for the build tasks

- **Engine core:** needs two different short-year rules (51 weeks for the business limit, 12 months for CCA), proration by days for parameters, a "formula inferred" flag on rules whose CRA calculation has not been read (line 638 for now), and rule names that do not depend on Schedule 1 line numbers.
- **Schedules 1 and 7:** name rules by meaning; put line numbers in the form map only where this note has them; treat line 400 = line 300 as a checked assumption.
- **Federal Part I tax:** formulas for lines 550, 608, 430, 638 and 700 are settled for the MVP profile (section 5), with the net-rate invariant as the main test.
- **Nunavut territorial tax:** parameter files for the 3% (from the 2019 change, with the 4% before it) and 12% rates and the $500,000 limit; the dual-rate rule tested with Example 1; output on line 760, with Schedule 5 line 260 shown for reference.
- **Schedule 8:** the column structure and the Reg. 1100(2) factor table above; Examples 5 and 6 as tests; confirm the current version of Reg. 1100 first. *(2026-12-18: built for Classes 8 and 10 in `src/taxeroo/t2/schedule8.py`; Reg. 1100(2)'s B, B.1 and C and 1100(3) were read in the 2026-03-26 version, and the reaccelerated incentive's definition in Finance's explanatory notes of 2025-11-25.)*
- **Outputs:** lines 750 and 760; refund or balance owing has no line number in the text read, so the worksheet labels it by name.

## Open items

1. **Read the CRA PDFs**: the T2 return (page 5's general tax reduction calculation, amounts A to N on pages 7 and 8, the refund and balance-owing lines; *2026-12-18, later: read from a third-party copy of the 2022 edition, section 3*), the current Schedule 1 (the 2019 edition has been read from a third-party copy, section 2), Schedule 5 (Nunavut lines), Schedule 7, Schedule 8 and the full T4012 PDF. The fetch tool is refused for these files. Asked of Will in `NIGHTLY.md`.
2. **Income Tax Act s. 123.4** ("full rate taxable income"), to confirm the line 638 formula. Justice Laws refuses the fetch tool for Act sections; regulations pages work.
3. **Current versions of Reg. 1100 and Reg. 402.** The versions read ended on 2026-06-17 and 2026-06-14. Also whether "province" in Reg. 402 includes Nunavut. *(2026-12-18, later: Justice Laws refuses the fetch tool for the current, undated section pages, and no newer dated version could be found, so this stays open. Reg. 1100(3)'s key words have since been read word for word in the 2026-03-26 version: the deduction "shall not exceed that proportion of the maximum amount otherwise allowable" that "the number of days in the taxation year is of 365".)*
4. **Nunavut's Income Tax Act**: the section that sets the 12% rate, and what Bill 4 (assented to June 11, 2026) changed. *(2026-12-18, later: resolved enough for 2026. [Bill 4][nu-bill4] only changes the Nunavut Child Benefit ("This Act comes into force, or is deemed to have come into force, on July 1, 2026"). [EY on Nunavut's 2026 budget, third-party][ey-nu-2026] (2026-05-28): "No changes are proposed to the corporate income tax rates or the CA$500,000 small-business limit", with 3% and 12% for 2026; KPMG's table as of 2026-03-31 shows the same. The rates are set by s. 4(1.4), "Tax rate for corporations for 2002 and subsequent taxation years", and s. 4(2.11), "Small business rate for 2002 and subsequent taxation years" (table of contents of a [2011 office consolidation][nu-ita-2011]; their text wasn't read word for word).)*
5. **Line 760 without Schedule 5**: one reading of chapter 8 found the text; a second could not. Confirm. *(2026-12-18, later: confirmed by a third, word-for-word reading: "If your provincial or territorial jurisdiction is not Quebec or Alberta, and you do not need to complete Schedule 5," "enter your provincial or territorial tax payable on line 760.")*
6. **Rounding of T2 lines**: no rule found. Compare with certified software when Will runs the cross-check.
7. **Schedule 7** for a CCPC with only active business income: must it be filed, and which of its lines feed line 400? *(2026-12-18, later: resolved from a third-party copy of the 2021 edition. A CCPC uses it to calculate its income eligible for the SBD, and Part 6's amount DD goes on line 400. See section 3.)*
8. **Immediate expensing** (designated immediate expensing property) and its status for 2026; the definitions of AIIP and RIIP; the factors for classes 53, 54, 56 and 43.2; the Accelerated investment incentive page.
9. **T4012 ch. 3 Example 4**: the $52,200 versus $52,000 discrepancy. *(2026-12-18, later: re-read word for word. Column 10 is $65,000, column 21 (CCA) $13,000 at 20%, and column 22 is printed $52,200, but the page's own formula (column 10 minus column 21) gives $52,000, so the printed figure looks like a misprint. The test uses $52,000.)*
10. **The 2026 edition of T4012**, once published: re-check every line in this note.

## Sources

Pages were read on 2026-12-18, many from cached copies the fetch tool took between 2026-12-08 and 2026-12-17. "Date" is the page's "Date modified" for canada.ca pages, and the version or publication date for others. Quotes from canada.ca pages were limited to short passages by the fetch tool.

| Key | Page | Edition / applies to | Date |
|---|---|---|---|
| t4012-before | [T4012 – Before you start][t4012-before] | 2025 guide; first part read word for word, rest in summary | 2026-05-28 |
| t4012-whatsnew | [T4012 – What's new][t4012-whatsnew] | 2025 guide | 2026-05-28 |
| t4012-ch3 | [T4012 – Chapter 3: Page 3 of the T2 return][t4012-ch3] | 2025 guide; start and Schedule 8 examples read word for word, Schedule 1 introduction read, middle and lines 300–360 in summary | 2026-05-28 |
| t4012-ch4 | [T4012 – Chapter 4: Page 4 of the T2 return][t4012-ch4] | 2025 guide | 2026-05-28 |
| t4012-ch5 | [T4012 – Chapter 5: Page 5 of the T2 return][t4012-ch5] | 2025 guide; read in full | 2026-05-28 |
| t4012-ch7 | [T4012 – Chapter 7: Page 8 of the T2 return][t4012-ch7] | 2025 guide; read in full | 2026-05-28 |
| t4012-ch8 | [T4012 – Chapter 8: Page 9 of the T2 return][t4012-ch8] | 2025 guide; summary lines, Nunavut section and line 780 onward read word for word; Nova Scotia to Ontario and Saskatchewan to Northwest Territories not read | 2026-05-28 |
| t4012-pdf | [T4012 full-guide PDF (t4012-25e.pdf)][t4012-pdf] | T4012(E) Rev. 25 | **Not read**: refused (robots) |
| t2-form | [T2 Corporation Income Tax Return (form page)][t2-form] | Current PDF `t2-10-26e.pdf`; the PDF itself was refused (robots) | 2026-10-14 |
| sch1 | [T2SCH1 (form page)][sch1] | Not read | — |
| sch1-cch | [T2 Schedule 1 form, copy hosted by CCH (third-party)][sch1-cch] | T2 SCH 1 E (19), code 1901, 2019 and later tax years; read 2026-12-18 (cached copy) | — |
| t2-cch | [T2 return, copy hosted by CCH (third-party)][t2-cch] | T2 E (22), code 2102, 2021 and later tax years; read 2026-12-18 | — |
| sch7-cch | [T2 Schedule 7 form, copy hosted by CCH (third-party)][sch7-cch] | T2 SCH 7 E (21), code 1902, 2019 and later tax years; read 2026-12-18 | — |
| sch7-page | [T2SCH7 (form page)][sch7-page] | Current edition 2026 (`t2sch7-26e.pdf`); PDF not read | 2026-11-06 |
| sch8-cch | [T2 Schedule 8 form, copy hosted by CCH (third-party)][sch8-cch] | T2 SCH 8 E (20), code 2001, 2020 and later tax years (superseded); read 2026-12-18 | — |
| sch8-page | [T2SCH8 Capital Cost Allowance (form page)][sch8-page] | Current edition 2026 (`t2sch8-26e.pdf`); PDF not read | 2026-05-25 |
| nt-cra | [CRA, Northwest Territories – Territorial corporation tax][nt-cra] | Rates 2% and 11.5%, Schedule 5 line 250 | 2024-04-16 |
| yt-cra | [CRA, Yukon – Territorial corporation tax][yt-cra] | Rates 0% and 12%, Schedule 5 line 245, credits | 2026-10-28 |
| bc-cra | [CRA, British Columbia – Provincial corporation tax][bc-cra] | Rates 2% and 12%, Schedule 5 line 240, credits | 2026-10-28 |
| mb-cra | [CRA, Manitoba – Provincial corporation tax][mb-cra] | Rates 0% and 12%, Schedule 5 line 230, credits | 2026-10-28 |
| nb-cra | [CRA, New Brunswick – Provincial corporation tax][nb-cra] | Rates 2.5% and 14%, Schedule 5 line 225, credits | 2026-10-28 |
| nl-cra | [CRA, Newfoundland and Labrador – Provincial corporation tax][nl-cra] | Lower rates by date, 15%, Schedule 5 lines 200 and 205, credits | 2026-10-28 |
| pe-cra | [CRA, Prince Edward Island – Provincial corporation tax][pe-cra] | 1% and 15% (16% before July 1, 2025), limit $600,000 ($500,000 before), Schedule 5 line 210 | 2026-10-28 |
| ns-cra | [CRA, Nova Scotia – Provincial corporation tax][ns-cra] | 1.5% (2.5% before April 1, 2025) and 14%, limit $700,000 ($500,000 before), lines 215 and 220 | 2026-10-28 |
| sk-cra | [CRA, Saskatchewan – Provincial corporation tax][sk-cra] | 1% and 12%, limit $600,000, line 235 | 2026-10-28 |
| yt-carbon | [CRA, Yukon business carbon price rebate][yt-carbon] | Ended for tax years ending after March 31, 2025 | 2026-10-28 |
| yt-mp | [CRA, Yukon manufacturing and processing profits tax credit][yt-mp] | 9.5%, non-refundable, Schedule 440 | 2026-07-22 |
| rates-cra | [CRA, Corporation tax rates][rates-cra] | Provincial and territorial lower and higher rates and business limits | 2026-10-21 |
| sch101-cch | [T2 Schedule 101 form, copy hosted by CCH (third-party)][sch101-cch] | T2 SCH 101 E (20), 1998 and later tax years; read 2026-12-18 | — |
| sch101-page | [T2SCH101 Opening Balance Sheet Information (form page)][sch101-page] | Current edition 2020 | 2023-12-04 (page details) |
| sch24-cch | [T2 Schedule 24 form, copy hosted by CCH (third-party)][sch24-cch] | T2 SCH 24 (04), 2004 and later taxation years (superseded); read 2026-12-18 | — |
| sch24-page | [T2SCH24 First-time Filer After Incorporation, Amalgamation or Winding-up (form page)][sch24-page] | Current edition 2023 (`t2sch24-23e.pdf`); PDF not read | 2024-03-14 |
| sch2-cch | [T2 Schedule 2 form, copy hosted by CCH (third-party)][sch2-cch] | T2 SCH 2 E (20), code 2001, 2020 and later tax years; read 2026-12-18 | — |
| sch2-page | [T2SCH2 Charitable Donations and Gifts (form page)][sch2-page] | Current edition 2023 (`t2sch2-23e.pdf`); PDF not read | 2023-11-27 |
| sch4-cch | [T2 Schedule 4 form, copy hosted by CCH (third-party)][sch4-cch] | T2 SCH 4 E (21), code 2101, 2021 and later tax years; read 2026-12-18 | — |
| t2-reassess | [Requesting a reassessment of your T2 return][t2-reassess] | "Requesting a carryback of a loss or tax credit"; read 2026-12-18 | 2026-09-11 |
| sch5 | [T2SCH5 Tax Calculation Supplementary – Corporations (form page)][sch5] | 2026 edition listed; PDF not read | 2026-05-15 |
| sch481 | [T2SCH481 Nunavut Corporation Tax Calculation (form page)][sch481] | Newest edition 2021; PDF not read | 2021-12-13 |
| rates | [Corporation tax rates][rates] | Current | 2026-10-21 |
| nu-cra | [Nunavut – Territorial corporation tax][nu-cra] | Current | 2026-10-28 |
| dual | [Dual tax rates][dual] | Current | 2026-10-28 |
| dual-ex1 | [Dual tax rates – Example 1][dual-ex1] | 2025 tax year | 2026-10-28 |
| dual-ex2 | [Dual tax rates – Example 2][dual-ex2] | 2025 tax year | 2026-10-28 |
| rc4088 | [RC4088 General Index of Financial Information][rc4088] | Rev. 23; read for the MVP proposal, not re-read | 2023-08-23 |
| reg-1100 | [Income Tax Regulations, s. 1100][reg-1100] | Version from 2026-03-26 to 2026-06-17; 1100(2) factors read word for word, 1100(3) in summary | Superseded version |
| reg-402 | [Income Tax Regulations, s. 402][reg-402] | Version from 2011-10-12 to 2026-06-14 | Superseded version |
| ita-123-4 | [Income Tax Act, s. 123.4][ita-123-4] | **Not read**: refused (robots) | — |
| nu-2019-c20 | [An Act to Amend the Income Tax Act, S.Nu. 2019, c. 20][nu-2019-c20] | Assent text | Assented 2019-11-07 |
| taxtips-nu | [TaxTips.ca – Nunavut tax rates (third-party)][taxtips-nu] | Current | Revised 2026-11-20 |
| ey-nu-2019 | [EY Global Tax News – Nunavut issues budget 2019/20 (third-party)][ey-nu-2019] | 2019–20 budget | 2019-02-21 |
| ey-nu-2026 | [EY – Canada, Nunavut Budget 2026 (third-party)][ey-nu-2026] | 2026–27 budget | 2026-05-28 |
| nu-bill4 | [Nunavut Bill 4, An Act to Amend the Income Tax Act][nu-bill4] | Bill text (child benefit) | In force 2026-07-01 |
| nu-ita-2011 | [Nunavut Income Tax Act, office consolidation][nu-ita-2011] | Current to 2011-06-21; table of contents read | — |

[t4012-before]: https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/t4012/t2-corporation-income-tax-guide-before-you-start.html
[t4012-whatsnew]: https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/t4012/t2-corporation-income-tax-guide-whats-new.html
[t4012-ch3]: https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/t4012/t2-corporation-income-tax-guide-chapter-3-page-3-t2-return.html
[t4012-ch4]: https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/t4012/t2-corporation-income-tax-guide-chapter-4-page-4-t2-return.html
[t4012-ch5]: https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/t4012/t2-corporation-income-tax-guide-chapter-5-page-5-t2-return.html
[t4012-ch7]: https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/t4012/t2-corporation-income-tax-guide-chapter-7-page-8-t2-return.html
[t4012-ch8]: https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/t4012/t2-corporation-income-tax-guide-chapter-8-page-9-t2-return.html
[t4012-pdf]: https://www.canada.ca/content/dam/cra-arc/formspubs/pub/t4012/t4012-25e.pdf
[t2-form]: https://www.canada.ca/en/revenue-agency/services/forms-publications/forms/t2.html
[sch1]: https://www.canada.ca/en/revenue-agency/services/forms-publications/forms/t2sch1.html
[sch1-cch]: https://www.cchwebsites.com/content/pdf/tax_forms/ca/en/t2sch1_en.pdf
[sch4-cch]: https://www.cchwebsites.com/content/pdf/tax_forms/ca/en/t2sch4_en.pdf
[t2-cch]: https://www.cchwebsites.com/content/pdf/tax_forms/ca/en/t2_en.pdf
[sch7-cch]: https://www.cchwebsites.com/content/pdf/tax_forms/ca/en/t2sch7_en.pdf
[sch7-page]: https://www.canada.ca/en/revenue-agency/services/forms-publications/forms/t2sch7.html
[sch8-cch]: https://www.cchwebsites.com/content/pdf/tax_forms/ca/en/t2sch8_en.pdf
[sch8-page]: https://www.canada.ca/en/revenue-agency/services/forms-publications/forms/t2sch8.html
[t4012-ch2]: https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/t4012/t2-corporation-income-tax-guide-chapter-2-page-2-t2-return.html
[sch101-cch]: https://www.cchwebsites.com/content/pdf/tax_forms/ca/en/t2sch101_en.pdf
[sch101-page]: https://www.canada.ca/en/revenue-agency/services/forms-publications/forms/t2sch101.html
[sch24-cch]: https://www.cchwebsites.com/content/pdf/tax_forms/ca/en/t2sch24.pdf
[sch24-page]: https://www.canada.ca/en/revenue-agency/services/forms-publications/forms/t2sch24.html
[sch2-cch]: https://www.cchwebsites.com/content/pdf/tax_forms/ca/en/t2sch2_en.pdf
[sch2-page]: https://www.canada.ca/en/revenue-agency/services/forms-publications/forms/t2sch2.html
[t2-reassess]: https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/corporations/after-you-file-your-corporation-income-tax-return/reassessments-adjustments-your-t2-return/requesting-a-reassessment-your-t2-return.html
[sch5]: https://www.canada.ca/en/revenue-agency/services/forms-publications/forms/t2sch5.html
[sch481]: https://www.canada.ca/en/revenue-agency/services/forms-publications/forms/t2sch481.html
[rates]: https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/corporations/corporation-tax-rates.html
[nt-cra]: https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/corporations/provincial-territorial-corporation-tax/northwest-territories-territorial-corporation-tax.html
[yt-cra]: https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/corporations/provincial-territorial-corporation-tax/yukon-territorial-corporation-tax.html
[rates-cra]: https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/corporations/corporation-tax-rates.html
[bc-cra]: https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/corporations/provincial-territorial-corporation-tax/british-columbia-provincial-corporation-tax.html
[mb-cra]: https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/corporations/provincial-territorial-corporation-tax/manitoba-provincial-corporation-tax.html
[nb-cra]: https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/corporations/provincial-territorial-corporation-tax/new-brunswick-provincial-corporation-tax.html
[nl-cra]: https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/corporations/provincial-territorial-corporation-tax/newfoundland-labrador-provincial-corporation-tax.html
[pe-cra]: https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/corporations/provincial-territorial-corporation-tax/prince-edward-island-provincial-corporation-tax.html
[ns-cra]: https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/corporations/provincial-territorial-corporation-tax/nova-scotia-provincial-corporation-tax.html
[sk-cra]: https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/corporations/provincial-territorial-corporation-tax/saskatchewan-provincial-corporation-tax.html
[yt-carbon]: https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/corporations/provincial-territorial-corporation-tax/yukon-territorial-corporation-tax/yukon-carbon-rebate.html
[yt-mp]: https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/corporations/provincial-territorial-corporation-tax/yukon-territorial-corporation-tax/yukon-manufacturing-processing-profits-tax-credit.html
[nu-cra]: https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/corporations/provincial-territorial-corporation-tax/nunavut-territorial-corporation-tax.html
[dual]: https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/corporations/provincial-territorial-corporation-tax/dual-tax-rates.html
[dual-ex1]: https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/corporations/provincial-territorial-corporation-tax/dual-tax-rates-example-1.html
[dual-ex2]: https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/corporations/provincial-territorial-corporation-tax/dual-tax-rates-example-2.html
[rc4088]: https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/rc4088/general-index-financial-information-gifi.html
[reg-1100]: https://laws-lois.justice.gc.ca/eng/regulations/c.r.c.%2C_c._945/section-1100-20260326.html
[reg-402]: https://laws-lois.justice.gc.ca/eng/regulations/C.R.C.,_c._945/section-402-20111012.html
[ita-123-4]: https://laws-lois.justice.gc.ca/eng/acts/i-3.3/section-123.4.html
[nu-2019-c20]: https://nunavutlegislation.ca/iu/file-download/download/public/2811
[taxtips-nu]: https://www.taxtips.ca/nutax.htm
[ey-nu-2019]: https://globaltaxnews.ey.com/news/2019-5263-canada-nunavut-issues-budget-2019-20
[ey-nu-2026]: https://taxnews.ey.com/news/2026-1151-canada-nunavut-budget-2026
[nu-bill4]: https://assembly.nu.ca/sites/default/files/2026-05/Bill_4_AATA_Income_Tax_Act_EF.pdf
[nu-ita-2011]: https://prod.gov.nu.ca/sites/default/files/documents/2021-10/income_tax_act-eng.pdf
