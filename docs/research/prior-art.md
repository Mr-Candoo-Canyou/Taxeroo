# Prior art: open-source Canadian tax software

Research note, written 2026-12-13. It looks at existing open-source work on Canadian tax returns, and at a few projects from elsewhere whose design is relevant: what each one covers, what Taxeroo could reuse or learn from it, and whether its licence is compatible with Taxeroo's GPL-3.0.

**How to read this note**

- Every statement links to the page it comes from. The [Sources](#sources) table at the end gives each page's version and date.
- Licence statements report what each project's own pages say, and compatibility statements report what the Free Software Foundation's [licence list][gnu-licenses] says. This is not legal advice.
- Where something could not be confirmed, the note says so. Those points are collected under [Open items to verify](#open-items-to-verify).
- This is research for building software. It is not tax advice.

## Summary

- **No open-source software for Canadian corporate, non-profit or charity returns was found.** Both Canadian projects named in the task, and every other Canadian project found, deal with the personal T1 return, payroll, bookkeeping or policy modelling. None produces a T2, T1044 or T3010 (see sections [1](#1-canadian-income-tax) to [3](#3-other-canadian-open-source-work)).
- **canadian-income-tax is the only maintained, released Canadian tax-return project found.** It is a Haskell program, licensed GPL-3.0-or-later, that fills the CRA's fillable T1 PDF forms. It has had a release for every tax year from 2022 to 2025, and the latest came out in March 2026 ([Hackage][cit-hackage]). Its author applied to the CRA for NETFILE access and was turned down ([2024.0 post][cit-d2024]; [2025.0 post][cit-d2025]).
- **The LibrePlanet Ontario project (FLCTPSP) was a planning effort with no code.** It was active in 2016–2017 ([group page][lp-group]; [October 2017 notes][lp-2017-10]). Its main lesson is to keep the tax calculation separate from electronic filing ([FLCTPSP page][lp-flctpsp]).
- **The most useful design ideas come from outside Canada.** These are PolicyEngine's dated, referenced parameter files ([parameters docs][pe-params]), the IRS Direct File "Fact Graph" for reasoning about partly completed returns ([Direct File repository][df-repo]; [ESP chapter][df-esp]), and Catala's approach of writing code next to the legislative text it implements ([Catala][catala-gh]).
- **Licences.** canadian-income-tax (GPL-3.0-or-later), Catala (Apache-2.0) and the MIT or Apache-licensed packages are compatible with GPL-3.0. The AGPL-3.0 projects (PolicyEngine Canada, t4127-engine) can only be combined as separate modules, with AGPL terms for those parts ([GNU licence list][gnu-licenses]). The CRA's own forms, guides and XML schemas are covered by the canada.ca terms, which require written permission to reproduce them for commercial redistribution ([canada.ca terms][gc-terms]). That matters for a GPL project that might bundle them (see [Licence compatibility](#6-licence-compatibility-with-taxeroo)).

| Project | Covers | Language | Licence | Status | Fit with GPL-3.0 |
|---|---|---|---|---|---|
| [canadian-income-tax](#1-canadian-income-tax) | Personal T1 return, some provincial forms | Haskell | GPL-3.0-or-later ([Hackage][cit-hackage]) | Released yearly; 2025.1 uploaded 2026-03-15 ([Hackage][cit-hackage]) | Compatible |
| [LibrePlanet Ontario FLCTPSP](#2-libreplanet-ontario-flctpsp) | Planned personal-tax software | None written | None stated | No activity found after late 2017 | Nothing to reuse |
| [PolicyEngine Canada](#policyengine-canada) | Tax-benefit microsimulation ([PyPI][pe-pypi]) | Python | AGPL-3.0 ([PyPI, v0.39.0][pe-pypi]) | Releases through 0.99.2, 2026-11-11 ([PyPI][pe-pypi]) | Separate modules only |
| [t4127-engine](#payroll-deduction-libraries) | Payroll deductions (CRA T4127) | Python | AGPL-3.0-or-later ([PyPI][t4127-engine]) | 0.1.0, 2026-05-14, beta ([PyPI][t4127-engine]) | Separate modules only |
| [cdn-payroll](#payroll-deduction-libraries) | Payroll deductions, Ontario, 2025 only | Rust | MIT OR Apache-2.0 ([Cargo.toml][cdn-payroll-cargo]) | 0.1.1, incomplete ([README][cdn-payroll]) | Compatible |
| [@classytic/ledger-ca](#bookkeeping-and-gifi) | GIFI accounts, GST/HST codes (claimed) | JavaScript | MIT ([pkgstats][ledger-ca-pkgstats]) | 0.8.0, updated 2026-12-05 ([Socket][ledger-ca-socket]) | Compatible; claims unverified |
| [Catala](#catala) | Language for writing law as code | OCaml | Apache-2.0 ([GitHub][catala-gh]) | Research project; 1.3.2 latest ([ocaml.org][catala-ocaml]) | Compatible |
| [IRS Direct File](#irs-direct-file-and-the-fact-graph) | US individual returns | Scala, others | US public domain; CC0 reported ([FAS][df-fas]; [secondary][df-braindetox]) | Archived ([repository][df-repo]) | Compatible if CC0 is confirmed |

---

## 1. canadian-income-tax

### What it is

- A Haskell package by Mario Blažević that completes Canadian personal income tax forms. Licence "GPL-3.0-or-later"; source at `github.com/blamario/canadian-income-tax` ([Hackage, main page][cit-hackage-main]).
- Versions follow the tax year: 2022.1 through 2025.1. The latest, 2025.1, was uploaded on 2026-03-15 ([Hackage][cit-hackage]).
- It ships two programs: `complete-canadian-taxes` (command line) and `serve-canadian-taxes` (a local web interface) ([Hackage][cit-hackage]; [README][cit-readme]). The author also runs a hosted version at taxell.ca, which he says "guarantees your privacy by not preserving any data whatsoever" ([2025.0 post][cit-d2025]; [2024 post][cit-d2024a]).
- The audience is people without a Mac or Windows machine and people who "distrust the online tax-filing companies" ([2023 post][cit-d2023]).

### What it covers

- The T1 is "supported and mandatory for all provinces and territories". British Columbia and Ontario also get their 428 and 479 forms, Alberta and Manitoba their 428. Elsewhere "only the T1 form and several federal schedules are getting completed at this time" ([README][cit-readme]).
- Federal schedules 6, 7, 9 and 11 were added in 2023.0, and Schedule 8 in 2024.0. T4 slips can be read from fillable PDFs ([changelog][cit-changelog]; [README][cit-readme]).
- The source has separate modules for the T1, the T4, each federal schedule, and each province's forms and field names ([2024.0.0.1 source listing][cit-src]).
- No corporate (T2), non-profit, GST/HST or other slip forms are mentioned on any page read ([README][cit-readme]; [changelog][cit-changelog]; [source listing][cit-src]).
- The author says it handles "only the boring, deterministically computable parts of the tax return. The creative parts are up to the user" ([2024 post][cit-d2024a]).

### How it works

- The user downloads the CRA's fillable PDF forms, and the program fills them in ([README][cit-readme]). It needs `pdftk` installed to convert between PDF and FDF form data ([README][cit-readme]).
- The author describes three parts for each form: "the form type as an HKD record, the mapping of record fields to FDF form fields, and the equations for completing the form" ([2024.0 post][cit-d2024]).
- Provincial T1 forms "look similar, but there are subtle differences between different provinces and territories" ([T1 module docs][cit-t1docs]). They are "actually different PDFs" ([2024 post][cit-d2024a]), so each province has its own field-name table ([source listing][cit-src]).
- There is no official field specification. The author says he "had to reverse-engineer it from the PDFs" and that "There are no checks in PDFs" ([2024.0 thread][cit-d2024]).
- The 2023.0 source package includes a CRA form: `data/T1/pdf/5010-r-fill-22e.pdf` is a 2022 "Income Tax and Benefit Return", form 5010-R ([bundled PDF][cit-pdf]). The current README tells users to download the forms from canada.ca instead ([README][cit-readme]). Whether later versions still bundle forms was not checked.

### Testing and versioning

- Test suites were added in 2023.0 and regression tests in 2024.0 ([changelog][cit-changelog]).
- The author: "The test suite checks that the fields are all there and that the calculations are idempotent and non-cyclic", and also "I have no way of knowing if they are correct" ([2024.0 thread][cit-d2024]).
- Each tax year brings breaking changes. For example, 2024.0 "Renamed some T1 fields" ([changelog][cit-changelog]). The 2025.0 release had "no new features ..., only the updates mandated by the changes in the tax itself" ([2025.0 post][cit-d2025]).
- Hackage reports "All reported builds failed as of 2026-03-15" ([Hackage][cit-hackage]). The cause was not investigated.

### E-filing

- The README says the output "has not been verified by CRA", that the user must check the forms and mail the return, and that the CRA's "NETFILE protocol is not open to the public so far" ([README][cit-readme]).
- In March 2025 the author wrote that he had applied for NETFILE access but "the software wasn't accepted for this year, because it was lacking some undocumented technical requirements" ([2024.0 post][cit-d2024]).
- In February 2026 he wrote that the "CRA has unfortunately declined to even consider the application for interview last year", and "Maybe this year CRA will relent" ([2025.0 post][cit-d2025]).
- NETFILE is the personal (T1) e-filing service. Taxeroo's T2 would go through the separate Corporation Internet Filing service ([scope note](./scope.md#electronic-filing-requirements)), so this is related evidence, not the same process.

### What Taxeroo can reuse or learn

- **Code reuse is limited.** The code is Haskell and covers only the T1. Its licence would allow reuse (see [section 6](#6-licence-compatibility-with-taxeroo)), but little of it carries over to the T2 unless Taxeroo is also written in Haskell.
- **The three-part form structure is worth copying:** a typed model of each form, a separate map from model fields to PDF field names, and the calculation rules ([2024.0 post][cit-d2024]). That keeps a yearly PDF change from touching the tax rules.
- **Expect PDF field names to change every year and to differ between forms that look alike.** Keep field maps per form edition and test that every field exists, as this project does ([T1 module docs][cit-t1docs]; [2024.0 thread][cit-d2024]).
- **Internal-consistency tests are not enough.** The author himself cannot tell whether the results are correct ([2024.0 thread][cit-d2024]). Taxeroo's rule of testing against CRA worked examples covers that gap (`NIGHTLY.md`, Rules).
- **Its NETFILE experience is evidence for the certification research.** An individual open-source developer's application was turned down over "undocumented technical requirements" ([2024.0 post][cit-d2024]).

---

## 2. LibrePlanet Ontario: FLCTPSP

### What it was

- The "Free/Libre Canadian Tax Preparation Software Project fondly known as FLCTPSP", from the LibrePlanet Ontario group, which "identified a need to have Free Software for the preparation of Canadian tax returns" ([FLCTPSP page][lp-flctpsp]).
- The planning refers to the T1 forms and to individuals filing their own returns ([FLCTPSP page][lp-flctpsp]). No corporate or non-profit work is proposed.
- It started from a 2016 mailing-list post by Greg Knittl, who could "find no NetFile certified free (as in libre) software" that runs on Linux ([May 2016 post][lp-ml-2016-05]).

### Status

- No repository, program or licence is named on any page read. The page's repository section is empty ([FLCTPSP page][lp-flctpsp]).
- The group page still lists "Developing free software tools for working with Canadian Tax data from an XML file" as an active project. Its last listed meeting is 24 November 2017 ([group page][lp-group]).
- At the October 2017 meeting, a legal clinic (CIPPIC) contact said the project was "low on the list of priorities" for the clinic ([October 2017 notes][lp-2017-10]). No later activity was found.

### What it found

- "It would greatly simplify the project to be able to decouple the tax calculations and the electronic submission" ([FLCTPSP page][lp-flctpsp]). The plan split the work into a tax-calculation base that needs no certification and a separate certified NETFILE component.
- On paper filing (written around 2016, about T1 returns): "there is no requirement to certify software that submits on paper" ([FLCTPSP page][lp-flctpsp]).
- "As of 2016-07-02 Linux is not listed as a platform on the CRA Software Developer's Application for NetFile" ([FLCTPSP page][lp-flctpsp]).
- In the group's July 2016 discussion, members noted that the NETFILE developer application asks for the "name of corporation, partnership or sole proprietor", and that an unincorporated volunteer group is none of those ([July 2016 thread][lp-ml-2016-07]). Who would apply for certification for Taxeroo is an open question for the certification task. *(Added 2026-12-15: the 2016 application form confirms this, and the CRA refused a member's NETFILE application that July on free-software grounds. See the [certification note](./certification.md#3-has-open-source-software-been-certified).)*
- The group suggested people could submit returns themselves: "Access to My Account would work well for us, people would perform the submission themselves" ([October 2017 notes][lp-2017-10]).
- In a 2017 reply on the LibrePlanet discussion list, Daniel Pocock suggested building on double-entry accounting systems "such as PostBooks or Tryton" and argued that the CRA should publish its API ([libreplanet-discuss, March 2017][lp-discuss-2017]).

### Other free-software tax efforts it links to

- The LibrePlanet "Tax Liberation" page is mostly a US campaign aimed at the IRS. It lists FLCTPSP as a "Past LP wiki initiative" ([Tax Liberation][lp-taxlib]).
- The "LibreTaxes" page lists efforts by country, mainly Brazil's IRPF-Livre. Its Canada and Ontario sections are empty ([LibreTaxes][lp-libretaxes]).

---

## 3. Other Canadian open-source work

### PolicyEngine Canada

- A "Microsimulation model for Canada's tax-benefit system", licensed GNU Affero GPL v3 ([PyPI, v0.39.0][pe-pypi]). The newest release listed is 0.99.2, dated 2026-11-11 ([PyPI][pe-pypi]). The licence of that release was not checked.
- PolicyEngine's GitHub page says its software models the US and UK systems "using our microsimulation framework based on OpenFisca", and lists policyengine-canada among its core repositories as a "Canada tax-benefit microsimulation model" ([PolicyEngine on GitHub][pe-org]). Whether the Canadian model covers any corporate tax was not confirmed.
- **The idea worth borrowing is the parameter format.** Parameters are YAML files under a `parameters/` folder. Each has a dated value history, and its metadata can include a label, a unit and a `reference` list of source links ([parameters docs][pe-params]). Two examples from the docs, combined into one file:

  ```yaml
  description: The UK provides this Child Benefit per child.
  metadata:
      label: Child Benefit
      period: year
      unit: currency-GBP
      reference:
          - label: GOV.UK | Child Benefit
            href: https://www.gov.uk/government/publications/child-benefit-rates-and-thresholds/child-benefit-rates-and-thresholds
  values:
      2019-04-01: 20.00
  ```

  This is close to what `NIGHTLY.md` asks for in the `data/` folder: year-specific rates, each with its source next to it. Taxeroo can design its own format along the same lines without using PolicyEngine code.

### Payroll deduction libraries

Calculating payroll deductions is not on Taxeroo's task list, but these libraries show how others test against CRA material.

- **t4127-engine** (Python, AGPL-3.0-or-later) implements "the CRA's T4127 formulas for all provinces and territories" except Quebec provincial tax, for the 122nd edition (January 2026) ([PyPI][t4127-engine]). It reports 92,035 passing tests, most of them checking every row of the CRA's published T4032 Ontario tables, plus comparisons with the CRA's PDOC calculator ([PyPI][t4127-engine]). These are the project's own claims.
- **cdn-payroll** (Rust, MIT OR Apache-2.0) is based on the 120th edition. Its README says it covers only Ontario provincial tax, that "unit testing [is] incomplete", and that "calculations currently only work for CY 2025" ([README][cdn-payroll]; [Cargo.toml][cdn-payroll-cargo]).
- **Lesson:** where the CRA publishes tables or a calculator, test against every row or case, not only a few examples, as t4127-engine does ([PyPI][t4127-engine]).

### Bookkeeping and GIFI

- **GnuCash.** In 2014 a user asked on the GnuCash list whether a GIFI-coded chart of accounts had ever been made. The reply was "I actually never did anything with it. Sorry" ([2014 question][gnucash-2014a]; [2014 reply][gnucash-2014b]). In 2015 another user offered a GIFI code list "available in a text file", but no file was shared in the thread ([2015 thread][gnucash-2015]). No GIFI chart of accounts for GnuCash was found.
- **A GIFI code list gist.** A GitHub gist named `gifi-codes.html` holds an HTML copy of "Appendix A – Complete listing of the GIFI items". It states no source and no licence, and was last active 2023-06-24 ([gist][gifi-gist]). It should not be reused. Taxeroo's GIFI table should be built from the CRA's GIFI guide, RC4088 ([RC4088][rc4088]), with a citation.
- **Odoo.** Odoo's Canadian localization (modules `l10n_ca`, `l10n_ca_reports` and others) provides a Canadian chart of accounts, default sales taxes, a fiscal position per province or territory, and Canadian balance sheet and profit-and-loss reports ([Odoo 19 docs][odoo-ca]). The documentation does not mention GIFI codes or any CRA return. No licence is stated on that page.
- **@classytic/ledger-ca** (JavaScript, MIT) describes itself as a "Canada country pack for @classytic/ledger — GIFI chart of accounts, GST/HST/PST/QST tax codes, CRA return" ([Socket][ledger-ca-socket]; [pkgstats][ledger-ca-pkgstats]). Its README claims GIFI validity checks ("the T2 GIFI checks") and a module to "Parse and generate CRA Corporate Online Return files" ([Socket][ledger-ca-socket]). It is new (version 0.8.0, last updated 2026-12-05), and its source repository could not be found from the package metadata ([pkgstats][ledger-ca-pkgstats]). None of its claims were checked. It is worth a closer look in a later session (see [open items](#open-items-to-verify)).

### Government open-source code

- The Government of Canada's open-source code inventory lists no Canada Revenue Agency projects and nothing on GIFI, T2 or rules as code. The only tax-related entry is a City of Sault Ste. Marie parser for municipal property assessment files ([open source code inventory][gc-code]). Part of the inventory page was read only in summary.
- In 2020, Code for Canada fellows began work with Employment and Social Development Canada on a "Policy Difference Engine", a rules-as-code tool for measuring the effect of rule changes ([Code for Canada][pde]). The post does not link any source code.

---

## 4. Official CRA material that works like prior art

These are not open-source projects, but they define what Taxeroo would have to produce or connect to.

### XML schemas for T4 and T5 slips

- The CRA publishes downloadable schema packages: `xmlschm1-26-3.zip` (version 1-26-3, last updated December 23, 2025) for 2026, and `xmlschm1-27-1.zip` (version 1-27-1, last updated September 23, 2026), described as "The final version for the 2027 schema package" ([get ready to file][cra-xml-ready]).
- The same page has a branch for filers who write their own files: "If you do not use commercial software or the Web Forms: Option 2" ([get ready to file][cra-xml-ready]). No certification requirement is stated on the pages read ([get ready to file][cra-xml-ready]; [XML specifications][cra-xml-specs]).
- Validation is up to the filer: "You can download validating parsers from the Internet. The software is not provided or supported by the CRA" ([get ready to file][cra-xml-ready]). Since January 2026, further "Online Validations" run after the schema check and report errors in a Return Error Report ([what's new 2026][cra-xml-new-2026]).
- Every submission needs a T619 Electronic Transmittal record ([XML specifications][cra-xml-specs]). The 2026 T619 version is accepted "until December 22, 2026", and the 2027 version from January 11, 2027 ([XML specifications][cra-xml-specs]; [T619 2026][cra-t619-2026]). Element-level rules are on per-slip pages such as the [T5 2026 specification][cra-t5-2026].
- This supports the [scope note's](./scope.md#implications-for-taxeroo) finding that slips may be filed without certified software. The certification task should still confirm it. *(Confirmed 2026-12-15: see the [certification note](./certification.md#5-slips-and-the-t3010).)*

### Certified T2 software

- The CRA's list of software certified for Corporation Internet Filing names more than a dozen commercial products, from developers such as Wolters Kluwer, Intuit, Thomson Reuters and Xero ([CIF software][cif-software]). In the part of the page read word for word, none is described as free or open source. The rest of the page was read only in summary.
- The page says the CRA "certifies commercial tax preparation software packages", and that certification means the developer "has gone through a process with the CRA to establish that the particular package is compatible" ([CIF software][cif-software]). It does not describe that process. That is for the certification task.
- T2 Auto-fill, which downloads CRA data into tax software, is available only through T2-certified software that offers it ([T2 Auto-fill][t2-autofill]). The page was last modified in 2019.

---

## 5. Approaches from outside Canada

### IRS Direct File and the Fact Graph

- In June 2025 the IRS "released to the public the vast majority of the code used to develop its Direct File program" ([Accounting Today][df-accountingtoday]). The repository is now archived: "no longer maintained", and "should **not** be used in production systems" ([repository][df-repo]).
- Licence: "As a work of the United States Government, this project is in the public domain within the United States of America" ([FAS][df-fas]). A secondary source reports that outside the United States the code is dedicated under CC0 1.0 Universal ([braindetox, secondary][df-braindetox]). The LICENSE file itself could not be read (see [open items](#open-items-to-verify)).
- The **Fact Graph** is "a declarative, XML-based knowledge graph data structure that is designed to reason about incomplete information, such as a partially completed tax return". It is written in Scala and runs on both the server and, through Scala.js, the browser ([repository][df-repo]). The README adds that it "is not domain-specific, and it may be useful to revenue agencies and as a reference for business rules engine implementations" ([repository][df-repo]).
- The tax logic is kept apart from the interface, in three layers: an XML specification (FactML), a rules engine (Factual) and a UI library (Formative) ([ESP chapter][df-esp]). The authors note that "The documentation of the specification is incomplete" ([ESP chapter][df-esp]).
- The questions and logic were "developed in close collaboration with the IRS Office of Chief Counsel, as well as the associated test cases and scenarios" ([repository][df-repo]).
- A community fork, OpenFile, describes itself as "a free tax tool forked from IRS Direct File". Its README says "As of November 2025, the official Direct File project is indefinitely suspended" ([OpenFile README, via a third-party reader][openfile]).
- A May 2026 chapter by Jennifer Thomas, Chris Given and Gabriel Zucker names Canada as a candidate country for this approach, because it "is still lacking a free, public tax filing tool" ([ESP chapter][df-esp]).
- **Relevance to Taxeroo.** The T2 decides which schedules are needed through yes/no questions on its early pages ([scope note](./scope.md#common-schedules)). A graph of facts that knows which answers are still missing fits that structure. The test-scenario approach also matches Taxeroo's rules. Reusing Direct File code would depend on confirming its licence outside the US, and on its US-specific content being replaceable.

### Catala

- Catala is a "Programming language for literate programming law specification", "a domain-specific language for deriving faithful-by-construction algorithms from legislative texts", from a research project at Inria ([GitHub][catala-gh]). The project calls its compiler "yet unstable" ([GitHub][catala-gh]).
- It is licensed under "the Apache license (version 2)" ([GitHub][catala-gh]; [ocaml.org][catala-ocaml]). The latest version on ocaml.org is 1.3.2 ([ocaml.org][catala-ocaml]).
- **Relevance to Taxeroo.** In Catala, the code is written next to the passage of law it implements. That is the same idea as Taxeroo's rule of putting each citation next to the code or data it supports ([GitHub][catala-gh]; `NIGHTLY.md`, Rules). Adopting the language itself would be a large step for an unstable research compiler. The literate style could be copied in any language, for example by quoting the T4012 or Income Tax Act passage in each rule's documentation.

---

## 6. Licence compatibility with Taxeroo

Taxeroo is licensed under the GPL version 3 (`LICENSE`). *(Decided 2026-12-15: GPL-3.0-or-later, with AGPL-3.0 code allowed as separate modules that keep their own licence. See `NIGHTLY.md`, Rules.)* *(Decided 2026-12-16: to keep the option of relicensing Taxeroo for a CRA-certified build, code reused in the core must be permissive or public domain. GPL and AGPL code from other projects, including canadian-income-tax, is allowed only as separate, removable modules. For the GPL-3.0-or-later row below, read "Can be combined" as "only as a separate module".)* Compatibility below is as stated on the FSF's [licence list][gnu-licenses], which says: "Unless otherwise specified, compatible licenses are compatible with both GPLv2 and GPLv3."

| Licence | Used by | Basis | What it means for Taxeroo |
|---|---|---|---|
| GPL-3.0-or-later | canadian-income-tax | "or any later version" lets the code be used under GPLv3 ([LICENSE, s. 14](../../LICENSE)) | Can be combined with Taxeroo's code |
| Apache-2.0 | Catala; cdn-payroll (dual) | "compatible with version 3 of the GNU GPL" ([GNU][gnu-licenses]) | Can be combined |
| Expat (MIT) | @classytic/ledger-ca; cdn-payroll (dual) | "compatible with the GNU GPL" ([GNU][gnu-licenses]) | Can be combined |
| AGPL-3.0 | PolicyEngine Canada; t4127-engine | "technically not compatible with GPLv3 in a strict sense", but separate modules under each licence can be combined under section 13 of both ([GNU][gnu-licenses]) | Only as separate modules, which keep their AGPL terms |
| Public domain / CC0 | IRS Direct File | "Public domain material is compatible with the GNU GPL" ([GNU][gnu-licenses]). The CC0 entry itself was not read word for word | Likely compatible; confirm the LICENSE file and the CC0 entry first |
| No licence stated | GIFI gist; FLCTPSP | n/a | Do not reuse |

### CRA material

- The canada.ca terms allow reproduction "in whole or in part for non-commercial purposes", provided the copy is accurate, the source is named, and it is marked as a copy ([canada.ca terms][gc-terms]).
- Commercial redistribution is different: "you may not reproduce materials on this site, in whole or in part, for the purposes of commercial redistribution" without "prior written permission from the copyright administrator" ([canada.ca terms][gc-terms]).
- The GPL lets anyone sell copies of Taxeroo. Bundling CRA PDF forms, guides or schema files in the repository could therefore conflict with these terms. canadian-income-tax bundled at least one CRA form in an earlier release ([bundled PDF][cit-pdf]) but now tells users to download the forms themselves ([README][cit-readme]).
- The terms page does not mention the Open Government Licence – Canada ([canada.ca terms][gc-terms]). That licence is listed by the Open Definition as conformant for content and data, but as "Non-reusable. For use by the Canadian Federal government" ([Open Definition][od-licenses]). Whether any CRA material Taxeroo needs (the GIFI list, the XML schemas) is published under it was not found.
- Whether short factual extracts, such as GIFI codes or tax rates with citations, count as reproducing CRA materials is a legal question this note cannot answer. It is listed under [open items](#open-items-to-verify).

---

## 7. Implications for Taxeroo

These are observations from the sources above, not decisions. The decisions are logged as questions for Will in `NIGHTLY.md`.

1. **Nothing can serve as a starting codebase for the T2.** The closest project, canadian-income-tax, covers only the T1 and is written in Haskell ([README][cit-readme]). Taxeroo would start its corporate-return code from scratch, borrowing designs rather than code.
2. **Keep calculation, form mapping and filing separate.** canadian-income-tax separates the form model, the PDF field map and the calculations ([2024.0 post][cit-d2024]). FLCTPSP argued for separating calculation from e-filing ([FLCTPSP page][lp-flctpsp]). Direct File separates the rules from the interface ([ESP chapter][df-esp]). For Taxeroo this would mean a T2 engine that does not depend on whether the output is a PDF, a printable summary or, later, a certified e-file.
3. **Store rates as dated values with references, in data files.** PolicyEngine's YAML parameters show one working format ([parameters docs][pe-params]). The project-skeleton task can design Taxeroo's `data/` layout along those lines.
4. **Test against CRA material, not only internal consistency.** canadian-income-tax's author cannot tell whether his results are correct ([2024.0 thread][cit-d2024]). t4127-engine tests every row of the CRA's published tables ([PyPI][t4127-engine]).
5. **Don't commit CRA files until the reuse terms are settled.** Download forms and schemas from canada.ca at build or run time, and record the URL and version used ([canada.ca terms][gc-terms]). *(Decided 2026-12-15: CRA files may be committed under `third_party/cra/`. They sit outside the GPL, and `README.md` notes that they may not be sold or redistributed commercially.)*
6. **Certification may be hard to get for an open-source project.** One open-source developer's NETFILE application was refused over undocumented requirements ([2024.0 post][cit-d2024]; [2025.0 post][cit-d2025]). In 2016 the NETFILE developer application asked for a corporation, partnership or sole proprietor as the applicant, according to the LibrePlanet group's discussion ([July 2016 thread][lp-ml-2016-07]). The certification task should check whether the same applies to Corporation Internet Filing. *(2026-12-15: no public CRA page was found that says who may apply for T2 certification. See the [certification note](./certification.md#4-who-may-apply).)*
7. **There is a gap Taxeroo could fill early.** A GIFI-coded chart of accounts for GnuCash was asked for in 2014 and 2015 and never shared ([2014 thread][gnucash-2014a]; [2015 thread][gnucash-2015]). A cited GIFI table would serve that need as well as the T2.

## Open items to verify

- The IRS Direct File LICENSE text (is it CC0 1.0 outside the US?), and the CC0 entry on the [GNU licence list][gnu-licenses], which was only read in summary.
- PolicyEngine Canada: the licence of the current release (0.99.2), whether it models any corporate tax, and how its Canadian parameters cite sources.
- canadian-income-tax: whether releases after 2023.0 still bundle CRA PDF forms, and why Hackage reports failed builds.
- @classytic/ledger-ca: its source repository, and whether its GIFI checks and "Corporate Online Return" files are real and follow a CRA specification.
- Odoo's Canadian localization: its licence, and whether any GIFI mapping exists in the code rather than the docs.
- An `openfisca-canada-dts` repository under ESDC's DTS-STN organization appeared in search results only through a mirror site. It was not checked.
- Whether the CRA publishes the GIFI list, the T4/T5 XML schemas or its forms under the Open Government Licence – Canada anywhere.
- Whether factual values taken from CRA publications and stored in data files, such as GIFI codes and rates with citations, count as reproducing CRA material under the [canada.ca terms][gc-terms]. The README notice covers whole files in `third_party/cra/`, not these values.
- Projects not reviewed: OpenTaxSolver (US), and the Brazilian projects listed on [LibreTaxes][lp-libretaxes].

## Sources

All pages except RC4088 were read for this note on 2026-12-13. Many were served from cached copies taken between 2026-10 and 2026-12. "Date" is the page's "Date modified" for canada.ca pages, and the post, upload or release date for others.

| Key | Page | Version / applies to | Date |
|---|---|---|---|
| cit-hackage | [canadian-income-tax on Hackage (mirror)][cit-hackage] | Latest 2025.1 | Uploaded 2026-03-15 |
| cit-hackage-main | [canadian-income-tax on Hackage][cit-hackage-main] | Cached copy listing up to 2024.0 | Uploaded 2025-03-09 |
| cit-readme | [canadian-income-tax README][cit-readme] | 2024.1.0.1 | n/a |
| cit-changelog | [canadian-income-tax changelog][cit-changelog] | 2022.1–2024.1 | n/a |
| cit-t1docs | [Tax.Canada.T1 module docs][cit-t1docs] | 2024.0 | n/a |
| cit-src | [Source listing, src/Tax/Canada][cit-src] | 2024.0.0.1 | n/a |
| cit-pdf | [Bundled PDF 5010-r-fill-22e.pdf][cit-pdf] | 2023.0 package; form 5010-R E (22) | n/a |
| cit-d2023 | [A command-line application written in Haskell for Canadian taxes][cit-d2023] | Haskell Discourse | 2023-04-10 |
| cit-d2024a | [Do your taxes with Haskell!][cit-d2024a] | Haskell Discourse | 2024-03-03 |
| cit-d2024 | [Canadian-income-tax version 2024.0][cit-d2024] | Haskell Discourse, with replies | 2025-03-10 |
| cit-d2025 | [Canadian-income-tax version 2025.0][cit-d2025] | Haskell Discourse | 2026-02-28 |
| lp-flctpsp | [LibrePlanet Ontario/FLCTPSP][lp-flctpsp] | Wiki page | No date shown |
| lp-group | [Group: LibrePlanet Ontario][lp-group] | Wiki page | No date shown |
| lp-2017-10 | [LibrePlanet Ontario meeting notes, 2017-10][lp-2017-10] | Meeting of 2017-10-24 | No date shown |
| lp-taxlib | [Tax Liberation][lp-taxlib] | Wiki page | No date shown |
| lp-libretaxes | [LibreTaxes][lp-libretaxes] | Wiki page | No date shown |
| lp-ml-2016-05 | [Canadian .tax file layout (lp-ca-on)][lp-ml-2016-05] | Mailing list | 2016-05-01 |
| lp-ml-2016-07 | [RC4018 Electronic Filers Manual (lp-ca-on)][lp-ml-2016-07] | Mailing list | 2016-07-01 |
| lp-discuss-2017 | [Re: free and libre tax software (libreplanet-discuss)][lp-discuss-2017] | Mailing list | 2017-03-25 |
| pe-pypi | [policyengine-canada on PyPI][pe-pypi] | 0.39.0 page; lists 0.99.2 | 0.39.0: 2023-02-21; 0.99.2: 2026-11-11 |
| pe-org | [PolicyEngine on GitHub][pe-org] | Organization page | n/a |
| pe-params | [PolicyEngine Core: writing parameters][pe-params] | Documentation | n/a |
| t4127-engine | [t4127-engine on PyPI][t4127-engine] | 0.1.0; T4127 122nd edition | 2026-05-14 |
| cdn-payroll | [cdn-payroll README][cdn-payroll] | 0.1.1; T4127 120th edition | n/a |
| cdn-payroll-cargo | [cdn-payroll Cargo.toml][cdn-payroll-cargo] | 0.1.1 | n/a |
| ledger-ca-socket | [@classytic/ledger-ca on Socket][ledger-ca-socket] | 0.8.0 | Updated 2026-12-05 |
| ledger-ca-pkgstats | [@classytic/ledger-ca on pkgstats][ledger-ca-pkgstats] | 0.8.0 | n/a |
| gifi-gist | [gifi-codes.html (gist)][gifi-gist] | Unknown RC4088 edition | Last active 2023-06-24 |
| gnucash-2014a | [GIFI-coded Chart of Accounts for GNUCash][gnucash-2014a] | gnucash-user | 2014-01-25 |
| gnucash-2014b | [Re: GIFI-coded Chart of Accounts for GNUCash][gnucash-2014b] | gnucash-user | 2014-01-29 |
| gnucash-2015 | [Re: Canadian Tax Reporting - GIFI ??][gnucash-2015] | gnucash-user | 2015-04-06 |
| odoo-ca | [Odoo 19: Canada fiscal localization][odoo-ca] | Odoo 19.0 docs | n/a |
| rc4088 | [RC4088 General Index of Financial Information][rc4088] | RC4088(E) Rev. 23; read for the scope note on 2026-12-11, not re-read | 2023-08-23 |
| gc-code | [Government of Canada open source code inventory][gc-code] | Inventory page | n/a |
| pde | [Introducing the Policy Difference Engine][pde] | Code for Canada blog | 2020-11-27 |
| cra-xml-ready | [Get ready to file (information returns)][cra-xml-ready] | Schema packages 1-26-3 and 1-27-1 | 2026-10-16 |
| cra-xml-specs | [XML specifications for all information return types][cra-xml-specs] | 2026 and 2027 | 2026-10-16 |
| cra-xml-new-2026 | [What's new for 2026 (information returns)][cra-xml-new-2026] | 2026 | 2025-10-07 |
| cra-t619-2026 | [T619 Electronic Transmittal, 2026][cra-t619-2026] | 2026V4 | 2026-01-14 |
| cra-t5-2026 | [T5 XML specification, 2026][cra-t5-2026] | 2026V4 | 2026-02-03 |
| cif-software | [Corporation Internet Filing: software][cif-software] | Current list | 2026-09-04 |
| t2-autofill | [About T2 Auto-fill][t2-autofill] | Current | 2019-08-20 |
| gc-terms | [canada.ca Terms and conditions][gc-terms] | Current | 2025-09-05 |
| od-licenses | [Open Definition: conformant licenses][od-licenses] | Current | No date shown |
| gnu-licenses | [GNU: Various licenses and comments about them][gnu-licenses] | Current | No date shown |
| df-repo | [IRS-Public/direct-file][df-repo] | Archived repository | n/a |
| df-accountingtoday | [IRS releases source code for Direct File (Accounting Today)][df-accountingtoday] | News | 2025-06-05 |
| df-fas | [The Direct File dream lives on (FAS)][df-fas] | Article by Merici Vinton | 2025-06-13 |
| df-esp | [Chapter 9: Direct File, Fact Graph, and a new way of building civic technology products (ESP)][df-esp] | Thomas, Given and Zucker | May 2026 |
| df-braindetox | [IRS Direct File source repository (braindetox, secondary)][df-braindetox] | Secondary blog post | 2026-11-17 |
| openfile | [OpenFile README (third-party reader)][openfile] | Mirror of github.com/openfiletax/openfile | n/a |
| catala-gh | [Catala on GitHub][catala-gh] | Repository page | n/a |
| catala-ocaml | [Catala on ocaml.org][catala-ocaml] | 1.1.0 page; latest 1.3.2 | n/a |

[cit-hackage]: https://hackage-content-origin.haskell.org/package/canadian-income-tax
[cit-hackage-main]: https://hackage.haskell.org/package/canadian-income-tax
[cit-readme]: https://hackage.haskell.org/package/canadian-income-tax-2024.1.0.1/src/README.md
[cit-changelog]: https://hackage.haskell.org/package/canadian-income-tax-2024.1/changelog
[cit-t1docs]: https://hackage.haskell.org/package/canadian-income-tax-2024.0/docs/Tax-Canada-T1.html
[cit-src]: https://hackage.haskell.org/package/canadian-income-tax-2024.0.0.1/src/src/Tax/Canada
[cit-pdf]: https://hackage.haskell.org/package/canadian-income-tax-2023.0/src/data/T1/pdf/5010-r-fill-22e.pdf
[cit-d2023]: https://discourse.haskell.org/t/a-command-line-application-written-in-haskell-for-canadian-taxes/6123
[cit-d2024a]: https://discourse.haskell.org/t/do-your-taxes-with-haskell/8942
[cit-d2024]: https://discourse.haskell.org/t/canadian-income-tax-version-2024-0/11586
[cit-d2025]: https://discourse.haskell.org/t/canadian-income-tax-version-2025-0/13748
[lp-flctpsp]: https://libreplanet.org/wiki/Group:LibrePlanet_Ontario/FLCTPSP
[lp-group]: https://libreplanet.org/wiki/Group:LibrePlanet_Ontario
[lp-2017-10]: https://libreplanet.org/wiki/Group:LibrePlanet_Ontario/Meeting_Notes/2017-10
[lp-taxlib]: https://www.libreplanet.org/wiki/Tax_Liberation
[lp-libretaxes]: https://libreplanet.org/wiki/LibreTaxes
[lp-ml-2016-05]: https://lists.libreplanet.org/archive/html/libreplanet-ca-on/2016-05/msg00000.html
[lp-ml-2016-07]: https://lists.libreplanet.org/archive/html/libreplanet-ca-on/2016-07/msg00000.html
[lp-discuss-2017]: https://www.mail-archive.com/libreplanet-discuss@libreplanet.org/msg03948.html
[pe-pypi]: https://pypi.org/project/policyengine-canada/0.39.0
[pe-org]: https://www.github.com/PolicyEngine
[pe-params]: https://policyengine.github.io/policyengine-core/usage/parameters.html
[t4127-engine]: https://pypi.org/project/t4127-engine/
[cdn-payroll]: https://docs.rs/crate/cdn-payroll/latest/source/README.md
[cdn-payroll-cargo]: https://docs.rs/crate/cdn-payroll/latest/source/Cargo.toml
[ledger-ca-socket]: https://socket.dev/npm/package/@classytic/ledger-ca
[ledger-ca-pkgstats]: https://www.pkgstats.com/pkg:@classytic/ledger-ca
[gifi-gist]: https://gist.github.com/Connoropolous/d9c5a4c97fde01ce50a9fd6ad2635ca0
[gnucash-2014a]: https://lists.gnucash.org/pipermail/gnucash-user/2014-January/052499.html
[gnucash-2014b]: https://lists.gnucash.org/pipermail/gnucash-user/2014-January/052562.html
[gnucash-2015]: https://lists.gnucash.org/pipermail/gnucash-user/2015-April/059827.html
[odoo-ca]: https://www.odoo.com/documentation/19.0/applications/finance/fiscal_localizations/canada.html
[rc4088]: https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/rc4088/general-index-financial-information-gifi.html
[gc-code]: https://code.open.canada.ca/en/open-source-codes.html
[pde]: https://codefor.ca/blog/introducing-the-policy-difference-engine
[cra-xml-ready]: https://www.canada.ca/en/revenue-agency/services/e-services/filing-information-returns-electronically-t4-t5-other-types-returns-overview/filing-information-returns-electronically-t4-t5-other-types-returns-what-you-should-know-before.html
[cra-xml-specs]: https://www.canada.ca/en/revenue-agency/services/e-services/filing-information-returns-electronically-t4-t5-other-types-returns-overview/xml-specs.html
[cra-xml-new-2026]: https://www.canada.ca/en/revenue-agency/services/e-services/filing-information-returns-electronically-t4-t5-other-types-returns-overview/whats-new-2026.html
[cra-t619-2026]: https://www.canada.ca/en/revenue-agency/services/e-services/filing-information-returns-electronically-t4-t5-other-types-returns-overview/t619-2026.html
[cra-t5-2026]: https://www.canada.ca/en/revenue-agency/services/e-services/filing-information-returns-electronically-t4-t5-other-types-returns-overview/t619-2026/t5-2026.html
[cif-software]: https://www.canada.ca/en/revenue-agency/services/e-services/e-services-businesses/corporation-internet-filing/software.html
[t2-autofill]: https://www.canada.ca/auto-fill-my-t2-return
[gc-terms]: https://www.canada.ca/en/transparency/terms.html
[od-licenses]: https://opendefinition.org/licenses
[gnu-licenses]: https://www.gnu.org/l/license-list.html
[df-repo]: https://github.com/IRS-Public/direct-file
[df-accountingtoday]: https://www.accountingtoday.com/news/irs-releases-source-code-for-direct-file-program-to-public
[df-fas]: https://fas.org/publication/the-direct-file-dream-lives-on/
[df-esp]: https://economicsecurityproject.org/wp-content/uploads/Chapter-9_-Direct-File-fact-graph-and-a-new-way-of-building-civic-technology-products.pdf
[df-braindetox]: https://braindetox.kr/en/posts/irs_direct_file_open_source_repository.html
[openfile]: https://hn.jakechampion.name/reader/https://github.com/openfiletax/openfile
[catala-gh]: https://github.com/catalalang/catala
[catala-ocaml]: https://ocaml.org/p/catala/1.1.0/doc/README.html
