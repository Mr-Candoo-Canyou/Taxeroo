# CRA certification: what it takes, and what works without it

Research note, written 2026-12-15. It covers what CRA certification of tax software involves, whether open-source software has been certified, who may apply, and which federal returns Taxeroo could help file without certification. It also checks the law on whether non-profit corporations are outside the T2 e-filing mandate.

**How to read this note**

- Every statement links to the page it comes from. The [Sources](#sources) table at the end gives each page's version and date.
- Some facts were established in the [scope note](./scope.md) or the [prior-art note](./prior-art.md) and are linked there rather than re-read.
- Where something could not be confirmed, the note says so. Those points are collected under [Open items to verify](#open-items-to-verify).
- This is research for building software. It is not tax or legal advice.

## Summary

- **NPO corporations are outside the T2 e-filing mandate, as long as they are exempt under paragraph 149(1)(l).** The regulation that defines who must e-file excludes "a corporation that is exempt under section 149 of the Act from tax payable" ([Reg. 205.1(2)][reg-205-1]). The 2011 explanatory note for that regulation lists 149(1)(l) non-profit clubs, societies and associations among the corporations it excludes ([SOR/2011-295][sor-2011-295]). The T2 guide says corporations exempt under section 149 "include non-profit organizations" ([T4012, chapter 1][t4012-ch1]). See [section 1](#1-are-npo-corporations-outside-the-t2-e-filing-mandate).
- **No public CRA page was found that says how a developer gets T2 software certified.** No developer process, contact or specification appears on the CRA's Corporation Internet Filing pages read for this note ([CIF software][cif-software]; [CIF FAQ][cif-faq]; [ready to file][cif-ready]). For the personal-tax programs, the CRA describes a yearly cycle of application, signed agreements, test returns and a confirmation letter ([EFILE software][efile-software]; [2015 NETFILE guide][lp-certguide-2015]). See [section 2](#2-what-certification-involves).
- **No open-source software was found on any CRA certified list, and in 2016 the CRA said free software could not be certified.** The CRA turned down a 2016 NETFILE application from a LibrePlanet Ontario member, saying that "Legally it is not possible for such a “free of right” product to be Certified by CRA", because "A CRA Certified software cannot be modified from its original certified version, reprogrammed, nor can it be redistributed" ([CRA reply, July 2016][lp-rejection]). That condition conflicts with the GPL ([LICENSE, s. 10](../../LICENSE)). Whether the T2 certification agreement has the same clause is unknown. See [section 3](#3-has-open-source-software-been-certified).
- **The 2016 NETFILE application asked for a corporation, partnership or sole proprietor, with a business number.** An unincorporated project is none of those ([2016 application form][lp-app-2016]). See [section 4](#4-who-may-apply).
- **T4 and T5 XML filing needs no certification.** The CRA says "Any XML editor or parser yielding valid, well-formed XML files may be used" ([IFT guide][ift-guide]). **The T3010 can be filed through an online form in the charity's CRA account**, with no software ([Miller Thomson, third-party][mt-t3010]; [T3010 campaign][t3010-campaign]), but a software-made T3010 file or printout needs CRA approval ([IC97-2][ic97-2]). See [section 5](#5-slips-and-the-t3010).

| Return | Certification or approval needed? | Route without certification |
|---|---|---|
| T2, corporations under the e-filing mandate | Yes: Corporation Internet Filing certified software ([CIF FAQ][cif-faq]) | None without the $1,000 penalty ([scope note](./scope.md#key-finding-most-corporations-must-now-file-the-t2-electronically)) |
| T2, corporations exempt under section 149 (including 149(1)(l) NPOs), insurers, non-residents, functional-currency reporters | No: paper allowed ([Reg. 205.1(2)][reg-205-1]) | CRA's fillable T2 PDF, mailed ([section 6](#6-alternatives-to-certification)) |
| T1044 NPO information return | No electronic option found ([scope note](./scope.md#paper-and-electronic-filing)) | Paper |
| T4 / T5 slips (XML) | No certification found ([IFT guide][ift-guide]) | Taxeroo-generated XML through Internet File Transfer, or Web Forms |
| T3010 charity return | Yes for a software-made digital T3010 or printed form ([IC97-2][ic97-2]) | The CRA's online form in My Business Account, or the CRA's paper form |

---

## 1. Are NPO corporations outside the T2 e-filing mandate?

### The legislation

- Subsection 150.1(2.1) of the Income Tax Act was introduced in Budget 2009 "to require a “prescribed corporation”" "to file its T2 income tax return each year by way of electronic filing" ([SOR/2011-295, RIAS][sor-2011-295]).
- Section 205.1 of the Income Tax Regulations defines "prescribed corporation". The current text reads: "For purposes of subsection 150.1(2.1) of the Act, a prescribed corporation is any corporation except" ([Reg. 205.1(2)][reg-205-1]):
  - (a) "an insurance corporation as defined in subsection 248(1) of the Act;"
  - (b) "a non-resident corporation;"
  - (c) "a corporation reporting in functional currency as defined in subsection 261(1) of the Act; or"
  - (d) "a corporation that is exempt under section 149 of the Act from tax payable."
- The earlier version said "any corporation whose gross revenue exceeds $1 million except", followed by the same four exclusions ([Reg. 205.1(2), 2011 version][reg-205-1-2011]; [SOR/2011-295][sor-2011-295]). Dropping the $1 million test is the change the [scope note](./scope.md#key-finding-most-corporations-must-now-file-the-t2-electronically) found on the CRA's pages. The section-149 exclusion has not changed.
- The penalty for not complying with subsection 150.1(2.1) was set at $1,000 for tax years after 2012, after a phase-in ([SOR/2011-295, RIAS][sor-2011-295]), and the CRA still states it as $1,000 ([T2 overview][t2-overview]).

### Why NPOs fall under the section-149 exclusion

- The explanatory note (RIAS) published with the 2011 regulation lists the section-149 exemptions it had in mind. The list includes "non-profit clubs, societies, or associations (excluding charities) exempt under paragraph 149(1)(l);" It says that, "Due to the tax-exempt status of these types of corporations", "they are excluded from the mandatory electronic filing requirements" ([SOR/2011-295, RIAS][sor-2011-295]).
- The 2025 T2 guide says at line 085: "If the corporation is exempt from tax under section 149, tick one of the boxes following this line." It adds: "These corporations, which include non-profit organizations, do not usually have to pay any corporation income tax". Its first box is "Box 1 – Exempt under paragraph 149(1)(e) or (l)" ([T4012, chapter 1][t4012-ch1]).
- The CRA's Corporation Internet Filing FAQ repeats the exclusion for "corporations that are exempt from tax payable under section 149 of the Income Tax Act" ([CIF FAQ][cif-faq]).

### Conditions and limits

- **It depends on the organization actually qualifying.** The exclusion applies to a corporation "that is exempt under section 149" ([Reg. 205.1(2)][reg-205-1]). An organization that does not meet paragraph 149(1)(l) for the year is not exempt, and so is not excluded. The T2 guide summarises the conditions at line 085, including that no income may be payable to, or available for the personal benefit of, a proprietor, member or shareholder ([T4012, chapter 1][t4012-ch1]). Taxeroo should ask the user to confirm the 149(1)(l) status (line 085) before offering a paper T2.
- **Paper is allowed, not required.** The RIAS says these corporations "must still file their T2 Corporation Income Tax Return each year", and "certain eligible corporations continue to have the option of filing electronically where CRA system capabilities permit" ([SOR/2011-295, RIAS][sor-2011-295]).
- **Paragraph 149(1)(e) organizations** (agricultural organizations, boards of trade, chambers of commerce) share line 085's Box 1 with 149(1)(l) ([T4012, chapter 1][t4012-ch1]), so the same reasoning applies to them.
- **The T1044 goes with it.** An NPO that meets the T1044 thresholds also files that return on paper ([T4012, chapter 1][t4012-ch1]; [scope note](./scope.md#3-t1044-non-profit-organization-npo-information-return)). So an NPO corporation's whole federal income-tax filing (T2 + T1044) can be printed and mailed.
- **Not read directly:** the text of Income Tax Act s. 150.1(2.1), paragraph 149(1)(l), subsection 149(5) and the penalty provision in s. 162. The Justice Laws pages for those sections could not be fetched in this session. The conclusion above rests on the regulation's text, the RIAS, the T2 guide and the CRA FAQ. See [open items](#open-items-to-verify).

---

## 2. What certification involves

### Corporation Internet Filing (T2)

- "The Canada Revenue Agency (CRA) certifies commercial tax preparation software packages for use with the Corporation Internet Filing service." Certified "means that the developer of the tax package has gone through a process with the CRA to establish that the particular package is compatible with the CRA systems" ([CIF software][cif-software]).
- The page does not say who may apply, how to apply, or what the process involves. It lists vendors' support contacts, not a contact for developers ([CIF software][cif-software]). The CIF FAQ, help and "ready to file" pages say nothing about software developers either ([CIF FAQ][cif-faq]; [CIF help][cif-help]; [ready to file][cif-ready]).
- What the user-facing pages do show about the technical side:
  - The filer uploads "the file containing your electronic corporation income tax return (".cor" extension)" through an online transmission form, along with the business number, tax year-end and a Web Access Code or EFILE number and password ([ready to file][cif-ready]).
  - "Before a return can be transmitted, our computers check the level of encryption in the filer's computer browser" ([CIF FAQ][cif-faq]).
  - The CRA replies with "a confirmation number within seconds", or "an explanation of the errors or corrections needed" ([ready to file][cif-ready]).
  - The format of the `.cor` file is not published on any page read. The [prior-art note](./prior-art.md#4-official-cra-material-that-works-like-prior-art) found that the CRA publishes XML schemas for slips, but not for the T2.
- The certified list also marks which products may offer extra services, such as "T2 Barcode", "Submit E-Docs" and "Pre-validate" ([CIF software][cif-software]).

### The personal-tax programs, for comparison

The CRA documents more about certification for EFILE (returns filed by tax preparers) and NETFILE (returns filed by individuals). There is no sign that the T2 process is the same, but these are the closest public descriptions.

- **EFILE.** "The CRA performs a limited annual review of commercially developed tax preparation software packages." "In mid-November of each year, the CRA provides the certification test returns to each software developer who has asked to be certified for EFILE." "The CRA evaluates the results and, if the software meets the certification test criteria, issues a confirmation letter to the developer." "Only when a developer has received this confirmation letter can the product be marketed as software that is EFILE-certified." Developers sign a confidentiality agreement before seeing draft forms ([EFILE software][efile-software]).
- **NETFILE, 2015 tax year.** A CRA certification guide posted to the LibrePlanet Ontario list in 2016 describes the cycle ([2015 NETFILE guide][lp-certguide-2015]):
  - "The application form goes through a thorough screening process."
  - The developer signs a "NETFILE Certification Agreement", "A legal document that lists all the conditions for the NETFILE software developers", before any product is submitted for testing, and a non-disclosure agreement to use the CRA's early-access site.
  - "Testing starts on November 23, 2015 and ends on March 31, 2016." "The test material consists of at least 96 Word documents", from which about 103 test returns are created.
  - "The CRA accepts returns in XML format only."
- **Every year.** Both programs certify per tax year: "Each year, the Canada Revenue Agency (CRA) certifies tax software developed by third party service providers" ([NETFILE software][netfile-software]); the EFILE list has separate columns for the current and previous years' certification ([EFILE software][efile-software]).
- **Early access comes with an NDA.** For the CRA's early-access service for forms, "A non-disclosure agreement will be required" ([IC97-2, para. 13][ic97-2]). EFILE developers sign a confidentiality agreement before seeing draft forms ([EFILE software][efile-software]).

---

## 3. Has open-source software been certified?

No evidence was found that it has.

- **Certified lists.** None of these lists describes any product as open source or as running on Linux:
  - Corporation Internet Filing: 25 products from commercial vendors, on Windows, Mac and the web. Part of the page was read only in summary ([CIF software][cif-software]).
  - NETFILE: 17 providers for tax years 2018 to 2025. Several are free for everyone or for some users, but none is described as open source ([NETFILE software][netfile-software]). canadian-income-tax and its hosted version, taxell.ca, are not listed (compare [prior-art note](./prior-art.md#1-canadian-income-tax)).
  - EFILE: 24 products ([EFILE software][efile-software]).
  - T3010: six commercial vendors "authorized to produce a customized version" of the T3010 and related forms ([T3010 authorized vendors][t3010-authorized]).
  - CRA lists do not show licences, so this is not proof that no open-source product was ever certified.
- **The CRA's 2016 answer to a free-software application.** In July 2016 Greg Knittl, a LibrePlanet Ontario list member, applied for NETFILE and left the "box in Section 8" of the application unchecked ([LibrePlanet post, July 2016][lp-rejection]). Section 8 is the agreement to abide by the Electronic Filers Manual and the NETFILE Certification Agreement ([2016 application form][lp-app-2016]). The CRA's "NETFILE Certification Support" replied ([CRA reply, July 2016][lp-rejection]):
  - "Legally it is not possible for such a “free of right” product to be Certified by CRA."
  - Paragraph 11.1 of the 2016 NETFILE Certification Agreement "contradicts the “Free of right” (essential freedoms 0-1-2-3) software product philosophy."
  - "A CRA Certified software cannot be modified from its original certified version, reprogrammed, nor can it be redistributed to any other parties than the one licensed for."
  - "For all those reasons your application for NETFILE has been rejected."
- **Why that conflicts with Taxeroo's licence.** The GPL says: "You may not impose any further restrictions on the exercise of the rights granted or affirmed under this License" ([LICENSE, s. 10](../../LICENSE)). A certified build sold under the 2016 conditions would add exactly such restrictions. Only someone who holds the copyright in all of the code could offer it under other terms.
- **A later refusal.** In posts from March 2025 and February 2026, the author of canadian-income-tax (GPL-3.0-or-later) reported that his NETFILE application was not accepted because of "undocumented technical requirements", and that the CRA "declined to even consider the application for interview" ([prior-art note](./prior-art.md#e-filing)). The reasons he reports differ from the 2016 ones; whether the licence played a part is not stated.
- **The file format is not open.** In 2016 a LibrePlanet Ontario member asked the Government of Canada's open-data team to publish the NETFILE `.tax` format. He described the answer as "basically a “no”"; the open-data team said "developers must complete a Software Developer’s Application for Electronic Filing" ([LibrePlanet post, October 2016][lp-opendata]).

---

## 4. Who may apply

- **Corporation Internet Filing:** not stated on any CRA page read ([CIF software][cif-software]; [CIF FAQ][cif-faq]). The CRA describes what it certifies as "commercial tax preparation software packages" ([CIF software][cif-software]), and the EFILE page as "commercially developed tax preparation software packages" ([EFILE software][efile-software]).
- **NETFILE, 2016 application form** ([2016 application form][lp-app-2016]):
  - Section 1 asks for the "Name of applicant(s)" and a contact person.
  - Section 2 asks for the "Name of corporation, partnership or sole proprietor" and the "Business number".
  - Section 3 asks which operating system and web browser the product supports. The options are Windows, Mac, web application and mobile apps; Linux is not one of them.
  - Section 4: "If you have exclusions that are not listed above, the CRA will not certify your software."
  - Section 8: the applicant agrees "to abide by the rules contained in the "Electronic Filers Manual" and the "NETFILE Certification Agreement"."
- **What this suggests for Taxeroo** (an inference, not a CRA statement): an individual could apply as a sole proprietor with a business number, or a corporation could apply. A volunteer project with no legal entity is not one of the types the form lists. This matches the 2016 LibrePlanet discussion recorded in the [prior-art note](./prior-art.md#what-it-found).

---

## 5. Slips and the T3010

### T4 and T5 slips (XML through Internet File Transfer)

- No certification requirement was found. The CRA's Internet File Transfer guide says "Any XML editor or parser yielding valid, well-formed XML files may be used" and "The CRA does not endorse any specific parser" ([IFT guide][ift-guide]). The CRA's "get ready" page has a branch for filers who "do not use commercial software or the Web Forms" ([get ready to file][cra-xml-ready], read for the prior-art note).
- Checks are the filer's job before sending. "We strongly recommend using a validating parser to verify your XML file against CRA requirements before attempting to submit the file", but "a parser will not confirm if the information will pass CRA's Electronic Filing Validations (EFV)" ([IFT guide][ift-guide]).
- Limits: "You will only be able to upload an XML file that is 150 MB or less in size"; one return type per file; Web Forms take up to 100 slips per submission ([IFT guide][ift-guide]).
- Filers log in through My Business Account or Represent a Client, or with a Web Access Code ([IFT guide][ift-guide]).
- Electronic filing is required when "more than five information returns of that type are required to be filed for a calendar year" ([Reg. 205.1(1)][reg-205-1]).
- The paper copies given to employees and shareholders: "Most customized information slips and summaries no longer need CRA approval" ([IC97-2, para. 4][ic97-2]).

### T3010 registered charity information return

- **Online form, no software.** The CRA encourages charities to file "through My Business Account (MyBA)", and says "The online version of the T3010 identifies all the forms and sections you need to complete" ([T3010 campaign][t3010-campaign]). A 2025 law-firm article describes it as an "interactive online form" that "automatically populates the correct version of the T3010 return" ([Miller Thomson, third-party][mt-t3010]).
- **Software route.** A return prepared in certified software can be uploaded through the CRA account ([scope note](./scope.md#paper-and-electronic-filing-1)). The article notes that "users must purchase the software before gaining access to the software-generated forms" ([Miller Thomson, third-party][mt-t3010]).
- **Software-made T3010s need CRA approval.** For charity forms (T3010, T1235, T1236), "The CRA must approve all test cases for these charities forms". Developers ask the Charities Directorate for a Vendor Certification Manual and test cases ([IC97-2, para. 8][ic97-2]). Approved vendors are listed with authorization numbers ([T3010 authorized vendors][t3010-authorized]).
- **Paper** remains available ([T3010 filing][t3010-filing]); the article also mentions fax ([Miller Thomson, third-party][mt-t3010]).
- **2027:** "Beginning in 2027, we aim to have all T3010, Registered Charity Information Returns, be filed online" ([T3010 filing][t3010-filing]). This is an aim, not a legal requirement.

---

## 6. Alternatives to certification

### For corporations outside the mandate (including NPOs)

- File a paper T2 on the CRA's fillable PDF and mail it to the tax centre ([scope note](./scope.md#paper-filing)). An NPO adds the paper T1044 if it meets the thresholds ([section 1](#conditions-and-limits)).
- Software could fill the CRA's own PDF, as canadian-income-tax does for the T1 ([prior-art note](./prior-art.md#how-it-works)). The CRA's policy on software-made forms, IC97-2, does not mention the T2. It says "All software developers, tax professionals and individuals who create a program to print forms, such as charity forms, must obtain approval from CRA to generate the forms" (para. 18), that "Customized forms must be a likeness of the latest version" (para. 6), and that "The CRA approves only a *.pdf file or printed forms, not the software used to generate forms or tax calculations" (para. 12) ([IC97-2][ic97-2]). Whether filling in the CRA's unmodified PDF counts as a customized form is not stated. Filling the CRA's PDF looks safer than printing Taxeroo's own layout until this is checked.

### For corporations under the mandate

- **E-file through certified software.** The CRA's FAQ says "because you must use CRA-certified software, you may have to buy tax preparation software" ([CIF FAQ][cif-faq]). No free CRA web form for the T2 was found on the CIF pages read ([CIF FAQ][cif-faq]; [CIF help][cif-help]; [ready to file][cif-ready]).
- **Use Taxeroo to prepare and check, then re-enter the figures in certified software.** This needs no certification, because nothing is filed from Taxeroo.
- **Paper is not a real option.** A mandated corporation that files on paper, including a T2 bar code return printed by certified software, is charged the $1,000 penalty ([scope note](./scope.md#key-finding-most-corporations-must-now-file-the-t2-electronically)).

---

## Implications for Taxeroo

These are observations from the sources above, not decisions. The decisions are logged as questions for Will in `NIGHTLY.md`.

1. **An NPO corporation's return can be done end to end without certification.** A 149(1)(l) NPO can file its T2 and T1044 on paper ([Reg. 205.1(2)][reg-205-1]; [SOR/2011-295][sor-2011-295]). This supports option (b) of the MVP question in `NIGHTLY.md`. Taxeroo would need to make the 149(1)(l) status an explicit input with the T4012 line 085 conditions, since the exclusion depends on it.
2. **Certification (option c) has a documented obstacle.** The CRA's 2016 position was that certified software cannot be modified or redistributed, which it said rules out free software ([CRA reply, July 2016][lp-rejection]), and the GPL forbids adding such restrictions ([LICENSE, s. 10](../../LICENSE)). Whether the T2 agreement has the same terms can only be found out from the CRA. Certification would also need an applicant that is a corporation, partnership or sole proprietor, with a business number ([2016 application form][lp-app-2016]), a yearly test cycle ([EFILE software][efile-software]), and NDAs on draft forms ([IC97-2][ic97-2]). Code written against draft forms might not be publishable until the forms are final. *(Decided 2026-12-16: certification waits until there is a working program. Will is willing to depart from the GPL in specific ways if it needs that, so the project keeps the option to relicense. See `NIGHTLY.md`, Rules.)*
3. **A for-profit CCPC (option a) can still be served, as a preparation and review tool.** Nothing stops Taxeroo computing a CCPC's T2 for someone to re-enter in certified software ([CIF FAQ][cif-faq]).
4. **T4 and T5 XML is an e-filing route open to Taxeroo now.** A small corporation must file its T4 or T5 slips electronically once it has more than five of a type, for example dividends paid to more than five shareholders ([Reg. 205.1(1)][reg-205-1]), and any software that produces valid XML may be used ([IFT guide][ift-guide]).
5. **For charities, Taxeroo can compute the T3010 lines for the CRA's online form,** but should not print its own T3010 or produce a digital T3010 file without CRA approval ([IC97-2][ic97-2]).
6. **Printed T2s should fill the CRA's own PDF,** not a Taxeroo layout, until the IC97-2 question is settled ([IC97-2][ic97-2]).

## Open items to verify

- Read Income Tax Act s. 150.1(2.1), paragraph 149(1)(l), subsection 149(5) and s. 162(7.2) on Justice Laws. They could not be fetched in this session; the conclusion in [section 1](#1-are-npo-corporations-outside-the-t2-e-filing-mandate) relies on the regulation, the RIAS and CRA guidance.
- Whether a 149(1)(l) club whose property is held in a deemed trust under subsection 149(5) (dining, recreational or sporting facilities) is still "exempt under section 149" for the e-filing exclusion. The [scope note](./scope.md#other-returns-an-npo-may-need) has the T3 side of this.
- Whether the Corporation Internet Filing certification agreement contains a clause like paragraph 11.1 of the 2016 NETFILE agreement, and whether the CRA's 2016 position on free software still holds. Only the CRA can answer this.
- Who may apply for T2 certification, and how. No public CRA page was found.
- Whether software that fills in the CRA's unmodified fillable T2 PDF needs approval under IC97-2.
- The CRA's T3010 certified-software page and "How to file" page could not be read in this session; the [scope note](./scope.md#paper-and-electronic-filing-1) read them on 2026-12-11. The [authorized-vendor list][t3010-authorized] read here has six vendors and no date, while the scope note counted nine certified products. Which list is current is unclear.
- The rest of the Corporation Internet Filing software list, read only in summary after the first 16 products: whether any certified T2 product is free for small corporations.

## Sources

Pages were read for this note on 2026-12-15 unless marked otherwise. Many were served from cached copies taken between 2026-11 and 2026-12. "Date" is the page's "Date modified" for canada.ca pages, and the publication or post date for others.

| Key | Page | Version / applies to | Date |
|---|---|---|---|
| reg-205-1 | [Income Tax Regulations, s. 205.1][reg-205-1] | Current to 2026-09-21 | Regulations last amended 2026-06-18 |
| reg-205-1-2011 | [Income Tax Regulations, s. 205.1 (previous version)][reg-205-1-2011] | Version with the $1 million test; date range not shown on the page read | n/a |
| sor-2011-295 | [SOR/2011-295, Regulations Amending the Income Tax Regulations (Corporate Internet Filing)][sor-2011-295] | Canada Gazette Part II, Vol. 145, No. 26; taxation years ending after 2009 | Published 2011-12-21 |
| t4012-ch1 | [T4012 T2 Guide – Chapter 1: Page 1 of the T2 return][t4012-ch1] | 2025 guide | 2026-05-28 |
| t2-overview | [Corporation income tax return][t2-overview] | Read for the scope note on 2026-12-11, not re-read | 2026-11-09 |
| cif-software | [Corporation Internet Filing: software][cif-software] | Current list; first 16 products read word for word, the rest in summary | 2026-09-04 |
| cif-faq | [Corporation Internet Filing: FAQ – General][cif-faq] | Current | 2025-04-09 |
| cif-help | [Corporation Internet Filing: help][cif-help] | Current | 2016-03-17 |
| cif-ready | [Corporation Internet Filing: are you ready to file your return?][cif-ready] | Current | 2026-06-15 |
| netfile-software | [Find certified tax software (NETFILE)][netfile-software] | Tax years 2018–2025 | 2026-04-07 |
| efile-software | [EFILE certified software for the 2026 EFILE program][efile-software] | 2026 program | No date shown |
| ic97-2 | [IC97-2R20 Customized Forms][ic97-2] | IC97-2R20 | 2023-10-27 |
| ift-guide | [Internet File Transfer (IFT) Reference Guide][ift-guide] | Information returns; part read in summary | 2026-10-16 |
| cra-xml-ready | [Get ready to file (information returns)][cra-xml-ready] | Read for the prior-art note on 2026-12-13, not re-read | 2026-10-16 |
| t3010-filing | [Filing a T3010][t3010-filing] | Current | 2026-06-12 |
| t3010-campaign | [Is your charity's T3010 filing deadline approaching? File online][t3010-campaign] | Campaign page | 2024-06-20 |
| t3010-authorized | [Companies authorized to produce customized charity forms][t3010-authorized] | Six vendors | No date shown |
| mt-t3010 | [T3010 filing goes digital (Miller Thomson, third-party)][mt-t3010] | Law-firm article | 2025-08-28 |
| lp-rejection | [[lp-ca-on] CRA rejects NETFILE developer application][lp-rejection] | Greg Knittl, forwarding the CRA's reply of 2016-07-28 | 2016-07-28 |
| lp-opendata | [Re: [lp-ca-on] CRA rejects NETFILE developer application][lp-opendata] | Stewart C. Russell, quoting the open-data team's reply | 2016-10-19 |
| lp-app-2016 | [Software Developer's Application for NETFILE (PDF attachment)][lp-app-2016] | 2016 certification cycle (inferred from its 15 July 2016 deadline) | Posted 2016-06 |
| lp-certguide-2015 | [Electronic Filing 2015 Tax Year Software Developers' Certification Guide (PDF attachment)][lp-certguide-2015] | NETFILE, 2015 tax year; part read in summary | Posted 2016-07 |

[reg-205-1]: https://laws-lois.justice.gc.ca/eng/regulations/C.R.C.,_c._945/section-205.1.html
[reg-205-1-2011]: https://laws-lois.justice.gc.ca/eng/regulations/C.R.C.,_c._945/section-205.1-20111208.html
[sor-2011-295]: https://gazette.gc.ca/rp-pr/p2/2011/2011-12-21/html/sor-dors295-eng.html
[t4012-ch1]: https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/t4012/t2-corporation-income-tax-guide-chapter-1-page-1-t2-return.html
[t2-overview]: https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/corporations/corporation-income-tax-return.html
[cif-software]: https://www.canada.ca/en/revenue-agency/services/e-services/e-services-businesses/corporation-internet-filing/software.html
[cif-faq]: https://www.canada.ca/en/revenue-agency/services/e-services/digital-services-businesses/corporation-internet-filing/frequently-asked-questions-general.html
[cif-help]: https://www.canada.ca/en/revenue-agency/services/e-services/digital-services-businesses/corporation-internet-filing/help.html
[cif-ready]: https://www.canada.ca/en/revenue-agency/services/e-services/digital-services-businesses/corporation-internet-filing/you-ready-file-your-return.html
[netfile-software]: https://www.canada.ca/netfile-software
[efile-software]: https://www.canada.ca/en/revenue-agency/services/e-services/e-services-businesses/efile-electronic-filers/efile-certified-software-efile-program.html
[ic97-2]: https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/ic97-2/customized-forms.html
[ift-guide]: https://www.canada.ca/en/revenue-agency/services/e-services/filing-information-returns-electronically-t4-t5-other-types-returns-overview/ift-referenceguide.html
[cra-xml-ready]: https://www.canada.ca/en/revenue-agency/services/e-services/filing-information-returns-electronically-t4-t5-other-types-returns-overview/filing-information-returns-electronically-t4-t5-other-types-returns-what-you-should-know-before.html
[t3010-filing]: https://www.canada.ca/en/revenue-agency/services/charities-giving/charities/operating-a-registered-charity/filing-t3010-charity-return.html
[t3010-campaign]: https://www.canada.ca/en/revenue-agency/campaigns/is-your-charity-t3010-filing-deadline-approaching-dont-wait-file-online-its-easy-safe-convenient.html
[t3010-authorized]: https://www.canada.ca/en/revenue-agency/services/charities-giving/charities/list-companies-authorized-produce-customized-forms.html
[mt-t3010]: https://www.millerthomson.com/en/insights/social-impact/t3010-filing-goes-digital-what-registered-charities-need-to-know/
[lp-rejection]: https://lists.endsoftwarepatents.org/archive/html/libreplanet-ca-on/2016-07/msg00025.html
[lp-opendata]: https://lists.gnu.org/archive/html/libreplanet-ca-on/2016-10/msg00001.html
[lp-app-2016]: https://lists.libreplanet.org/archive/html/libreplanet-ca-on/2016-06/pdfvTZorQP6Lg.pdf
[lp-certguide-2015]: https://lists.nongnu.org/archive/html/libreplanet-ca-on/2016-07/pdf5ol9Pm3rnG.pdf
