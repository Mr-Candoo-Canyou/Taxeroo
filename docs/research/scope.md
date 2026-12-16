# Scope: what a small Canadian corporation or non-profit files federally

Research note, written 2026-12-11. It covers the federal returns a small Canadian corporation, non-profit organization (NPO) or registered charity typically files each year: who must file, when, whether paper is allowed, and what electronic filing requires.

**How to read this note**

- Every statement links to the CRA page it comes from. The [Sources](#sources) table at the end gives each page's edition or tax year and its "Date modified".
- Rules change every year. Re-check a source before turning any statement here into code or data.
- Where the CRA pages disagree, or a point could not be confirmed, the note says so. Those points are collected under [Open items to verify](#open-items-to-verify).
- This is research for building software. It is not tax advice.

## Summary

| Return | Who files | Deadline | Paper allowed? | Electronic filing |
|---|---|---|---|---|
| **T2** corporation income tax return | Every resident corporation, including NPOs and inactive corporations. Exceptions: tax-exempt Crown corporations, Hutterite colonies, registered charities ([who files][t2-who]) | 6 months after the tax year-end; balance of tax due 2 months after year-end (3 months for some CCPCs) ([T4012][t4012-start]) | Only for corporations outside the e-filing mandate ([T2 overview][t2-overview]) | **Mandatory for tax years starting after 2023** for all corporations except insurers, non-residents, functional-currency reporters and corporations exempt from tax under section 149. CRA-certified software required; $1,000 penalty ([T2 overview][t2-overview]) |
| **GIFI** financial statement schedules (100, 125, 141…) | Part of the T2: all corporations except insurance corporations ([RC4088][rc4088]) | With the T2 | Yes, with a paper T2 ([RC4088][rc4088]) | Sent inside the electronic T2 ([RC4088][rc4088]) |
| **T1044** NPO information return | NPOs under paragraph 149(1)(l) with more than $10,000 of investment income, more than $200,000 of assets, or a previous T1044 ([T4117][t4117]) | 6 months after fiscal period end ([T4117][t4117]) | Yes: mailed to the Jonquière Tax Centre ([T4117][t4117]) | No electronic option found on CRA pages ([T1044 form][t1044-form], [T4117][t4117]) |
| **T3010** registered charity information return | Every registered charity, every year ([T4033][t4033]) | 6 months after fiscal period end ([when to file][t3010-when]) | Yes, by mail ([how to file][t3010-how]) | Through the charity's CRA account; the CRA aims to have all T3010s filed online from 2027 ([filing a T3010][t3010-filing]) |
| **GST/HST** return | Registrants. Registration is required above the $30,000 small-supplier threshold ($50,000 for public service bodies) ([Memo 2-2][gst-mem-2-2]) | 1 month after each monthly or quarterly period; 3 months after year-end for most annual filers ([deadlines][gst-deadlines]) | Only for charities, selected listed financial institutions and case-by-case exemptions ([deadlines][gst-deadlines]) | Mandatory for all other registrants since 2024; $100 penalty, then $250 ([2024 tax tip][gst-tip-2024]) |
| **T4** slips and summary | Employers paying salary, wages, benefits and similar remuneration ([RC4120][rc4120]) | Last day of February after the calendar year; same date for giving slips to employees ([when to file][slips-when], [distribute slips][slips-distribute]) | 5 slips or fewer ([how to file][slips-how]) | Mandatory for more than 5 slips of a type since January 1, 2024 ([how to file][slips-how]) |
| **T5** slips and summary | Payers of dividends, interest, royalties and similar investment income to Canadian residents ([T4015][t4015]) | Last day of February after the calendar year; same date for giving slips to recipients ([T5 due date][t5-date], [distributing T5 slips][t5-distribute]) | 5 slips or fewer ([T5 filing methods][t5-methods]) | Mandatory for more than 5 slips ([T5 filing methods][t5-methods]) |

### Key finding: most corporations must now file the T2 electronically

`NIGHTLY.md` stated that only corporations with more than $1 million in gross revenue must e-file. That was the rule described in a 2022 CRA tax tip ([2022 tax tip][t2-tip-2022]). It has since changed:

- "For tax years starting after 2023, all corporations have to file their T2 Corporation Income Tax Return electronically", except insurance corporations, non-resident corporations, corporations reporting in functional currency, and "corporations that are exempt from tax payable under section 149 of the Income Tax Act" ([T2 overview][t2-overview]).
- The 2025 T2 guide says plainly that "CCPCs (Canadian-controlled private corporations) must file their return electronically" ([T4012, Before you start][t4012-start]).
- A corporation that is required to file electronically and does not is charged a $1,000 penalty ([T2 overview][t2-overview]). The guide cites subsection 150.1(2.1) of the Income Tax Act and Regulation 205.1(2) for the requirement ([T4012, Before you start][t4012-start]; [avoiding penalties][t2-penalties]).
- The printable T2 bar code return does not get around this: "T2 bar code returns are paper returns, and taxpayers will be charged the mandatory electronic filing penalty" ([T4012, Before you start][t4012-start]).
- Electronic filing requires "CRA (Canada Revenue Agency)-approved software that has been certified for Corporation Internet Filing" ([T4012, Before you start][t4012-start]).

So a typical small for-profit corporation can no longer file a paper T2 produced by uncertified software without a penalty. What this means for Taxeroo is discussed under [Implications for Taxeroo](#implications-for-taxeroo).

---

## 1. T2 Corporation Income Tax Return

### Who must file

- Resident corporations "have to file a T2 return for every tax year, even if there is no tax payable" ([who files][t2-who]).
- This includes non-profit organizations, tax-exempt corporations and inactive corporations ([T2 overview][t2-overview]; [T4012, Before you start][t4012-start]).
- The only exceptions are tax-exempt Crown corporations, Hutterite colonies, and "corporations that were registered charities throughout the year" ([who files][t2-who]).
- A non-resident corporation must file in the situations listed on the CRA's [who files][t2-who] page.
- A corporation must file within three years after the end of a tax year to receive a refund for that year ([T4012, Before you start][t4012-start]).

### Deadlines

- **Filing:** "File your return within six months of the end of each tax year" ([T4012, Before you start][t4012-start]).
  - If the tax year ends on the last day of a month, the return is due on the last day of the sixth month after the year-end. Otherwise it is due on the same day of the sixth month. The guide's examples include March 31 → September 30, August 31 → February 28, and September 23 → March 23 ([T4012, Before you start][t4012-start]).
  - If the due date falls on a Saturday, Sunday or public holiday, the return is on time if the CRA receives it, or it is postmarked, on or before the next business day ([T4012, Before you start][t4012-start]).
- **Balance of tax:** generally "due two months after the end of the tax year" ([T4012, Before you start][t4012-start]). It is due three months after year-end when the corporation is a CCPC throughout the year, claims the small business deduction (for that year or the previous one), and its taxable income for the previous year (or its associated group's) does not exceed its business limit ([T4012, Before you start][t4012-start]; also [2027 deadlines fact sheet][deadlines-2027]).
- **Late-filing penalty:** 5% of the unpaid tax at the filing deadline, plus an additional amount for each complete month the return is late, up to 12 months ([avoiding penalties][t2-penalties]).

### Paper filing

- Allowed only for corporations outside the electronic filing mandate (see the key finding above; [T2 overview][t2-overview]).
- The CRA says that if you cannot file electronically, you can print the T2 bar code return and mail it, but a mandatory e-filer that does so is still charged the penalty ([T4012, Before you start][t4012-start]). Faxed returns are not accepted ([T4012, Before you start][t4012-start]).
- Paper returns go to the Winnipeg, Atlantic (Summerside) or Sudbury tax centre, depending on where the corporation is located. Returns from non-resident corporations are assessed by the Sudbury Tax Centre ([where to send a T2][t2-where]).
- The T2 form is available as a fillable PDF ([T2 form page][t2-form]).

### Electronic filing requirements

- Software must be certified by the CRA for Corporation Internet Filing ([T4012, Before you start][t4012-start]). The Corporation Internet Filing service itself is free ([about Corporation Internet Filing][cif-about]).
- Ways to transmit ([T4012, Before you start][t4012-start]; [about Corporation Internet Filing][cif-about]):
  - through the Corporation Internet Filing service, using a Web Access Code (generally used when filing for one corporation) or an EFILE number and password (generally used by tax professionals filing for several corporations);
  - through "Transmit a return" in My Business Account (business owners) or Represent a Client (authorized representatives and employees), without a web access code.
- If a return is filed through an electronic transmitter, the corporation authorizes the transmitter on Form T183CORP for each tax year. The form is kept, not sent to the CRA, and since June 22, 2023 it may be signed electronically ([T4012, Before you start][t4012-start]).
- Paper copies should not be sent for returns filed over the Internet ([T2 overview][t2-overview]).

### Provincial and territorial tax

- "Quebec and Alberta administer their own corporation income tax systems." Corporations that earn income there "have to file separate provincial corporation income tax returns" ([T4012, chapter 8][t4012-ch8]). The T2 serves as the federal, provincial and territorial return everywhere else ([T2 form page][t2-form]).
- For the other provinces and territories, the CRA administers the tax. Schedule 5, *Tax Calculation Supplementary – Corporations*, must be completed when the corporation has a permanent establishment in more than one jurisdiction, claims provincial credits, or owes other taxes. Otherwise provincial or territorial tax goes directly on line 760 ([T4012, chapter 8][t4012-ch8]).

### T2 Short Return

- The CRA still lists the T2 Short Return: "a two-page return plus one schedule" ([T2 overview][t2-overview]), the schedule being Schedule 1 ([T4012, Before you start][t4012-start]).
- It can be used by a corporation that is a CCPC throughout the tax year with nil net income or a loss, or that is exempt from tax under section 149, if it meets further conditions listed in the guide. A filer of the T2 Short may also need Schedules 8 and 50 ([T4012, Before you start][t4012-start]).
- Whether the T2 Short can be filed on paper by a corporation subject to the e-filing mandate is not stated on the pages read (see [open items](#open-items-to-verify)).

### Common schedules

Schedule names are from the 2025 T2 guide's list of schedules ([T4012, appendices][t4012-app]). The guide says: "If you respond yes to any of the questions on these pages, attach to your T2 return the schedule that applies" ([T4012, chapter 2][t4012-ch2]). Conditions are given below only where they were confirmed word for word.

| Schedule | Name | When it's needed |
|---|---|---|
| 1 | Net Income (Loss) for Income Tax Purposes | Part of the T2 Short Return ([T4012, Before you start][t4012-start]); detailed triggers not yet extracted |
| 3 | Dividends Received, Taxable Dividends Paid, and Part IV Tax Calculation | Not yet extracted |
| 4 | Corporation Loss Continuity and Application | Not yet extracted |
| 5 | Tax Calculation Supplementary – Corporations | See [provincial tax](#provincial-and-territorial-tax) ([T4012, chapter 8][t4012-ch8]) |
| 6 | Summary of Dispositions of Capital Property | Not yet extracted |
| 7 | Aggregate Investment Income and Income Eligible for the Small Business Deduction | Not yet extracted |
| 8 | Capital Cost Allowance (CCA) | Not yet extracted |
| 9 | Related and Associated Corporations | "if the corporation is related to or associated with at least one other corporation" ([T4012, chapter 2][t4012-ch2]) |
| 11 | Transactions with Shareholders, Officers, or Employees | "if the corporation had transactions with shareholders, officers, or employees" ([T4012, chapter 2][t4012-ch2]) |
| 23 | Agreement Among Associated Canadian-Controlled Private Corporations to Allocate the Business Limit | "All CCPC[s] that are associated have to file Schedule 23" ([T4012, chapter 2][t4012-ch2]) |
| 24 | First-Time Filer After Incorporation, Amalgamation, or Winding-up of a Subsidiary into a Parent | Not yet extracted |
| 50 | Shareholder Information | To verify: the relevant part of [T4012, chapter 2][t4012-ch2] was only read in summary |
| 53 | General Rate Income Pool (GRIP) Calculation | Not yet extracted |
| 88 | Internet Business Activities | To verify: as for Schedule 50 |
| 100, 101, 125, 140, 141 | GIFI schedules | See [GIFI](#2-gifi-general-index-of-financial-information) |

The appendices list many more schedules, including provincial ones ([T4012, appendices][t4012-app]).

---

## 2. GIFI (General Index of Financial Information)

- GIFI is "an extensive list of financial statement items where each item has a unique code" ([RC4088][rc4088]). Financial statement information must be included with a T2 return, and "All corporations (except for insurance corporations) can file using the GIFI" ([RC4088][rc4088]). Insurance corporations send a copy of their financial statements with the T2 instead ([RC4088][rc4088]).
- GIFI is used "for both paper- and Internet-filed returns" ([RC4088][rc4088]).
- The GIFI schedules ([RC4088][rc4088]; [T4012, chapter 2][t4012-ch2]):
  - **Schedule 100**, Balance Sheet Information: the financial position at the end of the tax year.
  - **Schedule 101**, Opening Balance Sheet Information: for the first return of a new corporation.
  - **Schedule 125**, Income Statement Information: income and expenses for the tax year.
  - **Schedule 140**, Summary Statement: needed when submitting supplementary income statements.
  - **Schedule 141**, General Index of Financial Information (GIFI) – Additional Information: questions about who prepared the financial statements ([T4012, appendices][t4012-app] for the name).
- Notes to the financial statements and the auditor's or accountant's report must be included if they were prepared: in text format in an electronic transmission, or as a paper copy with a paper return ([RC4088][rc4088]). The financial statements themselves are not sent when GIFI schedules are used ([RC4088][rc4088]).
- Inactive corporations "do not have to attach schedules 100, 125, and 141" ([T4012, chapter 2][t4012-ch2]).
- Amounts are reported in actual dollars, not thousands or millions ([RC4088][rc4088]).
- Form T1178, *GIFI-Short*, is available to a corporation that "has both gross revenue and assets of less than one million dollars each" and does not use return preparation software. Insurance corporations cannot use it ([RC4088][rc4088]).

---

## 3. T1044 Non-Profit Organization (NPO) Information Return

### Who must file

An organization described in paragraph 149(1)(l) of the Income Tax Act (or certain agricultural organizations, boards of trade and chambers of commerce under 149(1)(e)) must file a T1044 for a fiscal period if any of these applies ([T4117][t4117]):

- it received, or was entitled to receive, taxable dividends, interest, rentals or royalties "totalling more than $10,000 in the fiscal period";
- "the total assets of the organization were more than $200,000 at the end of the immediately preceding fiscal period";
- "it had to file an NPO … information return for a previous fiscal period". Once an NPO has had to file, it files for every later period while it remains an NPO ([T4117][t4117]).

Registered charities, registered Canadian amateur athletic associations, registered national arts service organizations and certain low-cost housing corporations for the aged are excluded ([T4117][t4117]).

### Other returns an NPO may need

- An NPO that is a corporation "generally has to file a T2" as well ([T4117][t4117]). The CRA lists NPOs among the corporations that must file a T2 ([T2 overview][t2-overview]).
- If an NPO's main purpose is to provide dining, recreational or sporting facilities, its property is deemed held by a trust and a T3 return must be filed ([T4117][t4117]).
- An NPO "cannot issue tax receipts for donations or membership fees" ([T4117][t4117]); it is not a qualified donee and is not registered with the CRA ([NPO vs charity][npo-vs-charity]).
- The guide says an NPO "does not have to include financial statements" with the T1044 ([T4117][t4117]).

### Deadline and penalties

- Due "no later than six months after the end of its fiscal period" ([T4117][t4117]). No weekend rule is stated on the pages read.
- Late-filing penalty: $25 per day, minimum $100, maximum $2,500 for each failure to file ([T4117][t4117]).

### Paper and electronic filing

- Paper: mailed to the Jonquière Tax Centre, T1044 Program ([T4117][t4117]). The form is offered as a fillable PDF and a print PDF ([T1044 form][t1044-form]).
- Electronic: no electronic filing option is mentioned on the CRA pages read ([T1044 form][t1044-form]; [T4117][t4117]). A commercial tax-software vendor's help page says the T1044 "is not transmitted with the T2 and must be printed and mailed to the CRA" ([TaxCycle help, third-party][taxcycle-t1044]).
- Caution: the T4117 guide is Rev. 19 (page dated 2020-02-28) while the form is the 2023 edition ([T1044 form][t1044-form]). Check for a newer guide before relying on its wording.

---

## 4. T3010 Registered Charity Information Return

### Who must file

- "Under the Income Tax Act, every registered charity must file an information return each year" ([T4033][t4033]). An inactive charity must still file to keep its registration, explaining why it was not active ([T4033][t4033]).
- A charity that is a corporation "does not have to file a T2 Corporation Income Tax Return during the period it has charitable status", but must resume filing the T2 if it loses that status ([T4033][t4033]).
- A charity cannot be an NPO under the Income Tax Act ([T4117][t4117]).

### Deadline and consequences

- Due "no later than six months after the end of your fiscal period", for example June 30 for a December 31 year-end ([when to file][t3010-when]).
- The CRA may revoke charitable status for failure to file. A revoked charity can no longer issue official donation receipts, loses its income tax exemption, and must transfer its remaining assets to an eligible donee or pay a revocation tax equal to their full value ([when to file][t3010-when]).

### What a complete return includes

- Form T3010 with its applicable schedules, the charity's own financial statements with notes, Form T1235 (directors/trustees worksheet), and Forms T1236, T2081 and T1441 where applicable ([T4033][t4033]).
- Financial information goes in either Section D or Schedule 6 of the T3010, not both ([T4033][t4033]).
- The T3010 uses its own numbered lines (for example line 1800 in section C1), not GIFI codes ([T4033][t4033]).
- Charities with a fiscal period ending on or after December 31, 2023 must use version 24 of the form ([T3010 form][t3010-form]).

### Paper and electronic filing

- Online: the CRA asks charities to file "online through your CRA account". A return prepared in certified software is uploaded and submitted through the CRA account ([how to file][t3010-how]). The CRA lists nine certified products; as of the page dated 2025-12-15, two of them produce the digital T3010 used for online filing ([T3010 certified software][t3010-software]).
- Paper: "You can also file a paper return" ([T4033][t4033]), mailed to the Charities Directorate in Summerside, PE ([T4033][t4033]; [how to file][t3010-how]).
- Future: "Beginning in 2027, we aim to have all T3010, Registered Charity Information Returns, be filed online" ([filing a T3010][t3010-filing]). This is stated as an aim, not a legal requirement.

---

## 5. GST/HST return

### Who must register

- A person must register unless an exception applies, most commonly being a small supplier ([Memo 2-2][gst-mem-2-2]).
- A person is a small supplier if its taxable supplies over the previous four calendar quarters do not exceed "$30,000 or, where the person is a public service body, $50,000" ([Memo 2-2][gst-mem-2-2]). It stops being a small supplier as soon as a single calendar quarter exceeds the threshold ([Memo 2-2][gst-mem-2-2]; [RC4022][rc4022]).
- "Public service body" includes charities and non-profit organizations ([RC4022][rc4022]). Charities and public institutions can also qualify as small suppliers under a gross-revenue test of $250,000 ([Memo 2-2][gst-mem-2-2]; [RC4022][rc4022]).

### Reporting periods

Assigned by annual taxable supplies ([RC4022][rc4022]):

| Annual taxable supplies | Assigned period | Optional |
|---|---|---|
| $1,500,000 or less | Annual | Monthly or quarterly |
| More than $1,500,000 up to $6,000,000 | Quarterly | Monthly |
| More than $6,000,000 | Monthly | None |

Charities are assigned an annual reporting period regardless of revenue, and can elect monthly or quarterly ([RC4022][rc4022]).

### Deadlines

- Monthly and quarterly filers: file and pay one month after the end of the reporting period ([deadlines][gst-deadlines]).
- Annual filers: "3 months after your fiscal year-end" for most filers, for example March 31 for a corporation with a December 31 year-end ([deadlines][gst-deadlines]). Annual filers may have to pay quarterly instalments ([RC4022][rc4022]).
- A return must be filed for every reporting period, even when there is nothing to report (a "nil return") ([deadlines][gst-deadlines]).
- Due dates falling on a weekend or holiday move to the next business day ([deadlines][gst-deadlines]).

### Electronic filing

- "All GST/HST registrants, except charities and selected listed financial institutions (SLFIs), are required to file returns electronically" ([deadlines][gst-deadlines]). The previous $1,500,000 threshold was removed for reporting periods beginning on or after January 1, 2024 ([RC4022][rc4022]; [2024 tax tip][gst-tip-2024]).
- Penalty: "$100 for the first return that is not filed electronically" and "$250 for each subsequent return", even for nil or credit returns ([2024 tax tip][gst-tip-2024]).
- Methods: My Business Account, GST/HST NETFILE, GST/HST TELEFILE (for eligible registrants), electronic data interchange through a financial institution, and GST/HST Internet File Transfer "using third-party CRA certified accounting software" ([RC4022][rc4022]).
- Paper: filers eligible to file on paper use the personalized Form GST34-2 ([deadlines][gst-deadlines]) and can mail it or file at their financial institution when making a payment ([RC4022][rc4022]). Other exemptions from e-filing are granted case by case on written request ([deadlines][gst-deadlines]).
- Charities and NPOs that make exempt supplies can generally claim the public service bodies' rebate on Form GST66 (Guide RC4034) ([RC4022][rc4022]).

---

## 6. T4 slips and summary (employment income)

- **Who:** employers prepare T4 slips for employees who received remuneration (salary, wages, bonuses, vacation pay, taxable benefits and similar) where the employer had to deduct CPP/QPP, EI, PPIP or income tax, or where "the remuneration is more than $500" ([RC4120][rc4120]). Some payments go on other slips instead, such as pensions on the T4A ([RC4120][rc4120]).
- **Filing deadline:** the last day of February after the calendar year. If that day is a Saturday, Sunday or public holiday, the next business day ([when to file][slips-when]). For example, 2025 T4s were due March 2, 2026 ([RC4120][rc4120]). If the business stops operating, the return is due within 30 days ([when to file][slips-when]).
- **Slips to employees:** by the last day of February ([distribute slips][slips-distribute]). Failing to give slips can cost $25 per day per slip, minimum $100, maximum $2,500 ([distribute slips][slips-distribute]).
- **Late filing:** penalties scale with the number of slips, from $10 a day (maximum $1,000) for 1–50 slips up to $75 a day (maximum $7,500) for more than 10,000, with a $100 minimum ([RC4120][rc4120]).
- **Paper:** allowed for 5 slips or fewer ([RC4120][rc4120]; [how to file][slips-how]).
- **Electronic:** mandatory for more than 5 slips of the same type in a calendar year, for returns filed on or after January 1, 2024 (previously more than 50) ([how to file][slips-how]). The penalty for not filing electronically is calculated per return type: $125 for 6–50 slips, $250 for 51–250, $500 for 251–500, $1,500 for 501–2,500 and $2,500 above that ([how to file][slips-how]).
- **Electronic methods** ([how to file][slips-how]; [RC4120][rc4120]):
  - Web Forms: up to 100 slips, entered on the CRA's site;
  - Internet file transfer: an XML file of up to 150 MB. "If you are not using commercial software you must create your own XML file" ([RC4120][rc4120]);
  - both are also available through My Business Account and Represent a Client, which need no web access code ([2025 changes][slips-2025-changes]).
- **2025 changes:** XML submissions must include the updated T619 Electronic Transmittal record, and each submission is limited to a single information return type ([2025 changes][slips-2025-changes]).
- Note: the RC4120 web guide is marked as archived and "will not be updating it"; the current rules are on the CRA's payroll web pages ([RC4120][rc4120]; [how to file][slips-how]).

---

## 7. T5 slips and summary (investment income)

For a small corporation, the usual reason to file a T5 is paying dividends to its shareholders.

- **Who:** anyone who pays certain investment income to a resident of Canada, including eligible dividends and dividends other than eligible dividends ("including most deemed dividends"), interest and royalties ([T4015][t4015]).
- **Exclusions:** no slip is needed for "amounts paid to one recipient when the total amount for the year is less than $50", for capital dividends, or for amounts paid to non-residents (which are reported on the NR4) ([T4015][t4015]). No return is needed for a year in which nothing was paid or credited ([T4015][t4015]).
- **Filing deadline:** "by the last day of February following the calendar year", moving to the next business day when it falls on a weekend or holiday ([T5 due date][t5-date]). The minimum late-filing penalty is $100 and the maximum $7,500 ([T4015][t4015]).
- **Slips to recipients:** by the last day of February. They can be delivered electronically through a secure portal, or by email with the recipient's written consent ([distributing T5 slips][t5-distribute]).
- **Paper:** up to 5 slips may be filed on paper, mailed to the T5 Program at the Jonquière Tax Centre ([T5 filing methods][t5-methods]).
- **Electronic:** mandatory for more than 5 slips in a calendar year, with the same penalty table as for T4s ([T5 filing methods][t5-methods]; [T4015][t4015]). The methods are Internet file transfer (XML up to 150 MB) and Web Forms (up to 100 slips) ([T4015][t4015]). Filers need a business number and web access code unless they file through My Business Account or Represent a Client ([T4015][t4015]).

---

## Implications for Taxeroo

These are observations from the sources above, not decisions. The decisions are logged as questions for Will in `NIGHTLY.md`.

1. **The T2 is the hardest return to deliver without certification.** For tax years starting after 2023, a typical small CCPC must file its T2 electronically through CRA-certified software or pay a $1,000 penalty ([T2 overview][t2-overview]). Until Taxeroo is certified, its T2 output for these corporations can only be a fully worked, reviewable return whose figures someone then enters into certified software.
2. **Non-profit corporations may be the exception.** Corporations "exempt from tax payable under section 149" are excluded from the T2 mandate ([T2 overview][t2-overview]). NPOs are described in paragraph 149(1)(l), and the T1044 appears to be paper-only ([T4117][t4117]; [TaxCycle help, third-party][taxcycle-t1044]). If NPO corporations fall within that exclusion, an NPO's full federal filing (T2 + T1044) could be printed and mailed. This reading has not yet been confirmed against the legislation. *(Confirmed 2026-12-15 against Income Tax Regulations s. 205.1(2)(d): see the [certification note](./certification.md#1-are-npo-corporations-outside-the-t2-e-filing-mandate).)*
3. **No certification requirement was found for slips.** T4 and T5 returns can be submitted as an XML file ("If you are not using commercial software you must create your own XML file"), or entered through Web Forms ([RC4120][rc4120]; [how to file][slips-how]). Software that generates valid T619/T4/T5 XML could be useful before any CRA certification. The [certification research](../../NIGHTLY.md) task should confirm this. *(Confirmed 2026-12-15: see the [certification note](./certification.md#5-slips-and-the-t3010).)*
4. **GST/HST has routes that don't need certified software.** Of the electronic methods, only Internet File Transfer is described as requiring CRA-certified software; My Business Account, NETFILE, TELEFILE and electronic data interchange are not ([RC4022][rc4022]). Taxeroo could compute a return for a filer to submit through one of those.
5. **Financial data formats differ.** The T2 uses GIFI codes ([RC4088][rc4088]); the T3010 uses its own numbered lines ([T4033][t4033]). A mapping layer from a chart of accounts to each form's lines would serve both.
6. **Deadlines are simple and rule-based.** Six months after year-end (T2, T1044, T3010), the last day of February (T4, T5), and one or three months for GST/HST, with a next-business-day rule. A small due-date module could cover all of them.

## Open items to verify

- Whether NPO corporations under paragraph 149(1)(l) are "exempt from tax payable under section 149" for the purpose of the T2 e-filing exclusion. Check Income Tax Act s. 150.1(2.1) and Regulation 205.1(2) directly. *(Answered 2026-12-15 from Regulation 205.1(2) in the [certification note](./certification.md#1-are-npo-corporations-outside-the-t2-e-filing-mandate). The Act's own text is still to be read.)*
- Whether the T2 Short Return may be filed on paper by a corporation subject to the e-filing mandate, and whether certified software supports it.
- The exact conditions for Schedules 50 and 88 in [T4012, chapter 2][t4012-ch2], which was only read in summary, and the triggers for Schedules 1, 3, 4, 6, 7, 8, 24 and 53 from the relevant T4012 chapters.
- GST/HST e-filing effective date: the [deadlines][gst-deadlines] page says "periods ending in 2024 and later", while [RC4022][rc4022] and the [2024 tax tip][gst-tip-2024] say reporting periods beginning on or after January 1, 2024. [RC4022][rc4022] also says "most charities" are exempt, where the other pages say "charities".
- Whether a newer T4117 (T1044 guide) than Rev. 19 exists, and whether the CRA has added any electronic filing route for the T1044.
- The T3010 Schedule 6 thresholds in [T4033][t4033], which were only read in summary.

## Sources

All pages were read for this note on 2026-12-11. Some were served from cached copies taken between 2026-11-29 and 2026-12-11. "Modified" is the page's "Date modified".

| Key | Page | Edition / applies to | Modified |
|---|---|---|---|
| t2-who | [Find out if you have to file a T2][t2-who] | Current rules | 2026-10-19 |
| t2-overview | [Corporation income tax return][t2-overview] | E-filing rule for tax years starting after 2023 | 2026-11-09 |
| t4012-start | [T4012 T2 Guide – Before you start][t4012-start] | T4012(E) Rev. 25, 2025 guide | 2026-05-28 |
| t4012-ch2 | [T4012 T2 Guide – Chapter 2][t4012-ch2] | 2025 guide | 2026-05-28 |
| t4012-ch8 | [T4012 T2 Guide – Chapter 8][t4012-ch8] | 2025 guide | 2026-05-28 |
| t4012-app | [T4012 T2 Guide – Appendices][t4012-app] | 2025 guide | 2026-05-28 |
| t2-form | [T2 Corporation Income Tax Return (form page)][t2-form] | Form t2-10-26e | 2026-10-14 |
| cif-about | [About the Corporation Internet Filing service][cif-about] | Current | 2026-06-15 |
| t2-tip-2022 | [Filing your T2 return electronically (tax tip)][t2-tip-2022] | 2022; superseded for tax years starting after 2023 | 2022-08-11 |
| t2-penalties | [Avoiding penalties (corporations)][t2-penalties] | Current | 2026-05-05 |
| t2-where | [Where to send your T2 return][t2-where] | Current | 2026-06-16 |
| deadlines-2027 | [2027 tax deadlines for businesses][deadlines-2027] | 2027 filing season | 2026-10-16 |
| rc4088 | [RC4088 General Index of Financial Information][rc4088] | RC4088(E) Rev. 23 | 2023-08-23 |
| t1044-form | [T1044 NPO Information Return (form page)][t1044-form] | Form edition 23E | 2023-10-19 |
| t4117 | [T4117 Guide to the NPO Information Return][t4117] | T4117(E) Rev. 19 | 2020-02-28 |
| npo-vs-charity | [Differences between a registered charity and an NPO][npo-vs-charity] | Current | 2025-09-02 |
| t3010-form | [T3010 Registered Charity Information Return (form page)][t3010-form] | Version 24 (fiscal periods ending on or after 2023-12-31) | 2024-01-08 |
| t3010-when | [T3010 – When to file][t3010-when] | Current | 2026-02-02 |
| t3010-filing | [Filing a T3010][t3010-filing] | Current | 2026-06-12 |
| t3010-how | [T3010 – How to file][t3010-how] | Current | 2026-02-02 |
| t3010-software | [Software certified to produce Form T3010][t3010-software] | Current | 2025-12-15 |
| t4033 | [T4033 Completing the T3010][t4033] | T4033(E) Rev. 24 | 2024-01-08 |
| gst-deadlines | [GST/HST reporting requirements and deadlines][gst-deadlines] | Current | 2026-05-13 |
| gst-tip-2024 | [Change to GST/HST electronic filing requirements (tax tip)][gst-tip-2024] | Reporting periods beginning in 2024 | 2024-02-16 |
| rc4022 | [RC4022 General Information for GST/HST Registrants][rc4022] | RC4022(E) Rev. 25 | 2026-01-07 |
| gst-mem-2-2 | [GST/HST Memorandum 2-2, Small suppliers][gst-mem-2-2] | June 2026 | 2026-06-03 |
| slips-how | [How to file information returns][slips-how] | Returns filed on or after 2024-01-01 | 2025-07-03 |
| slips-when | [When to file information returns][slips-when] | Current | 2025-07-03 |
| slips-distribute | [Distribute the slips][slips-distribute] | Current | 2025-07-03 |
| rc4120 | [RC4120 Employers' Guide – Filing the T4 slip and summary][rc4120] | RC4120(E) Rev. 25 (archived) | 2026-01-06 |
| slips-2025-changes | [Changes to electronic filing of information returns, January 2025][slips-2025-changes] | Returns filed from January 2025 | 2025-11-17 |
| t4015 | [T4015 T5 Guide][t4015] | T4015(E) Rev. 26 | 2026-10-22 |
| t5-date | [T5 – Due date][t5-date] | Current | 2026-12-01 |
| t5-methods | [T5 – Filing methods][t5-methods] | Current | 2025-12-05 |
| t5-distribute | [Distributing the T5 slips][t5-distribute] | Current | 2026-12-04 |
| taxcycle-t1044 | [TaxCycle help: T1044 (third-party, not CRA)][taxcycle-t1044] | Vendor help page | Updated 2025-10-10 |

[t2-who]: https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/corporations/corporation-income-tax-return/who-file-a-corporation-income-tax-return.html
[t2-overview]: https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/corporations/corporation-income-tax-return.html
[t4012-start]: https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/t4012/t2-corporation-income-tax-guide-before-you-start.html
[t4012-ch2]: https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/t4012/t2-corporation-income-tax-guide-chapter-2-page-2-t2-return.html
[t4012-ch8]: https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/t4012/t2-corporation-income-tax-guide-chapter-8-page-9-t2-return.html
[t4012-app]: https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/t4012/t2-corporation-income-tax-guide-appendices.html
[t2-form]: https://www.canada.ca/en/revenue-agency/services/forms-publications/forms/t2.html
[cif-about]: https://www.canada.ca/en/revenue-agency/services/e-services/e-services-businesses/corporation-internet-filing/about-corporation-internet-filing-service.html
[t2-tip-2022]: https://www.canada.ca/en/revenue-agency/news/newsroom/tax-tips/tax-tips-2022/filing-t2-return-electronically-using-certified-software.html
[t2-penalties]: https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/corporations/corporation-payments/avoiding-penalties.html
[t2-where]: https://www.canada.ca/en/revenue-agency/corporate/contact-information/where-send-your-corporation-income-tax-t2-return.html
[deadlines-2027]: https://www.canada.ca/en/services/taxes/resources-for-small-and-medium-businesses/2026-tax-deadlines-canadian-businesses-self-employed-individuals.html
[rc4088]: https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/rc4088/general-index-financial-information-gifi.html
[t1044-form]: https://www.canada.ca/en/revenue-agency/services/forms-publications/forms/t1044.html
[t4117]: https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/t4117/income-tax-guide-non-profit-organization-information-return.html
[npo-vs-charity]: https://www.canada.ca/en/revenue-agency/services/charities-giving/about-registered-charities/what-difference-between-a-registered-charity-a-non-profit-organization.html
[t3010-form]: https://www.canada.ca/en/revenue-agency/services/forms-publications/forms/t3010.html
[t3010-when]: https://www.canada.ca/en/revenue-agency/services/charities-giving/charities/operating-a-registered-charity/filing-t3010-charity-return/when-file.html
[t3010-filing]: https://www.canada.ca/en/revenue-agency/services/charities-giving/charities/operating-a-registered-charity/filing-t3010-charity-return.html
[t3010-how]: https://www.canada.ca/en/revenue-agency/services/charities-giving/charities/operating-a-registered-charity/filing-t3010-charity-return/how-to-file.html
[t3010-software]: https://www.canada.ca/en/revenue-agency/services/charities-giving/charities/operating-a-registered-charity/filing-t3010-charity-return/how-to-file/cra-certified-software-filing-charity-return.html
[t4033]: https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/t4033/t4033-completing-registered-charity-information-return.html
[gst-deadlines]: https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/gst-hst-businesses/file-gst-hst-return/reporting-requirements-deadlines.html
[gst-tip-2024]: https://www.canada.ca/en/revenue-agency/news/newsroom/tax-tips/tax-tips-2024/businesses-affected-change-gst-hst-electronic-filing-requirements.html
[rc4022]: https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/rc4022/general-information-gst-hst-registrants.html
[gst-mem-2-2]: https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/2-2/small-suppliers.html
[slips-how]: https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/payroll/file-information-returns-slip-summaries/how-to-file.html
[slips-when]: https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/payroll/file-information-returns-slip-summaries/when-to-file.html
[slips-distribute]: https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/payroll/file-information-returns-slip-summaries/distribute-slips.html
[rc4120]: https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/rc4120/employers-guide-filing-t4-slip-summary.html
[slips-2025-changes]: https://www.canada.ca/en/revenue-agency/news/newsroom/tax-tips/tax-tips-2024/reminder-changes-electronic-filing-information-returns-coming-january-2025.html
[t4015]: https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/t4015/t5-guide-return-investment-income.html
[t5-date]: https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/completing-slips-summaries/financial-slips-summaries/return-investment-income-t5/t5-information-return/date.html
[t5-methods]: https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/completing-slips-summaries/financial-slips-summaries/return-investment-income-t5/t5-information-return/filing-methods.html
[t5-distribute]: https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/completing-slips-summaries/financial-slips-summaries/return-investment-income-t5/t5-slip/distributing-t5-slips.html
[taxcycle-t1044]: https://www.taxcycle.com/resources/help-topics/t2-corporate-tax/t2-forms-and-worksheets/t1044-non-profit-organization-npo/
