# Nightly work plan

This file drives the scheduled overnight work sessions on this repo. Each session starts fresh with no memory of earlier ones, so **everything a session needs to know lives here**. Edit any part of it: the next session follows whatever it says.

## Goal

Open-source tax software for small businesses and non-profit corporations in Canada.

Working interpretation (edit if it's wrong): a small corporation or non-profit should be able to prepare its federal returns correctly from its own books, see how every number was calculated, and trust the result because each rule is traceable to a CRA source and covered by tests. Accuracy and traceability come before breadth or polish.

### Known constraints

- Filing a T2 over the internet requires CRA-certified software. For tax years starting after 2023, all corporations must file the T2 electronically except insurance corporations, non-resident corporations, corporations reporting in functional currency, and corporations exempt from tax under section 149 of the Income Tax Act. A required e-filer that files on paper is charged a $1,000 penalty. Source: [CRA, Corporation income tax return](https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/corporations/corporation-income-tax-return.html) (modified 2026-11-09); details in `docs/research/scope.md`. *(Corrected 2026-12-11: this line used to say only corporations with more than $1 million in gross revenue must e-file, which was the rule for earlier tax years.)* Early versions should therefore produce complete, reviewable returns for smaller filers. CRA certification is a later milestone, not a starting assumption. **Will, 2026-12-16: deal with T2 certification once there is a working program, not before. He is willing to depart from the GPL in specific ways if that's what certification takes** (see the relicensing rule under Rules). *(Added 2026-12-15: corporations exempt under section 149, which include NPOs under paragraph 149(1)(l), are outside the mandate and may file on paper. Source: [Income Tax Regulations s. 205.1(2)(d)](https://laws-lois.justice.gc.ca/eng/regulations/C.R.C.,_c._945/section-205.1.html); details in `docs/research/certification.md`.)*
- Rates, thresholds and forms change every tax year and differ by province or territory. They should live in versioned data files with their source, not be hard-coded.

## Notes from Will

Write instructions for the next session here. A session handles these first, then deletes the ones it has finished.

- (none yet)

## How each session works

1. Read this whole file, then skim `README.md` and any docs relevant to tonight's task.
2. If there's anything under **Notes from Will**, that comes first.
3. Otherwise take the first unchecked item under **Up next**. If it's too big for one session, split it, do the first piece, and put the remaining pieces back at the top of the list.
4. **Do one task, then stop.** Don't start a second one, even if there's time left. (End-of-week sessions are the exception: see below.)
5. Check the work before committing: run the project's test suite and build once they exist. For research tasks, check that every claim links to its source.
6. If every check passes, commit to `main` with a clear message and push.
7. If a check fails and you can't fix it in this session, leave `main` alone. Push the work to a branch named `claude/nightly-YYYY-MM-DD` and explain in the log what's broken.
8. In the same commit, update this file:
   - tick the task off
   - add a log entry at the top of **Log**: the date, what changed, and what should come next
   - add any new tasks you found to **Up next** or **Later**
   - put decisions that belong to Will under **Questions for Will** instead of guessing
9. Stop. End with a short summary: what changed, the commit or branch, and any question for Will.

### End-of-week sessions

Will's weekly Claude usage resets on Saturday at 7:00 am Iqaluit time, and whatever is unused is lost. Sessions on Friday evening and early Saturday morning use up what's left. They follow everything above, with these differences:

- After a task is checked, committed and pushed (steps 5 to 8), go back to step 3 and take the next one. Keep going until the stop time in the session's instructions, until only blocked items are left, or until usage runs out.
- Commit and push after every task, so nothing is lost if the session is cut off. Before each push, pull and rebase onto `origin/main`.
- Before starting each task, check the time with `TZ=America/Iqaluit date`. Don't start a new task after the stop time.
- If an item is waiting on Will, skip it and take the next one that isn't. If only blocked items are left, take something from **Later** that doesn't depend on an open question. If there isn't one, stop.
- Mark each log entry "(end-of-week)".

### Rules

- **Every tax rule, rate, threshold and form line must cite its source**: the CRA (or provincial) form, guide or legislation, with a URL and the tax year it applies to. Put the citation next to the code or data it supports. If a source can't be found, don't guess: log it under **Questions for Will**.
- Every calculation gets tests, using CRA worked examples where they exist.
- Never commit real taxpayer data: no names, business numbers or financial figures from real organizations. Use clearly fictional test data.
- Never force-push, rewrite history, or delete branches.
- No new paid services, external accounts, API keys or secrets.
- Keep commits focused on the night's task.
- **Licence: GPL-3.0-or-later** (Will, 2026-12-15). New source files carry `SPDX-License-Identifier: GPL-3.0-or-later`.
- **Keep the relicensing option open** (Will, 2026-12-16). Will may later need to release a CRA-certified build on non-GPL terms, which only works if every line of Taxeroo can be relicensed. So:
  - Code reused in Taxeroo's core must be under a permissive licence or public domain (for example MIT/Expat, Apache-2.0, BSD, CC0). Record the source and licence next to it.
  - GPL or AGPL code from other projects is allowed only as separate, removable modules that keep their own licence and SPDX header. Nothing in the core may depend on them. List each one in `README.md`.
  - Contributions need an agreement that lets Will relicense them. The project skeleton task sets this up; until then, don't merge outside contributions.
- **CRA material** (Will, 2026-12-15): copies of CRA or other Government of Canada files (forms, guides, XML schemas) may be committed, but only under `third_party/cra/`. Record each file's title, source URL, edition and download date. These files are not under the GPL and may not be sold or redistributed commercially; the notice is in `README.md`.

## Up next

- [x] **Scope research.** Write `docs/research/scope.md` covering what a small Canadian corporation and a non-profit typically have to file federally each year: the T2 and its most common schedules, GIFI, the T1044 for non-profit organizations, the T3010 for registered charities, GST/HST returns, and T4 and T5 slips. For each, note who must file, the deadline, whether paper filing is allowed, and what electronic filing requires. Cite CRA pages throughout.
- [x] **Prior art.** Write `docs/research/prior-art.md` on existing open-source Canadian tax work (for example blamario/canadian-income-tax and the LibrePlanet Ontario free tax software project), what can be reused or learned from, and licence compatibility.
- [x] **CRA certification.** Write `docs/research/certification.md`: what Corporation Internet Filing certification involves for developers, whether open-source software has been certified, and what the alternatives are (paper filing, filling CRA's PDF forms). Also confirm from Income Tax Act s. 150.1(2.1) and Regulation 205.1(2) whether NPO corporations (paragraph 149(1)(l)) are outside the T2 e-filing mandate, and whether T4/T5 XML filing and the digital T3010 need any certification. `docs/research/scope.md` explains why these matter. Also check who may apply for certification (an individual, an unincorporated project or a corporation) and what technical requirements the CRA sets. `docs/research/prior-art.md` (sections 1, 2 and 7) describes one open-source developer's refused NETFILE application and a 2016 report that the NETFILE application asked for a corporation, partnership or sole proprietor.
- [ ] **MVP proposal.** Using the three research docs, write `docs/MVP.md` proposing the first return to support end to end (likely a simple T2 for a small Canadian-controlled private corporation with GIFI schedules 100, 125 and 141, and Schedule 1), the input format, the output (filled CRA PDF forms and/or a printable summary) and a suggested tech stack. List the decisions Will needs to make under **Questions for Will**, and add the build tasks to **Up next** below this item. For PDF output, take account of the open item in `docs/research/certification.md` on whether filling in the CRA's own T2 PDF needs approval under IC97-2.
- [ ] **Project skeleton.** Once Will has answered the MVP questions: set up the chosen stack with a test runner, linting, CI on GitHub Actions, a contributor agreement that lets Will relicense contributions (see the relicensing rule; propose the form, for example a short CLA in `CONTRIBUTING.md`, and put the choice to Will under Questions), and a `data/` folder layout for year- and province-specific tax data with source citations. `docs/research/prior-art.md` (section 7) has design ideas: dated parameter values with references, as in PolicyEngine, and keeping calculation, form mapping and output separate.

## Later

- GIFI import from common bookkeeping exports (CSV first; GnuCash, Wave and QuickBooks formats later).
- Provincial and territorial corporate tax, starting with the jurisdictions contributors need.
- T1044 and T3010 for non-profits and charities.
- GST/HST return.
- Contributor guide explaining how to add a form or a tax year, with the citation rules above.
- Resolve the "Open items to verify" at the end of `docs/research/scope.md`, `docs/research/prior-art.md` and `docs/research/certification.md` (the MVP task may cover some of them). The certification note's first item, reading Income Tax Act s. 150.1(2.1), 149(1)(l), 149(5) and the s. 162 penalty on Justice Laws, couldn't be done on 2026-12-15 because the fetch was blocked.
- T4 and T5 slip XML (with the T619 transmittal) for Internet File Transfer. The CRA accepts XML from any software, so this is an e-filing route that needs no certification (see `docs/research/certification.md`, section 5).
- A GIFI-coded chart of accounts template for GnuCash, built from Taxeroo's cited GIFI table. Users asked for one on the GnuCash mailing list in 2014 and 2015 and none was shared (see `docs/research/prior-art.md`, "Bookkeeping and GIFI").

## Questions for Will

- **(2026-12-11) The T2 e-filing mandate and the MVP.** For tax years starting after 2023, a small CCPC must file its T2 electronically through CRA-certified software or pay a $1,000 penalty (see `docs/research/scope.md`). A paper or PDF T2 from Taxeroo could only be filed without penalty by corporations outside the mandate. Which direction should the MVP take? (a) Keep a simple CCPC T2 as the first target, positioned as a complete, reviewable return whose figures are then entered into certified software. (b) Start with a non-profit corporation's T2 + T1044, which appear to be outside the mandate (still to be confirmed in the certification task). (c) Move CRA certification earlier. I haven't changed the task order; the certification research will add facts before the MVP proposal is written. *(Added 2026-12-13: the only open-source Canadian tax-return project found, canadian-income-tax, applied for NETFILE access and was refused over "undocumented technical requirements". That was the personal-tax service, not Corporation Internet Filing, but it bears on option (c). See `docs/research/prior-art.md`.)* *(Added 2026-12-15, from `docs/research/certification.md`: option (b) is confirmed. Income Tax Regulations s. 205.1(2)(d) excludes corporations exempt under section 149, and the 2011 explanatory note names 149(1)(l) NPOs, so an NPO's T2 + T1044 can be filed on paper with no certification. Option (c) has a concrete obstacle: in 2016 the CRA refused a free-software NETFILE application because certified software "cannot be modified from its original certified version, reprogrammed, nor can it be redistributed", which the GPL doesn't allow. Whether the T2 certification agreement says the same is unknown.)* **(Will, 2026-12-16: certification waits until there is a working program, so (c) is out for now. The choice between (a) and (b) is still open.)**
- **(2026-12-11) README wording.** `README.md` says that until certification Taxeroo "prepares returns for review and paper filing". Paper filing is now open only to corporations outside the T2 mandate. Should a future session reword that line, or wait for your answer above? I left it alone to keep tonight's commit focused.

## Log

- **2026-12-16**: Will's decisions recorded. T2 certification is deferred until there is a working program, so the question about asking the CRA is withdrawn and option (c) of the MVP question is out for now. Will is willing to depart from the GPL in specific ways if certification needs it, so a new rule keeps the relicensing option open: core code reuses only permissive or public-domain code, GPL/AGPL code from other projects stays in separate removable modules, and contributions need an agreement letting Will relicense them (added to the project skeleton task). The licence section of `prior-art.md` and implication 2 in `certification.md` are annotated, and `README.md` now says that GPL as well as AGPL code from other projects is kept in separate modules. The IC97-2 question (does filling the CRA's own T2 PDF need approval?) is about paper output, not certification, so it stays an open item in `certification.md` and is noted on the MVP task. Next: MVP proposal.
- **2026-12-15 (evening)**: CRA certification research done: `docs/research/certification.md`, with every statement linked to its source and a sources table. Findings: (1) NPO corporations exempt under 149(1)(l) are outside the T2 e-filing mandate under Income Tax Regulations s. 205.1(2)(d), as the 2011 explanatory note and the T2 guide's line 085 confirm. The exclusion depends on the organization actually meeting 149(1)(l). (2) No public CRA page was found with a process, contact or specification for T2 certification. For the personal-tax programs it runs a yearly cycle of application, signed agreement, NDA and test returns. (3) No open-source product appears on any CRA certified list. In 2016 the CRA refused a free-software NETFILE application, saying certified software can't be modified or redistributed. (4) The 2016 NETFILE application asked for a corporation, partnership or sole proprietor with a business number. (5) T4/T5 XML filing needs no certification. A charity can file its T3010 in the CRA's online form with no software, but software-made T3010s need CRA approval. Added brief pointers in `scope.md` and `prior-art.md`, a note on the MVP question, a new question about asking the CRA, and a Later item for T4/T5 XML. Gap: the Justice Laws pages for ITA s. 149, 150.1 and 162 couldn't be fetched (blocked in this session), so the NPO conclusion rests on the regulation, the explanatory note and CRA guidance; this is the first open item in the note. Next: MVP proposal.
- **2026-12-15**: Will answered the two questions from 2026-12-13, and they are now under **Rules**. The licence is GPL-3.0-or-later and AGPL-3.0 modules are allowed. CRA files may be committed under `third_party/cra/` with a notice that they are outside the GPL and can't be sold. `README.md` now states the licence, the AGPL network-service condition and the CRA notice. `docs/research/prior-art.md` is annotated with both decisions. Still open: whether factual values copied into data files, such as GIFI codes and rates, count as reproducing CRA material. The notice covers whole files, not those values; this is added to the open items in `prior-art.md`. Next: CRA certification research.
- **2026-12-13**: Prior-art research done: `docs/research/prior-art.md` covers canadian-income-tax, the LibrePlanet Ontario project (FLCTPSP), other Canadian open-source work (PolicyEngine Canada, payroll libraries, GIFI and bookkeeping tools), the CRA's published XML schemas and certified-software list, and two projects from outside Canada (IRS Direct File and Catala), with a licence-compatibility table. Every statement links to its source, with dates in a sources table. Main findings: no open-source software for Canadian corporate, NPO or charity returns was found. canadian-income-tax (GPL-3.0-or-later, Haskell, T1 only) is the closest; its design is worth copying but its code mostly isn't, and its NETFILE application was refused. FLCTPSP produced no code and has been quiet since 2017. The canada.ca terms require permission for commercial redistribution of CRA material, which affects bundling CRA forms or schemas. Added two questions for Will (CRA files, licence details), a note on the MVP question, extra checks for the certification and skeleton tasks, a GnuCash GIFI template under Later, and the note's open items to the existing Later item. Next: CRA certification research.
- **2026-12-11**: Scope research done: `docs/research/scope.md` covers the T2 and its common schedules, GIFI, T1044, T3010, GST/HST, T4 and T5: who files, deadlines, paper versus electronic filing, and what e-filing needs. Every statement links to its source (CRA pages, plus one clearly labelled vendor page), with each page's edition and modified date. Main finding: T2 e-filing has been mandatory for nearly all corporations for tax years starting after 2023, not just those over $1 million in revenue, so I corrected that line under Known constraints. Other findings: the T1044 appears to be paper-only; no certification requirement was found for T4/T5 XML filing; the CRA aims to move all T3010s online from 2027. Added two questions for Will, extra checks to the certification task, and a follow-up under Later for the note's open items. Next: prior-art research.
- **2026-12-10**: Licence decided: GPL-3.0 (`LICENSE` added). Check that any code or data reused from other projects is GPL-3.0 compatible.
- **2026-12-10**: Repository and nightly sessions set up. The first session starts with scope research.
