# MVP proposal: a T2 return for a small CCPC

Proposal, written 2026-12-17. It proposes the first return Taxeroo should support end to end, what goes in and comes out, how the calculation is organised, and a tech stack. It builds on the three research notes: [scope](./research/scope.md), [prior art](./research/prior-art.md) and [certification](./research/certification.md).

**How to read this proposal**

- Will chose the target on 2026-12-16: a T2 for a small Canadian-controlled private corporation (CCPC). Until Taxeroo is certified, its output is a complete, reviewable return whose figures are entered into certified software to file (`NIGHTLY.md`, Known constraints).
- Every tax rule, rate and form line links to its source. The [Sources](#sources) table gives each page's edition and date. Line numbers and rates are from the **2025 T2 guide** (T4012) and CRA pages read on 2026-12-17; the build tasks re-check them for the tax year being built.
- Where something could not be confirmed, the proposal says so. Those points are collected under [Open items](#open-items).
- Decisions that belong to Will are marked **Decision for Will**, each with a recommended answer. *(Decided 2026-12-18: Will answered all six. Each answer is noted after its decision below, and recorded in `NIGHTLY.md` under Known constraints.)*
- This is a software design proposal. It is not tax advice.

## Summary

- **Who:** a CCPC that is not associated with any other corporation, has a permanent establishment in one province or territory other than Quebec or Alberta, earns only active business income in Canada, and is not filing its first return. That is the simplest corporation that pays tax at the small business rate. See [section 1](#1-the-mvp-profile).
- **What it computes:** the GIFI financial statements (Schedules 100, 125, 141), Schedule 1, Schedule 7's active business income, Schedule 50, taxable income, the small business deduction, federal Part I tax and one jurisdiction's provincial or territorial tax. Schedule 8 (capital cost allowance) is proposed as the last MVP step. See [section 2](#2-what-the-mvp-computes).
- **What it produces:** a printable review worksheet that lists every T2 and schedule line in order with its amount, its calculation and its source; a GIFI file for import into certified software; and a JSON file of every computed line. **No filled CRA T2 PDF in the MVP:** a CCPC must e-file, so a paper T2 would not be filed, and whether filling the CRA's PDF needs approval under IC97-2 is still open. See [section 5](#5-output).
- **How:** a calculation engine that knows nothing about output formats. Each T2 line is a named rule with its citation; rates live in dated data files; separate form maps turn results into worksheets, GIFI files and, later, filled PDFs or an e-file. See [section 3](#3-design-calculation-separate-from-output).
- **Input:** a TOML file for the return's facts and a trial-balance CSV with a GIFI code on each account. See [section 4](#4-input).
- **Stack (recommended):** Python 3.12 or later, standard-library `decimal` for money, pytest, Ruff, mypy, Jinja2 for the worksheet. Everything that ships is under a permissive licence, which keeps the relicensing option open. See [section 6](#6-tech-stack).
- **Tests:** CRA worked examples are scarce for these lines, so tests also use the CRA's published net rates as invariants, hand-worked fictional returns with each step cited, and, if Will can arrange it, cross-checks in certified software. See [section 7](#7-testing).

---

## 1. The MVP profile

### In scope

| Condition | Why | Source |
|---|---|---|
| A CCPC throughout the tax year | Only then can it claim the small business deduction (SBD): "Corporations that were Canadian-controlled private corporations (CCPCs) throughout the tax year may be able to claim the small business deduction (SBD)." | [T4012, ch. 4][t4012-ch4] |
| Not related to or associated with any other corporation | Avoids Schedule 9 ("Complete Schedule 9 if the corporation is related to or associated with at least one other corporation") and Schedule 23 ("All CCPCs that are associated have to file Schedule 23"). The business limit is then the full $500,000. | [T4012, ch. 2][t4012-ch2]; [T4012, ch. 4][t4012-ch4] |
| A permanent establishment in one province or territory, not Quebec or Alberta | Quebec and Alberta need separate provincial returns. Schedule 5 is needed for more than one jurisdiction, for provincial credits, or for other taxes; otherwise provincial or territorial tax goes directly on line 760. | [scope note](./research/scope.md#provincial-and-territorial-tax), citing [T4012, ch. 8][t4012-ch8] |
| Only active business income carried on in Canada | Line 400 is the "Income from active business carried on in Canada" calculated on Schedule 7. Investment income brings in the refundable tax on CCPC investment income ("10 2/3%", line 604) and the passive-income limit on the SBD. | [T4012, ch. 4][t4012-ch4]; [T4012, ch. 7][t4012-ch7] |
| Taxable capital employed in Canada of $10 million or less | "If your taxable capital employed in Canada is more than $10 million, file the appropriate schedule with your return", and the business limit starts to shrink. | [T4012, ch. 4][t4012-ch4] |
| No adjusted aggregate investment income over $50,000 for the tax years that ended in the preceding calendar year *(added 2026-12-18)* | Line 417 reduces the business limit by last year's investment income, which this year's books don't show, so it is a status answer. | [T2 form copy, line 417][t2-cch] |
| No specified corporate income *(added 2026-12-18)* | Income from services or property provided to a private corporation in which the CCPC, a shareholder or a non-arm's-length person has an interest is not "eligible for the SBD (small business deduction) unless certain conditions are met". | [T4012, ch. 4][t4012-ch4] |
| Not the corporation's first return | The first return needs Schedule 101, the opening balance sheet. | [scope note](./research/scope.md#2-gifi-general-index-of-financial-information) *(2026-12-18: first returns after incorporation are now supported, with Schedule 101 from `opening-balances.csv`; Schedule 24 isn't prepared yet.)* |
| Tax years of any length | For a year shorter than 51 weeks, the guide prorates the business limit, "based on the number of days in the tax year divided by 365". Any other short-year effect on the MVP lines (for example on CCA) is for the line-inventory task to find. | [T4012, ch. 4][t4012-ch4] |

### Out of scope for the MVP

Each of these is a later milestone. Keeping them out keeps the first version small enough to check line by line.

- **Investment income, capital gains and dividends received:** Schedule 3, Schedule 6, Part 1 of Schedule 7, line 604, and the passive-income reduction of the business limit, which applies between "$50,000 to $150,000" of adjusted aggregate investment income ([T4012, ch. 4][t4012-ch4]; [T4012, ch. 7][t4012-ch7]; [scope note](./research/scope.md#common-schedules)). See **Decision for Will 1** below: an investment holding company is the other obvious first profile.
- **Associated corporations, multiple jurisdictions, Quebec and Alberta** (above).
- **A personal services business**, which pays an extra "5% of the corporation's taxable income for the year from a personal services business" on line 560 ([T4012, ch. 7][t4012-ch7]).
- **Loss carryforwards** (line 331, Schedule 4), **charitable donations** (line 311, Schedule 2) and the other deductions between lines 300 and 360 ([T4012, ch. 3][t4012-ch3]; [scope note](./research/scope.md#common-schedules)). Loss carryforwards are likely the first addition after the MVP, because small corporations often have them. *(2026-12-18: non-capital losses carried forward, line 331 from Schedule 4, Part 1, are now supported; see [t2-lines.md, section 4](./research/t2-lines.md#4-taxable-income-lines-300-to-360). Carrybacks of the current-year loss to the 3 previous years (lines 901 to 903) are supported too. Net capital, farm and limited partnership losses are still out. Charitable donations, line 311 from Schedule 2, Parts 1 and 2, are supported too, except gifts of property, cultural or ecological gifts and medicine.)*
- **Eligible dividends and the general rate income pool** (Schedule 53), **foreign income and foreign tax credits**, **manufacturing and processing**, **SR&ED**, **partnerships** ([scope note](./research/scope.md#common-schedules); [T4012, ch. 4][t4012-ch4]).
- **The T2 Short Return.** It is limited to CCPCs with nil net income or a loss, and to tax-exempt corporations, under further conditions ([scope note](./research/scope.md#t2-short-return)). The full T2 covers the same corporations.
- **Non-profit corporations.** They are outside the e-filing mandate and can file on paper ([certification note](./research/certification.md#1-are-npo-corporations-outside-the-t2-e-filing-mandate)), which makes them a good second milestone, together with the T1044.

**Decision for Will 1 (profile).** *Recommended: the active-business CCPC above.* The alternative is an **investment holding CCPC** whose income is interest, dividends and capital gains from securities. That needs a different set of schedules (3, 6 and Part 1 of 7, the line 604 refundable tax, and the refundable dividend tax accounts) and no SBD. If the first people who will actually use Taxeroo run holding companies, it may be the better first target; otherwise it is a natural second one. *(Decided 2026-12-18: the active-business CCPC first.)*

**Decision for Will 2 (first jurisdiction).** The engine treats the jurisdiction as data, but the first one needs its own research and tests. Candidates, from the CRA's rate table ([corporation tax rates][rates]):

| Jurisdiction | Lower rate | Higher rate | Business limit | Notes |
|---|---|---|---|---|
| Nunavut | 3% | 12% | $500,000 | No rate change listed |
| Ontario | 2.2% | 11.5% | $500,000 | Lower rate "Reduced from 3.2%, effective July 1, 2026", so a 2026 calendar year is prorated. Canada's most populous province; its number of corporations was not checked |
| British Columbia | 2% | 12% | $500,000 | No rate change listed |
| Nova Scotia | 1.5% | 14% | $700,000 | Business limit differs from the federal one |

The lower rate applies to "income eligible for the federal small business deduction" and the higher rate to "all other income" ([corporation tax rates][rates]). *Recommended:* the jurisdiction of the first real users, if Will knows it; otherwise Ontario, for reach, with a stable-rate jurisdiction added soon after as a second test of the data layout. *(Decided 2026-12-18: **Nunavut** first. How a Nunavut-only corporation calculates and reports territorial tax, and the effective dates of its rates, are for the line-inventory task; see [open items](#open-items).)* *(2026-12-18, later: the Northwest Territories was added second, since it has the same two-rate shape; see [t2-lines.md, section 6](./research/t2-lines.md#6-nunavut-territorial-tax).)*

---

## 2. What the MVP computes

The first pages of the T2 ask questions that decide which schedules are needed: "If you respond yes to any of the questions on these pages, attach to your T2 return the schedule that applies" ([T4012, ch. 2][t4012-ch2]). For the MVP profile the answers lead to this set.

| Part | What Taxeroo does | Source |
|---|---|---|
| T2 pages 1–2: identification and questions | Carries the user's answers through, checks that they fit the MVP profile, and decides which schedules apply | [T4012, ch. 2][t4012-ch2] |
| **Schedule 100** (balance sheet) and **Schedule 125** (income statement) | Builds both from the trial balance, by GIFI code. Checks the items every GIFI must include: 2599 Total assets, 3499 Total liabilities, 3620 Total shareholder equity, 8299 Total revenue, 9368 Total expenses, 9999 Net income/loss after taxes and extraordinary items ("The amount of a required item may be nil. If so, enter "0.""). Amounts in whole dollars: "Do **not** report cents." | [RC4088][rc4088]; [T4012, ch. 2][t4012-ch2] |
| **Schedule 141** (GIFI additional information) | Records the user's answers about who prepared the financial statements and what the notes contain | [RC4088][rc4088] |
| **Schedule 1** (net income for tax purposes) | Starts from "net income or loss after income tax and extraordinary items at amount A", which by its description is the same figure as GIFI item 9999 (to be confirmed by the line-inventory task), and applies the additions and deductions that reconcile it to line 300. The MVP covers a short list of common adjustments, such as the non-deductible half of meals and entertainment ("The deductible portion ... is only 50%"), plus "other additions" (line 296) and "other deductions" (line 396) entered by the user with an explanation. Which items go on the list is settled by the line-inventory task. | [T4012, ch. 3][t4012-ch3] |
| **Schedule 7** (active business income) | Calculates the active business income for line 400: "On line 400, enter the total active business income you calculated on Schedule 7." With no investment income, this should be the whole of net income for tax purposes; the line-inventory task confirms that against Schedule 7 | [T4012, ch. 4][t4012-ch4] |
| **Schedule 50** (shareholder information) | Lists the shareholders: "All private corporations must complete this schedule for any shareholder who holds 10% or more" | [T2SCH50][sch50] |
| **T2 page 3**: lines 300 to 360 | Line 300 "Net income or (loss) for income tax purposes" from Schedule 1; line 360 "Taxable income". In the MVP profile no deduction falls between them | [T4012, ch. 3][t4012-ch3] |
| **T2 page 4**: small business deduction, lines 400 to 430 | Line 400 (active business income), 405 (taxable income for the SBD, usually line 360), 410 (business limit, $500,000, prorated for a short year), 426 and 428 (reduced business limit; no reduction in the MVP profile), and 430: "Multiply the least of lines 400, 405, 410, and 428 by 19%." | [T4012, ch. 4][t4012-ch4] |
| **Part I tax**: lines 550 to 700 | Line 550: "The basic rate of Part I (part 1) tax is 38% of taxable income." Line 608: "The federal tax abatement is equal to 10% of taxable income earned in the year in a Canadian province or territory." The SBD from line 430. Line 638, the general tax reduction for a CCPC, calculated "on page 5". Line 700: Part I tax payable, "at amount N of page 7" | [T4012, ch. 7][t4012-ch7]; [T4012, ch. 8][t4012-ch8] |
| Provincial or territorial tax (line 760) | The lower rate on income eligible for the SBD and the higher rate on the rest, prorated by days if a rate changes during the year: "If the rate changes during the tax year, you have to base your calculation on the number of days in the year that each rate is in effect." | [corporation tax rates][rates]; [scope note](./research/scope.md#provincial-and-territorial-tax) |
| Summary and balance owing | Instalments paid (entered by the user) and the balance owing or refund. Line numbers to be confirmed by the line-inventory task. Due dates: filing six months after year-end; balance of tax two months after year-end, or three for some CCPCs that claim the SBD | [scope note](./research/scope.md#deadlines) |
| **Schedule 8** (capital cost allowance), *last MVP step* | CCA for a few common classes. The rules depend on dates: for the accelerated investment incentive, property must be acquired "after November 20, 2018" and "available for use before 2028", and "A phase-out period begins for property that becomes available for use after 2023." | [Accelerated investment incentive][aii]; [T4012, ch. 3][t4012-ch3] |

**A built-in cross-check.** The CRA states the federal result in net rates: "38% of your taxable income, 28% after the federal tax abatement", a net 15% after the general tax reduction, and a net 9% on income eligible for the SBD ([corporation tax rates][rates]). For the MVP profile, federal Part I tax should therefore come to 9% of SBD-eligible income plus 15% of the rest. The engine computes the lines one by one and the tests check them against this total (see [section 7](#7-testing)). The general tax reduction's own rate was not in the guide text read, so it is left to the line-inventory task rather than inferred from these figures.

**Decision for Will 3 (CCA).** *Recommended: include Schedule 8 as the last MVP step, for a few common classes.* Almost every operating business owns some equipment, so a T2 without CCA is incomplete for most users. But the date-dependent rules above make it the largest single piece of the MVP, so it comes after everything else works. The alternative is to defer it and let users enter CCA from their own calculation, which would break the "every number is traceable" goal for that line. *(Decided 2026-12-18: Schedule 8 is in the MVP.)*

**Decision for Will 4 (tax year).** *Recommended: tax years ending in 2026*, which are filed in 2027 (due six months after year-end; [scope note](./research/scope.md#deadlines)). Build first against the 2025 guide, the latest read, and update when the CRA publishes the 2026 edition. Because rates are dated data, earlier years can be added later for testing against past returns. *(Decided 2026-12-18: tax years ending in 2026.)*

---

## 3. Design: calculation separate from output

All three research notes point the same way: keep the tax calculation, the mapping to forms, and the output apart ([prior-art note, section 7](./research/prior-art.md#7-implications-for-taxeroo)). This matters more now that certification is planned: the format of the CRA's `.cor` e-file is not published on any CRA page read ([certification note](./research/certification.md#corporation-internet-filing-t2)), so the engine has to be ready for an output format nobody on the project has seen.

### Layers

*(2026-12-18: layers 1 to 4 are implemented in `src/taxeroo/inputs.py`, `src/taxeroo/engine.py` and `src/taxeroo/data_files.py`.)*

1. **Input** (section 4): the return file and trial balance, parsed and validated into typed records. Nothing downstream reads files.
2. **Rules.** Every T2 and schedule line in scope is a named rule, for example `t2.line_430`. Each rule has:
   - a formula over other lines and inputs;
   - its source: document, edition, section and URL;
   - the tax years it applies to.
   A rule can be *not applicable* (the schedule isn't needed) or *missing input* (the user hasn't answered something). The engine reports both rather than treating them as zero. This is the idea behind the IRS Direct File "Fact Graph", which "is designed to reason about incomplete information, such as a partially completed tax return" ([prior-art note](./research/prior-art.md#irs-direct-file-and-the-fact-graph)). Taxeroo would write its own; the Direct File code's licence outside the US is unconfirmed.
3. **Parameters** in `data/`: every rate, threshold and limit is a dated value with its source, as in PolicyEngine's parameter files ([prior-art note](./research/prior-art.md#policyengine-canada)). For example, the Ontario lower rate:

   ```toml
   # data/ca-on/small_business_rate.toml (illustrative layout)
   description = "Ontario lower rate of corporate income tax"
   unit = "fraction"

   [[values]]
   effective = 2026-07-01
   value = 0.022
   source = "https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/corporations/corporation-tax-rates.html"
   quote = "Reduced from 3.2%, effective July 1, 2026"
   accessed = 2026-12-17
   ```

   The earlier 3.2% value needs its own start date and source before it is added. The engine prorates by days when a value changes during the tax year, as the CRA requires ([corporation tax rates][rates]).
4. **Trace.** Every computed amount keeps the rule, inputs and parameter values that produced it, so the worksheet can show how each number was reached.
5. **Form maps**, one per form edition: from rule names to T2 line numbers and GIFI codes now, and later to PDF field names and e-file records. canadian-income-tax keeps its PDF field map apart from its calculations, which keeps a yearly PDF change from touching the tax rules ([prior-art note](./research/prior-art.md#what-taxeroo-can-reuse-or-learn)).
6. **Renderers**: the worksheet, the GIFI file and JSON for the MVP (section 5); filled CRA PDFs and an e-file later. A renderer reads the trace and a form map, never the rules.

### Money and rounding

- Amounts are exact decimals, never binary floating point. Python's `decimal` module does this, and the standard TOML reader can parse numbers straight to it (`tomllib.load(f, parse_float=decimal.Decimal)`, checked on Python 3.13 on 2026-12-17).
- GIFI amounts are whole dollars: "Report your financial statement amounts in actual dollars. Do **not** report cents", for example $10,500.75 is reported as 10501 ([RC4088][rc4088]).
- The rounding rules for T2 lines were not found in the pages read. Rounding is therefore done in the form maps, each with its own citation, never inside a rule. Rounding each GIFI item separately can leave totals that no longer add up; the GIFI task decides how to handle that, citing RC4088. *(2026-12-18: decided in [`data/gifi/README.md`](../data/gifi/README.md): add accounts first, round each item once, build totals from rounded items, and fix any imbalance by largest remainder, shown in the worksheet. The line inventory found no rounding rule for T2 lines either: [t2-lines.md, section 1](./research/t2-lines.md#1-return-wide-rules).)*

---

## 4. Input

Two files per return. Both are plain text, so they can be kept in version control and reviewed. *(2026-12-18: implemented; the settled format is in [`input-format.md`](./input-format.md), with a fictional example in `examples/nunavut-services/`.)*

**`return.toml`**: the facts that are not in the books.

```toml
# Illustrative only. Field names are settled by the input-format task.
[corporation]
name = "Example Widgets Ltd."      # fictional
business_number = "000000000RC0001" # fictional
jurisdiction = "ON"

[tax_year]
start = 2026-01-01
end = 2026-12-31

[status]
ccpc_throughout_year = true
associated_or_related = false

[[shareholders]]                   # Schedule 50
name = "Shareholder A"             # fictional
common_shares_percent = 100

[[schedule1.adjustments]]
kind = "meals_and_entertainment"
amount = 2400.00
note = "Client meals, account 6420"

[payments]
instalments = 0.00
```

**`trial-balance.csv`**: one row per account, with the user's GIFI code for it. Columns: account number, account name, GIFI code, closing balance (debits positive, credits negative). Choosing the code is the user's judgment; RC4088 says to "select the most appropriate item" and, if none fits, "select the generic item" ([RC4088][rc4088]). Taxeroo checks that each code exists and that the required totals can be built.

Why these formats:

- Every bookkeeping package can export a trial balance, so a CSV is the smallest common step. Importers for GnuCash, Wave and QuickBooks (already under Later in `NIGHTLY.md`) only need to produce this CSV.
- TOML has dates and exact numbers, no implicit type guessing, and a reader in Python's standard library (`tomllib`). YAML would also work; the same format is proposed for `data/` so contributors learn one.

---

## 5. Output

Nothing in the MVP is filed with the CRA. The output is what a person needs to check the return and enter it into certified software, which a CCPC must use to file ([scope note](./research/scope.md#key-finding-most-corporations-must-now-file-the-t2-electronically)).

1. **Review worksheet** (HTML, printable to PDF). Every T2 and schedule line in scope, in T2 order, with its amount, its calculation and its source. For example (fictional figures):

   | Line | Description | Amount | How it was calculated | Source |
   |---|---|---|---|---|
   | 430 | Small business deduction | 33,250 | 19% × least of line 400 (180,000), line 405 (175,000), line 410 (500,000), line 428 (500,000) = 19% × 175,000 | T4012 (2025), ch. 4, line 430 |

   It also shows the schedules that apply, the inputs used, any missing answers, and the due dates. Every page is marked "Working paper: not a CRA form. Do not file."
2. **GIFI file** for import into certified software, so the financial statements need not be retyped. Help pages for two commercial T2 products say they import GIFI from a file: TaxCycle "can import the amount in General Index of Financial Information (GIFI) format from a file with a GFI, CSV or TXT extension" ([TaxCycle, third-party][taxcycle-gifi]), and Intuit's page says "The .gfi file is a standard format" ([Intuit, third-party][intuit-gifi]). Neither page gives the file layout, so the export task has to find a documented one before promising this. Whether these two products are on the CRA's certified list was not checked.
3. **JSON** of every computed line with its trace, for tests and for later renderers.

**No filled CRA T2 PDF in the MVP.** Three reasons:

- A CCPC under the e-filing mandate that files on paper is charged the $1,000 penalty ([scope note](./research/scope.md#key-finding-most-corporations-must-now-file-the-t2-electronically)), so a printed T2 would not be filed.
- It is still open whether software that fills the CRA's unmodified T2 PDF needs approval under IC97-2. That circular says "All software developers, tax professionals and individuals who create a program to print forms ... must obtain approval from CRA to generate the forms", and that "Customized forms must be a likeness of the latest version" ([certification note](./research/certification.md#for-corporations-outside-the-mandate-including-npos)). IC97-2 could not be re-read tonight (the fetch was blocked).
- Paper T2s matter for the non-profit milestone, where filing on paper is allowed. The form-map layer means a PDF renderer can be added then.

**Why the worksheet should be outside IC97-2 (an inference, not confirmed):** it does not look like a CRA form and is not filed. RC4088 treats such material as working papers: "you need to keep the working papers ... do **not** submit them when filing your return" ([RC4088][rc4088]). The open item in the certification note stays open until IC97-2 is read again with this question in mind.

---

## 6. Tech stack

### What the choice has to satisfy

- **Relicensable core.** Every dependency that ships with Taxeroo must be permissive or public domain (`NIGHTLY.md`, Rules). Test-only tools that are not distributed matter less but are listed anyway.
- **Exact decimal arithmetic** for money.
- **Runs locally.** Tax data stays on the user's machine; no server is needed.
- **Readable by contributors** who know accounting better than programming.
- **Test runner, linting and CI on GitHub Actions** (project skeleton task).

### Recommendation: Python

| Role | Tool | Licence (from the package's own metadata, checked 2026-12-17) |
|---|---|---|
| Language | Python 3.12 or later | [PSF License Version 2][python-license] (permissive), from the `LICENSE.txt` shipped with Python 3.13. `decimal`, `tomllib`, `csv`, `json` and `dataclasses` are in the standard library |
| Tests | [pytest][pypi-pytest] 9.2.0 | MIT |
| Lint and format | [Ruff][pypi-ruff] 0.17.8 | MIT |
| Type checking | [mypy][pypi-mypy] 2.5.0 | MIT |
| Worksheet templates | [Jinja2][pypi-jinja2] 3.1.6 | BSD (3-clause licence text) |
| PDF form filling, later | [pypdf][pypi-pypdf] 7.4.1 | BSD-3-Clause |
| Property-based tests, optional | [Hypothesis][pypi-hypothesis] 6.177.1 | MPL-2.0: file-level copyleft. Acceptable as a test-only tool that never ships; Will may prefer to avoid it |
| **Avoid** | [PyMuPDF][pypi-pymupdf] 2.2 | "Dual Licensed - GNU AFFERO GPL 3.0 or Artifex Commercial License": would break the relicensing option |

The project skeleton records each dependency's licence again when it adds it. `pdftk`, which canadian-income-tax uses ([prior-art note](./research/prior-art.md#how-it-works)), is GPL software and should not be a core dependency for the same reason.

Why Python: decimal arithmetic and TOML are built in; the Canadian projects closest to this kind of work (PolicyEngine Canada, t4127-engine) are in Python ([prior-art note](./research/prior-art.md#3-other-canadian-open-source-work)); and it is the language accountants who code are most likely to know. Its weakness is distribution: users need Python installed. A later desktop or web interface can sit on top of the same core.

### Alternatives

- **TypeScript.** Could run entirely in the browser, so nothing is installed and nothing leaves the machine. But JavaScript numbers are binary floating point, so every amount would go through a decimal library, and type checks only exist at compile time.
- **Rust.** Strong types and fast, can compile to WebAssembly for a browser version. Fewer likely contributors, and slower to write rules in.
- **Haskell**, as in canadian-income-tax. Its code is GPL, so under the relicensing rule it could only be a separate module anyway ([prior-art note](./research/prior-art.md#6-licence-compatibility-with-taxeroo)). Little reason to share its language.

**Decision for Will 5 (stack and formats).** *Recommended: Python, with TOML for the return file and the `data/` parameter files, and a trial-balance CSV.* *(Decided 2026-12-18: Python and these formats, as recommended. Will is open to suggestions on the language.)*

---

## 7. Testing

Every calculation gets tests, using CRA worked examples where they exist (`NIGHTLY.md`, Rules). For the MVP lines they mostly don't: no worked examples were found on the small business deduction page ([T4012, ch. 4][t4012-ch4]) or in the part of the Part I tax chapter read ([T4012, ch. 7][t4012-ch7]). So the tests come from four places:

1. **Rule tests.** Each rule is tested on its own, with the expected value worked out by hand and the source quoted in the test.
2. **Invariants from the CRA's net rates.** For the MVP profile, federal Part I tax should equal 9% of SBD-eligible income plus 15% of the rest ([corporation tax rates][rates]). This is checked across many generated returns, including years shorter than 51 weeks and income above the $500,000 limit.
3. **GIFI validity checks** from RC4088's list of required items, plus a check that assets equal liabilities plus equity in the balance sheet ([RC4088][rc4088]).
4. **End-to-end fictional returns.** A few complete returns for fictional corporations, each worked by hand line by line with citations, then reviewed separately before they become regression tests. Never real taxpayer data.

**Decision for Will 6 (cross-checking).** *Question:* can Will, or someone he knows, run the fictional test returns through CRA-certified T2 software, for example a free trial or an accountant's copy? Comparing results with a certified product is the strongest check available, since the CRA publishes few worked examples for these lines. The certified product's results would be recorded only as expected figures for fictional data, and only if its licence allows that use. *(2026-12-18: Will expects to be able to do this eventually.)*

---

## 8. Build plan

The build tasks are added to `NIGHTLY.md` under Up next, in this order. Each is sized for about one session.

1. **T2 line inventory**: every line in the MVP profile with its source, filling the gaps found tonight.
2. **Project skeleton** (existing task; decisions 4–5 answered on 2026-12-18).
3. **GIFI table** from RC4088 Appendix A, with validity checks.
4. **Input format**: parse and validate `return.toml` and `trial-balance.csv`, with a fictional example.
5. **Engine core**: rules, dated parameters with proration by days, missing-input handling, trace.
6. **GIFI Schedules 100, 125 and 141.**
7. **Schedules 1 and 7.**
8. **Federal Part I tax**: lines 300–360, 400–430, 550–700.
9. **Nunavut territorial tax** (decision 2).
10. **Schedule 50.**
11. **Outputs**: worksheet, JSON, and the GIFI file if a documented layout is found.
12. **Schedule 8 (CCA)** (decision 3).
13. **End-to-end fictional returns** and a certified-software cross-check (decision 6).

When this is done, Taxeroo produces a complete, checked return for the simplest taxable CCPC, and the next milestones (investment income, losses, non-profits on paper, a second jurisdiction) extend it without changing its structure.

---

## Open items

*(2026-12-18: the T2 line inventory, [`research/t2-lines.md`](./research/t2-lines.md), answers the first four items as far as the guide allows. Its own "Open items" list what is left, mainly the CRA PDF forms, which the fetch tool cannot read.)*

- **The general tax reduction (line 638):** the guide says to calculate it "on page 5" ([T4012, ch. 7][t4012-ch7]); that calculation and its rate were not in the text read. *(2026-12-18: the rate is 13%, on taxable income taxed at 38% and not eligible for the SBD. The page 5 formula itself is still unread; see [t2-lines.md, section 5](./research/t2-lines.md#5-part-i-tax-lines-550-to-700).)*
- **Schedule 1 line numbers** for the common additions and deductions: the guide's chapter says lines "101 to 132 and 401 to 418" hold "the most common additions and subtractions" but the individual lines were not read word for word ([T4012, ch. 3][t4012-ch3]). *(2026-12-18: the guide does not give them; they are on the Schedule 1 form, which could not be read. See [t2-lines.md, section 2](./research/t2-lines.md#2-schedule-1-net-income-for-tax-purposes).)*
- **The summary section** after line 700 (instalments, balance owing, refund) and the rounding rule for T2 lines. *(2026-12-18: lines 700 to 999 are in [t2-lines.md, section 7](./research/t2-lines.md#7-summary-lines-after-700). No rounding rule for T2 lines was found; see [section 1](./research/t2-lines.md#1-return-wide-rules).)*
- **Provincial and territorial tax for a single jurisdiction**: the provincial section of [T4012, ch. 8][t4012-ch8] was only read in summary tonight. It reportedly names Schedule 500 for Ontario and no separate schedule for Nunavut; neither is confirmed. Since Nunavut is now the first jurisdiction, the Nunavut part comes first. *(2026-12-18: a Nunavut-only corporation with no territorial credits doesn't need Schedule 5 and enters the tax on line 760. Schedule 481 is an optional Nunavut worksheet. Rates are 3% (since July 1, 2019) and 12%. See [t2-lines.md, section 6](./research/t2-lines.md#6-nunavut-territorial-tax).)*
- **IC97-2 and the worksheet**: whether a non-filed review worksheet, or a filled copy of the CRA's own T2 PDF, falls under IC97-2 ([certification note](./research/certification.md#open-items-to-verify)).
- **A documented GIFI import layout** (`.gfi` or CSV) accepted by certified software, and whether TaxCycle and Intuit's T2 products are on the CRA's certified list. *(2026-12-18: none found; see [`research/gifi-import.md`](./research/gifi-import.md) and the question in `NIGHTLY.md`.)*
- **Schedule 8 rules for 2026**: the accelerated investment incentive page was read only in part, and any changes proposed after its last update (2025-07-21) were not checked ([Accelerated investment incentive][aii]). *(2026-12-18: property acquired from 2025 is "reaccelerated investment incentive property", with its own factors in Reg. 1100(2); see [t2-lines.md, section 8](./research/t2-lines.md#8-schedule-8-capital-cost-allowance).)*

## Sources

All pages were read on 2026-12-17, some from cached copies taken between 2026-10 and 2026-12. "Date" is the page's "Date modified" for canada.ca pages, and the update or publication date for others. Research-note links point to facts read in earlier sessions.

| Key | Page | Edition / applies to | Date |
|---|---|---|---|
| t4012-ch2 | [T4012 T2 Guide – Chapter 2: Page 2 of the T2 return][t4012-ch2] | 2025 guide; Schedule 50 section not read word for word | 2026-05-28 |
| t4012-ch3 | [T4012 T2 Guide – Chapter 3: Page 3 of the T2 return][t4012-ch3] | 2025 guide; partly read in summary | 2026-05-28 |
| t4012-ch4 | [T4012 T2 Guide – Chapter 4: Page 4 of the T2 return][t4012-ch4] | 2025 guide | 2026-05-28 |
| t4012-ch7 | [T4012 T2 Guide – Chapter 7: Page 8 of the T2 return][t4012-ch7] | 2025 guide; first part read word for word | 2026-05-28 |
| t4012-ch8 | [T4012 T2 Guide – Chapter 8: Page 9 of the T2 return][t4012-ch8] | 2025 guide; provincial section read only in summary | 2026-05-28 |
| rates | [Corporation tax rates][rates] | Current federal, provincial and territorial rates | 2026-10-21 |
| sch50 | [T2SCH50 Shareholder Information (form page)][sch50] | Form version 19e | 2020-01-31 |
| rc4088 | [RC4088 General Index of Financial Information (GIFI)][rc4088] | RC4088(E) Rev. 23; first part read word for word | 2023-08-23 |
| aii | [Accelerated investment incentive][aii] | Current; most of the page read word for word | 2025-07-21 |
| taxcycle-gifi | [TaxCycle: Import GIFI from a File (third-party)][taxcycle-gifi] | Vendor help page | Updated 2025-07-15 |
| intuit-gifi | [Intuit: How to use GIFI Import in Pro Tax (third-party)][intuit-gifi] | Vendor help page | Published 2026-04-02 |
| python-license | [Python: History and License][python-license] | Same text as `LICENSE.txt` in Python 3.13, read locally | Checked 2026-12-17 |
| pypi-* | PyPI project pages for [pytest][pypi-pytest], [Ruff][pypi-ruff], [mypy][pypi-mypy], [Jinja2][pypi-jinja2], [pypdf][pypi-pypdf], [Hypothesis][pypi-hypothesis], [PyMuPDF][pypi-pymupdf] | Licences read from each package's wheel metadata (versions in [section 6](#6-tech-stack)) | Checked 2026-12-17 |

[t4012-ch2]: https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/t4012/t2-corporation-income-tax-guide-chapter-2-page-2-t2-return.html
[t4012-ch3]: https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/t4012/t2-corporation-income-tax-guide-chapter-3-page-3-t2-return.html
[t2-cch]: https://www.cchwebsites.com/content/pdf/tax_forms/ca/en/t2_en.pdf
[t4012-ch4]: https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/t4012/t2-corporation-income-tax-guide-chapter-4-page-4-t2-return.html
[t4012-ch7]: https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/t4012/t2-corporation-income-tax-guide-chapter-7-page-8-t2-return.html
[t4012-ch8]: https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/t4012/t2-corporation-income-tax-guide-chapter-8-page-9-t2-return.html
[rates]: https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/corporations/corporation-tax-rates.html
[sch50]: https://www.canada.ca/en/revenue-agency/services/forms-publications/forms/t2sch50.html
[rc4088]: https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/rc4088/general-index-financial-information-gifi.html
[aii]: https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/sole-proprietorships-partnerships/report-business-income-expenses/claiming-capital-cost-allowance/accelerated-investment-incentive.html
[taxcycle-gifi]: https://www.taxcycle.com/documentation/data-import/gifi-import
[intuit-gifi]: https://quickbooks.intuit.com/learn-support/en-ca/help-article/accountant-reports/use-gifi-import-pro-tax/L4CdWQNLb_CA_en_CA
[python-license]: https://docs.python.org/3/license.html
[pypi-pytest]: https://pypi.org/project/pytest/
[pypi-ruff]: https://pypi.org/project/ruff/
[pypi-mypy]: https://pypi.org/project/mypy/
[pypi-jinja2]: https://pypi.org/project/Jinja2/
[pypi-pypdf]: https://pypi.org/project/pypdf/
[pypi-hypothesis]: https://pypi.org/project/hypothesis/
[pypi-pymupdf]: https://pypi.org/project/PyMuPDF/
