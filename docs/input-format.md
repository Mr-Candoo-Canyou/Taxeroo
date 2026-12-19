# Input format

A return is prepared from two plain-text files, as proposed in [`MVP.md`](./MVP.md#4-input): `return.toml` for the facts that are not in the books, and `trial-balance.csv` for the books themselves. `src/taxeroo/inputs.py` reads and checks them. A complete fictional example is in [`examples/nunavut-services/`](../examples/nunavut-services/).

Both readers report every problem they find at once, not just the first.

## `return.toml`

```toml
format_version = 1

[corporation]
name = "Example Northern Services Ltd."   # fictional
business_number = "000000000RC0001"
jurisdiction = "NU"

[tax_year]
start = 2026-01-01
end = 2026-12-31

[status]
ccpc_throughout_year = true
associated_or_related = false
first_return = false
personal_services_business = false
taxable_capital_over_10_million = false
investment_income_over_50000_last_year = false
specified_corporate_income = false

[[shareholders]]
name = "Shareholder A (fictional)"
kind = "individual"
common_shares_percent = 60

[[schedule1.adjustments]]
kind = "meals_and_entertainment"
amount = 2400.00
note = "Client meals, account 6420"

[payments]
instalments = 6000.00
```

| Key | Required | Meaning and checks |
|---|---|---|
| `format_version` | yes | `1`. Lets later versions of the format be told apart |
| `corporation.name` | yes | The corporation's name |
| `corporation.business_number` | yes | Line 001. Nine digits, `RC`, four digits, with or without spaces (`123456789RC0001` or `123456789 RC 0001`). "The BN (business number) is a 15-character number composed of three parts", and "The "RC" identifies the corporation income tax program" ([T4012, ch. 1][t4012-ch1]) |
| `corporation.jurisdiction` | yes | Line 750: the province or territory of the permanent establishment, as a two-letter code (`AB`, `BC`, `MB`, `NB`, `NL`, `NS`, `NT`, `NU`, `ON`, `PE`, `QC`, `SK`, `YT`) |
| `tax_year.start`, `tax_year.end` | yes | Lines 060 and 061, as dates. The end can't be before the start, and the year can't be longer than 371 days: "A fiscal period cannot be longer than 53 weeks (371 days)" ([T4012, ch. 1][t4012-ch1]) |
| `status.*` | yes | Seven true-or-false answers that decide whether the return fits what Taxeroo can prepare (see below) |
| `[[shareholders]]` | no | Schedule 50: one entry per shareholder, with `name`, `kind` (`individual`, `corporation`, `partnership` or `trust`, shown in brackets after the name on line 100), `common_shares_percent` and/or `preferred_shares_percent` (0 to 100 each; at most 100 in total for each class), and at most one of `business_number` (line 200: 9 digits, 2 letters and 4 digits, or `NR` if not registered; also for a partnership account number), `social_insurance_number` (line 300: 9 digits) or `trust_number` (line 350: `T` and 8 digits), as the form says: "Provide only one number ... per shareholder". Only shareholders holding 10% or more of either class go on Schedule 50 |
| `[[schedule1.adjustments]]` | no | Schedule 1 adjustments that can't be read from the books. `kind` is `meals_and_entertainment` (the amount subject to the 50% limit, line 121), `club_dues` (non-deductible club dues and fees, line 120), `other_addition` or `other_deduction` (lines 296 and 396); `amount` is more than zero, in dollars and cents; `note` explains it and is required for the `other_` kinds |
| `payments.instalments` | yes | Line 840: tax instalments paid for the year, zero or more |

### `[schedule141]`: GIFI additional information

Optional until answered. A return without it has `schedule141 = None`, which later steps treat as missing input. The lines and questions are from RC4088 ("Completing the GIFI – Additional Information" and Appendix D, Example 3) and the CRA page [What is Schedule 141][sch141-page]; the example return answers exactly as RC4088's Example 3 does.

| Key | Line | Question or meaning |
|---|---|---|
| `person_identified` | 111 | Can you identify the person primarily involved with the financial information? (more than 50% involvement, per RC4088's note) |
| `has_accounting_designation` | 095 | Does that person have a professional designation in accounting? Required when line 111 is yes, left out when it is no ("If you answer yes to line 111 ..., you need to answer all the questions in Part 1") |
| `connected_with_corporation` | 097 | Is that person connected with the corporation? Same condition |
| `involvement` | 300–305 | Part 2, "Choose one or more": `auditor_report` (300), `review_engagement_report` (301), `compilation_engagement` (302), `accounting_services` (303), `bookkeeping_services` (304), `other` (305, with `involvement_other` text) |
| `reservation` | 099 | Has the person expressed a reservation? Only, and then required, "If you selected option 300 or 301 in Part 2" |
| `notes_prepared`, `subsequent_events`, `assets_reevaluated`, `contingent_liabilities`, `commitments`, `joint_venture_or_partnership_investments` | 101, 104, 105, 106, 107, 108 | Part 4, yes or no: notes to the financial statements prepared; subsequent events; assets re-evaluated; contingent liabilities; commitments; investments in joint ventures or partnerships |
| `impairment_or_fair_value_changes` | 200 | Yes or no. If yes, RC4088 asks for amounts on lines 210 to 236, which aren't supported yet (`scope_problems()` says so) |
| `derecognized_financial_instruments`, `hedge_accounting_applied`, `hedge_accounting_discontinued`, `opening_equity_adjusted` | 250, 255, 260, 265 | Yes or no |
| `preparer` | 310–314 | Part 5, only "If the person who prepared the T2 return has a professional designation in accounting but is not the person identified in Part 1": `prepared_return_and_financial_information` (310), `client_provided_financial_statements` (311), `client_provided_trial_balance` (312), `client_provided_general_ledger` (313), `other` (314, with `preparer_other` text) |

### `[schedule8]`: capital cost allowance

Optional until answered: without it, the CCA lines are missing input. `[schedule8]` with no classes means the corporation has no depreciable property. Only Classes 8 (20%) and 10 (30%) are supported so far (rates in `data/ca/`).

```toml
[schedule8]

[[schedule8.classes]]
class = "8"
opening_ucc = 36000.00          # column 2: UCC at the end of last year
property_remaining = true       # false when no property of the class is left at the year-end
# claim = 5000.00               # optional: claim less than the maximum

[[schedule8.classes.additions]] # column 3
description = "Office furniture"
cost = 4000.00
acquired = 2026-02-01
available_for_use = 2026-02-01  # must fall in the tax year
incentive_conditions_met = true
# from_non_arms_length = true   # optional: bought from a non-arm's-length person
# seller_owned_since = 2024-05-01  # required with it: since when that person owned it

[[schedule8.classes.dispositions]] # column 9
description = "Old desk"
proceeds = 300.00               # proceeds of disposition, but not more than its capital cost
```

`incentive_conditions_met` is the user's answer to the conditions shared by the accelerated investment incentive (property acquired after November 20, 2018 and before 2025, available for use before 2028) and the reaccelerated one (acquired after 2024, available for use before 2034): roughly, the property was not previously owned by the corporation or a non-arm's-length person, and it was not acquired by a rollover. The CRA's [Accelerated investment incentive](https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/sole-proprietorships-partnerships/report-business-income-expenses/claiming-capital-cost-allowance/accelerated-investment-incentive.html) page states them; Taxeroo works out which incentive applies from the dates.

`from_non_arms_length` and `seller_owned_since` apply Regulations 1100(2.2): property bought from a person the corporation doesn't deal with at arm's length, which that person had owned continuously as depreciable property "from a day that was at least 364 days before the end of the taxation year" in which the corporation acquired it, is outside the half-year rule. Taxeroo checks the date. The rule's other cases (reorganizations, and property already under these rules for the seller) aren't handled yet. The calculation is described in `src/taxeroo/t2/schedule8.py` and `docs/research/t2-lines.md`, section 8.

### `[schedule2]`: charitable donations

Optional until answered: without it, line 311 is missing input, and so is net income if the books show donations (GIFI 8522). `donations_made` and `apply` are required; `[[schedule2.carried_forward]]` lists unused donations by year of origin (Schedule 2, Part 6) and is left out when there are none.

```toml
[schedule2]
donations_made = 3000.00        # line 210: charitable donations made this year
apply = "maximum"               # or an amount, for line 260 (line 311 of the T2)

[[schedule2.carried_forward]]
year_end = 2024-12-31           # end of the tax year in which the gifts were made
balance = 1000.00               # unused at the end of last year
```

- `donations_made` also goes on line 112 of Schedule 1, which adds it back to net income, as the form says: "include this amount on line 112 of Schedule 1". This assumes the books deducted those gifts, usually as GIFI 8522, Donations. If the books deducted other amounts as donations (a sponsorship, or a gift to someone who isn't a qualified donee), classify them correctly or add them back with an `other_addition`.
- `apply = "maximum"` claims amount 2H: the least of the donations available, 75% of net income for tax purposes ("The maximum amount of charitable donations that a corporation can deduct is equal to 75% of its net income (line 300)"), and net income itself, never less than zero, since "you cannot claim donations to create or increase a loss" ([T4012, ch. 3][t4012-ch3], line 311). An amount claims that much instead; more than the maximum makes line 311 unsupported. Donations are used "in the order they were made (first-in, first-out rule)".
- When both `[schedule2]` and `[schedule4]` say `"maximum"`, donations are claimed first and losses take what is left of net income, because donations expire sooner (5 tax years against 20). Enter amounts to choose differently.
- Balances from a tax year ending more than 5 years before this year-end are treated as expired (line 239): "you can carry forward unused charitable donations and claim them in any of the five following tax years". As for losses, counting by dates assumes 12-month tax years in between.
- Not supported: gifts of property (the Part 2 additions for capital gains and recapture), gifts of cultural property, ecologically sensitive land and medicine (Parts 3 to 5, lines 313 and 314), donations transferred on an amalgamation or wind-up (line 250), the adjustment after an acquisition of control (line 255), and the provincial food donation credits. The form, edition and quotes are in `src/taxeroo/t2/schedule2.py`.

### `[schedule4]`: non-capital losses of previous years

Optional until answered: without it, line 331 and the Schedule 4 lines are missing input. `apply` is required; `[[schedule4.non_capital_losses]]` lists the unused balances by year of origin (Schedule 4, Part 6) and is left out when there are none; `[schedule4.carryback]` is left out unless this year's loss is carried back.

```toml
[schedule4]
apply = "maximum"               # or an amount, such as 12000.00, for line 130

[[schedule4.non_capital_losses]]
year_end = 2024-12-31           # end of the tax year in which the loss arose
balance = 19300.00              # unused at the end of last year

[schedule4.carryback]           # optional: this year's loss carried back (lines 901 to 903)
first_previous_year = 5000.00   # line 901; each key is optional and zero if left out
# second_previous_year = 0.00   # line 902
# third_previous_year = 0.00    # line 903
```

- `apply = "maximum"` applies the lesser of the losses available (line 102) and net income for tax purposes (line 300). An amount applies that much instead, since "A corporation can choose whether or not to deduct an available loss from income in a tax year"; more than the maximum makes line 130 unsupported. Either way the losses are used oldest first, as Schedule 4 says.
- `year_end` must be before this tax year starts, and each year can appear only once. Balances from a tax year ending more than 20 years before this year-end are treated as expired (line 100): "A non-capital loss expires after 20 tax years." Counting by dates assumes 12-month tax years in between, so enter an already-expired balance yourself if short years make a loss expire sooner.
- `[schedule4.carryback]` requests carrying this year's loss back: "a current-year non-capital loss or farm loss can reduce any kind of income ... for the three previous years", and "Use Schedule 4 to request the carryback of any losses to prior years" ([T4012, ch. 3][t4012-ch3], "Losses carryback"). The total can't be more than this year's loss (line 110), and the rest is carried forward on line 180. Taxeroo can't see the earlier returns, so check yourself that each of those years had enough taxable income to absorb its amount.
- This year's loss (line 110) is worked out from line 300. Net capital losses, farm and restricted farm losses, listed personal property losses, carrybacks against Part IV tax (lines 911 to 913), and lines 105, 135, 140 and 150 aren't supported yet. The form, edition and quotes are in `src/taxeroo/t2/schedule4.py`.

### `[schedule7]`: income from property (Canadian interest)

Needed only when the books show interest from Canadian sources: GIFI **8092** (Canadian bonds and debentures), **8093** (Canadian mortgage loans) or **8094** (other Canadian sources, such as bank interest). Without it, those returns are missing input.

```toml
[schedule7]
related_expenses = 0.00         # expenses in the books that relate to the interest
```

- The interest is income from property, not business income. Schedule 7, Part 1 makes it aggregate investment income (line 092, T2 line 440), and Part 6 takes it out of the income eligible for the small business deduction (amount W, "Net property income"). It is taxed at the full rates, plus the refundable tax on a CCPC's investment income: "An additional refundable tax of 10 2/3% (ten and two thirds percent) is levied on the investment income" (line 604; [T4012, ch. 7][t4012-ch7]). Line 450 shows the refundable portion of Part I tax. Research: [`docs/research/investment-income.md`](./research/investment-income.md).
- `related_expenses` is what the books deducted to earn the interest, such as interest paid on money borrowed to invest, since Schedule 7 uses income from property "net of related expenses". Usually 0.00. Expenses larger than the interest (a loss from property) aren't supported yet.
- Interest that pertains to the business itself, such as interest charged on overdue customer accounts, can be business income rather than income from property; classify it with business revenue, not 8092 to 8094.
- Not supported yet: GIFI 8090 (investment revenue, which may hold dividends; classify interest under 8092 to 8094), foreign interest (8091), dividends received (8095 to 8103), rents and capital gains. Line 450 adds to the non-eligible refundable dividend tax on hand; answer `[schedule3]` (below) to have the balance and any dividend refund calculated.
- Schedule 7's line 745 (adjusted aggregate investment income) is on the worksheet: next year's return needs it for `investment_income_over_50000_last_year`.

### `[schedule3]`: taxable dividends paid and the dividend refund

Needed when the books show dividends declared (GIFI 3700 or 3701); without it, line 784 and the balance owing are missing input. Optional otherwise, but worth answering when line 450 (the refundable portion of Part I tax) is more than zero, so that the year-end balance is calculated for next year.

```toml
[schedule3]
taxable_dividends_paid = 5000.00        # Schedule 3, line 460
eligible_dividends_paid = 0.00          # Schedule 3, line 465 (included in line 460)
erdtoh_end_of_previous_year = 0.00      # T2 line 520: line 530 of last year's return
nerdtoh_end_of_previous_year = 0.00     # T2 line 535: line 545 of last year's return
erdtoh_refund_previous_year = 0.00      # T2 line 570
nerdtoh_refund_previous_year = 0.00     # T2 line 575
```

- `taxable_dividends_paid` is Schedule 3's line 460, "Total taxable dividends paid in the tax year that qualify for a dividend refund": leave out dividends paid out of the capital dividend account, capital gains dividends and dividends on shares described in subsection 129(1.2) (Schedule 3, Part 4). It is dividends *paid* in the year, which can differ from the dividends declared in the books.
- The four balances come from last year's T2, page 7: lines 530 and 545 (the eligible and non-eligible refundable dividend tax on hand at the end of last year), and last year's dividend refund taken from each (amounts CC plus II, and FF). A corporation that has never had investment income or received dividends has none: enter 0.00.
- Taxeroo then works out lines 530 and 545 for this year (last year's balance, less last year's refund, plus line 450 for NERDTOH) and the dividend refund on line 784: 38 1/3% of the dividends paid, limited to the balances, in the T2's order (amounts CC, FF and II). Line 784 is a credit on page 9, so it reduces the balance owing. "You have to complete parts 3 and 4 (if they apply) of Schedule 3 to claim a dividend refund" ([T4012, ch. 6][t4012-ch6]).
- `eligible_dividends_paid` is the part of line 460 designated as eligible dividends. When it isn't 0.00, `[schedule53]` (below) is needed too, to check the designation against the general rate income pool. Part IV tax on dividends received and balances transferred on an amalgamation or wind-up (lines 525 and 540) aren't supported.
- Schedule 3 lists dividends paid to connected corporations separately (columns L to P); the worksheet shows only the totals.

### `[schedule53]`: the general rate income pool (GRIP)

Needed when the corporation paid eligible dividends (`eligible_dividends_paid` in `[schedule3]`); without it, line 710 and the balance are missing input. Worth answering whenever some income is taxed at the general rate (above the business limit), since the pool then changes and Schedule 53 is filed; the worksheet says so.

```toml
[schedule53]
grip_end_of_previous_year = 12000.00            # line 100: line 590 of last year's Schedule 53 (can be negative)
eligible_dividends_paid_previous_year = 5000.00 # line 300
excessive_designations_previous_year = 0.00     # line 310
```

- Taxeroo adds 72% of the income taxed at the general rate this year (taxable income less the small business deduction amount and investment income: lines 150 and 190), subtracts last year's eligible dividends less last year's excessive designations, and gives the GRIP at the end of the year (line 590).
- Eligible dividends paid this year above that pool are an excessive designation, taxed at 20% under Part III.1 (Schedule 55; T2 line 710). "A corporation can pay eligible dividends over the course of the year as long as, at the end of the year, the eligible dividends paid do not exceed its GRIP" ([CRA, General rate income pool](https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/corporations/eligible-dividends/general-rate-income-pool-grip.html)).
- Not supported: dividends received, becoming a CCPC, amalgamations and wind-ups (Schedule 53, lines 200 to 290), a loss carried back from this year (Part 2), and the election under subsection 185.1(2) to treat an excessive designation as an ordinary dividend.

Unknown keys are errors, so a typo can't silently drop an answer. Amounts are read as exact decimals and must have at most two decimal places.

### What Taxeroo can prepare so far

A valid return can still be outside the MVP profile ([`MVP.md`, section 1](./MVP.md#1-the-mvp-profile)). `scope_problems()` lists the reasons: Quebec or Alberta (which have their own corporate returns), or any `[status]` answer other than the one shown in the example above (`first_return` can be either).

| Status answer | Question |
|---|---|
| `ccpc_throughout_year` | Was the corporation a Canadian-controlled private corporation throughout the tax year? |
| `associated_or_related` | Is it related to or associated with any other corporation? |
| `first_return` | Is this its first return after incorporation? Then add `opening-balances.csv` (Schedule 101; see below). |
| `personal_services_business` | Does it carry on a personal services business? |
| `taxable_capital_over_10_million` | Was its total taxable capital employed in Canada more than $10 million for the previous tax year? The T2 uses "total taxable capital employed in Canada for the prior year" for line 415 when the corporation was not associated in either year ([T2 form copy, line 415][t2-cch]). |
| `investment_income_over_50000_last_year` | Was its adjusted aggregate investment income more than $50,000 for the tax years that ended in the preceding calendar year? Line 417 uses "the total adjusted aggregate investment income of the corporation and all associated corporations for each tax year that ended in the preceding calendar year", and anything over $50,000 reduces the business limit. This year's books can't show it. |
| `specified_corporate_income` | Did it earn income from providing property or services to another private corporation in which it, one of its shareholders, or a person who doesn't deal at arm's length with either "holds a direct or indirect interest"? Such income is not "eligible for the SBD (small business deduction) unless certain conditions are met" ([T4012, ch. 4][t4012-ch4], "Specified corporate income"). |

## `gst-hst.toml` (GST/HST return)

One GST/HST reporting period, regular method, prepared with `taxeroo gst-hst DIR`, which writes `gst-hst.html` and `gst-hst.json` to `DIR/out`. It is separate from the T2 files because the periods differ. A complete example is in [`examples/gst-hst-ontario/`](../examples/gst-hst-ontario/gst-hst.toml); research and sources are in [`docs/research/gst-hst.md`](./research/gst-hst.md).

```toml
format_version = 1

[registrant]
name = "Example Lakeshore Consulting Inc."
account = "000000000RT0001"      # the GST/HST program account (RT)
province = "ON"                  # where the permanent establishment is

[period]
start = 2026-01-01
end = 2026-03-31
method = "regular"               # or "quick", with a [quick] section
frequency = "quarterly"          # "monthly", "quarterly" or "annual"
previous_year_taxable_supplies = 420000.00   # optional: checks the assigned reporting period

[revenue]                        # for the period, without GST/HST or provincial sales tax
gst_5 = 0.00                     # taxable supplies at each rate charged
hst_13 = 120000.00
hst_14 = 0.00
hst_15 = 0.00
zero_rated = 0.00
exempt = 0.00
other = 350.40                   # other revenue, such as interest

[tax]
collected = 15600.00             # line 103
input_tax_credits = 2350.75      # line 106
meals_entertainment_itcs_claimed_in_full = 130.00   # 50% is added back on line 104
other_additions = 0.00           # line 104, other
other_deductions = 0.00          # line 107
instalments = 0.00               # line 110
rebates = 0.00                   # line 111
real_property = 0.00             # line 205
self_assessed = 0.00             # line 405
```

- Every key is required and amounts can't be negative. Revenue is split by the rate *charged*, which depends on where each supply was made; Taxeroo doesn't apply the place-of-supply rules. A period that spans a rate change (Nova Scotia's HST fell from 15% to 14% on April 1, 2025) has revenue at both rates.
- Line 101 is all the revenue, "including zero-rated and exempt supplies", rounded to the dollar. Line 103 is the GST/HST "you were required to collect" as the books show it; the worksheet warns when it is a dollar or more away from the revenue at the rates entered, or when revenue is entered at an HST rate no province charged during the period.
- `meals_entertainment_itcs_claimed_in_full`: input tax credits claimed at 100% on meal and entertainment expenses; "once a year you have to add 50% ... of those credits to your net tax" (line 104). Enter them in the period where the yearly adjustment is made, or 0.00 if the ITCs were claimed at 50% as they arose.
- Lines 105, 108, 109 and 112 to 115 are calculated; a negative line 113 C is the refund on line 114.
- `frequency` sets the due date shown on the worksheet: one month after the end of a monthly or quarterly period, and "3 months after your fiscal year-end" for an annual one ([CRA, reporting requirements and deadlines](https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/gst-hst-businesses/file-gst-hst-return/reporting-requirements-deadlines.html)); a weekend or public holiday moves it to the next business day, which Taxeroo doesn't compute. A period longer than its frequency allows (31, 92 or 366 days) is an error.
- `previous_year_taxable_supplies`, if given, is checked against the reporting period the CRA assigns: annual for "$1,500,000 or less", quarterly above that, and monthly for "More than $6,000,000" ([RC4022](https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/rc4022/general-information-gst-hst-registrants.html)). Filing more often than assigned is allowed; less often brings a warning.
- Not supported: Quebec, place-of-supply and real-property rules beyond the amounts entered, the 20% add-back for long-haul truck drivers, and annual filers' instalments beyond the amount entered on line 110.

### `[quick]`: the quick method

Required when `method = "quick"` ([RC4058](https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/rc4058/quick-method-accounting-gst-hst.html)):

```toml
[quick]
business_type = "services"                          # or "goods_for_resale" (at least 40% of revenue)
credit_eligible = true                              # election in effect at the start of the fiscal year, or a new registrant
eligible_revenue_earlier_this_fiscal_year = 0.00    # including tax, used toward the 1% credit's $30,000
revenue_over_400000 = false                         # the $400,000 test
excluded_profession = false                         # bookkeeping, tax or financial consulting, legal, accounting, actuarial
```

- Taxeroo multiplies the revenue at each rate, with its tax added (revenue × (1 + the rate)), by the remittance rate for the business type, the permanent establishment's province (its column) and the supply's rate (its row), from RC4058's tables in `data/gst-quick/`. When 90% or more of eligible supplies are at GST 5%, or at one HST rate, that row applies to all of them, as RC4058 says. Line 101 is that revenue including tax, without zero-rated or exempt supplies or other revenue.
- Line 106 is `input_tax_credits`, which under the quick method must be on capital property only ("such as computers and vehicles"), plus, for goods for resale, the credit RC4058 gives where the remittance rate is 0% (for example 2.8% of GST supplies for a permanent establishment in Ontario). `meals_entertainment_itcs_claimed_in_full` must be 0.00.
- Line 107 adds the 1% credit on what is left of the fiscal year's first $30,000 of eligible revenue including tax, when `credit_eligible` is true.
- A yes to `revenue_over_400000` or `excluded_profession`, or a period starting before April 1, 2025 (the tables Taxeroo has), is reported as outside what it can prepare. Supplies that aren't eligible for the quick method (such as real property and capital property) aren't supported.

## `t5.toml` (T5 slips for dividends)

The dividends a corporation paid in one calendar year, one entry per T5 slip, prepared with `taxeroo t5 DIR`, which writes `t5.html` and `t5.json` to `DIR/out`. The worksheet gives each slip's boxes 10, 11, 12, 24, 25 and 26 and the T5 Summary's lines 10 to 26 and 31, to enter in the CRA's T5 Web Forms or on the slips. A complete example is in [`examples/t5-dividends/`](../examples/t5-dividends/t5.toml); research and sources are in [`docs/research/t5.md`](./research/t5.md).

```toml
format_version = 1

[payer]
name = "Example Tundra Holdings Ltd."
account = "000000000RZ0001"     # the information-return program account (RZ)
year = 2026                     # the calendar year the dividends were paid

[[slips]]
recipient_type = 1              # box 23: 1 individual, 2 joint account, 3 corporation,
                                # 4 association, trust, club or partnership, 5 government
name = "Sample, Avery"
other_dividends = 12000.00      # box 10: dividends other than eligible dividends
eligible_dividends = 0.00       # box 24: eligible dividends (optional, like other_dividends)

[[slips]]
recipient_type = 2
name = "Sample, Jordan"
second_name = "Sample, Casey"   # required for a joint account, and only for one
eligible_dividends = 4000.00
```

- Each slip needs `other_dividends`, `eligible_dividends` or both; a missing one is 0.00. Amounts are the dividends actually paid (or deemed paid), in dollars and cents.
- Boxes 11 and 25 add the gross-up (15% and 38%), and boxes 12 and 26 are the dividend tax credit (9.0301% of box 11 and 15.0198% of box 25), each rounded to the cent. They are filled only for recipient types 1 and 2 ("individuals resident in Canada"), left blank for corporations (3) and governments (5), and reported as unsupported for type 4, which may or may not be an individual.
- The worksheet warns when a slip totals less than $50 (no slip is required for "amounts paid to one recipient when the total amount for the year is less than $50") and when there are more than 5 slips (they must be filed by Internet). It shows the due date, the last day of February after the year, and the next weekday when that falls on a weekend.
- Not asked for: SINs, business numbers and addresses, which the slips need but the calculation doesn't; enter them in the CRA's form. Not supported: other T5 income (interest, foreign income, capital gains dividends and the rest), recipients who aren't resident in Canada, years before 2019, and the XML file for Internet File Transfer.

## `trial-balance.csv`

The year-end trial balance **before closing entries**, one row per account, with the GIFI item the account belongs to:

```csv
account_number,account_name,gifi_code,balance
1000,Bank chequing,1002,72090.80
3100,Retained earnings - opening,3660,-20000.00
4000,Service revenue,8000,-250000.00
5000,Salaries,9066,120000.00
```

- The first row must be exactly `account_number,account_name,gifi_code,balance`.
- `balance`: debits positive, credits negative, in dollars and cents (at most two decimal places). The balances must add up to zero.
- `gifi_code`: a GIFI amount item from RC4088's Appendix A ([`data/gifi/`](../data/gifi/README.md)). Choosing it is the user's judgment: RC4088 says to "Select an exact match", then "select the most appropriate item", and "If you cannot find an appropriate item, select the generic item". Totals and net lines (items named "Total …", and 8519, 9369, 9899, 9970 and 9999) are rejected, because Taxeroo computes them.
- Before closing entries, the retained earnings account holds the opening balance, so it maps to 3660, "Retained earnings/deficit – Start".
- Account numbers must be unique. A spreadsheet's byte-order mark at the start of the file is ignored.

The reader keeps exact cents. Rounding to whole dollars for the GIFI happens later, as described in [`data/gifi/README.md`](../data/gifi/README.md#rounding-to-whole-dollars-and-the-totals).

## `opening-balances.csv` (first return only)

A new corporation's first return also needs its opening balance sheet: "Schedule 101 shows the corporation's opening balance sheet information for the first return of a new corporation", and a corporation in its first year after incorporation should "complete two balance sheets: an opening and a closing" ([RC4088][rc4088]). With `status.first_return = true`, put the balance sheet on the first day of the tax year in `opening-balances.csv`, next to `trial-balance.csv`:

```csv
account_number,account_name,gifi_code,balance
1000,Bank chequing,1002,100.00
3000,Common shares,3500,-100.00
```

- Same columns and checks as `trial-balance.csv`, but balance sheet items only (Schedule 100's codes): an opening balance sheet has no income or expenses. Retained earnings, if any, map to 3660.
- Schedule 101 is built the same way as Schedule 100, with the same rounding and checks. Without the file, Schedule 101 is listed as missing; with it and `first_return = false`, it is an error.
- Taxeroo notes when Schedule 101's retained earnings (3849) differ from Schedule 100's retained earnings at the start of the year (3660), since they should normally agree (inferred).
- A first return after incorporation brings nothing forward, so `[schedule2]` and `[schedule4]` must have no balances from earlier years, and every `[schedule8]` class must have `opening_ucc = 0`. Property bought this year, including from a former business, is an addition. An amalgamated corporation's first return isn't supported.
- Schedule 24, which "must be filed by corporations for the first year of filing after incorporation", isn't prepared yet: its current (2023) edition hasn't been read. The worksheet reminds you to file it, and of the guide's other attachments for a new corporation ("copies of all relevant agreements or the full details on shares issued for anything other than cash consideration", and the closing balance sheet of a business it took over).

[t4012-ch1]: https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/t4012/t2-corporation-income-tax-guide-chapter-1-page-1-t2-return.html
[t4012-ch3]: https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/t4012/t2-corporation-income-tax-guide-chapter-3-page-3-t2-return.html
[t4012-ch4]: https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/t4012/t2-corporation-income-tax-guide-chapter-4-page-4-t2-return.html
[t2-cch]: https://www.cchwebsites.com/content/pdf/tax_forms/ca/en/t2_en.pdf
[rc4088]: https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/rc4088/general-index-financial-information-gifi.html
[sch141-page]: https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/corporations/corporation-income-tax-return/completing-your-corporation-income-tax-t2-return/general-index-financial-information-gifi/what-schedule-141-notes-checklist.html
[t4012-ch7]: https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/t4012/t2-corporation-income-tax-guide-chapter-7-page-8-t2-return.html
[t4012-ch6]: https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/t4012/t2-corporation-income-tax-guide-chapter-6-pages-6-7-t2-return.html
