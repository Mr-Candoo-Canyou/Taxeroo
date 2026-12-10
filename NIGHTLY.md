# Nightly work plan

This file drives the scheduled overnight work sessions on this repo. Each session starts fresh with no memory of earlier ones, so **everything a session needs to know lives here**. Edit any part of it: the next session follows whatever it says.

## Goal

Open-source tax software for small businesses and non-profit corporations in Canada.

Working interpretation (edit if it's wrong): a small corporation or non-profit should be able to prepare its federal returns correctly from its own books, see how every number was calculated, and trust the result because each rule is traceable to a CRA source and covered by tests. Accuracy and traceability come before breadth or polish.

### Known constraints

- Filing a T2 over the internet requires CRA-certified software, and corporations with more than $1 million in gross revenue must file that way. Early versions should therefore produce complete, reviewable returns for smaller filers. CRA certification is a later milestone, not a starting assumption.
- Rates, thresholds and forms change every tax year and differ by province or territory. They should live in versioned data files with their source, not be hard-coded.

## Notes from Will

Write instructions for the next session here. A session handles these first, then deletes the ones it has finished.

- (none yet)

## How each session works

1. Read this whole file, then skim `README.md` and any docs relevant to tonight's task.
2. If there's anything under **Notes from Will**, that comes first.
3. Otherwise take the first unchecked item under **Up next**. If it's too big for one session, split it, do the first piece, and put the remaining pieces back at the top of the list.
4. **Do one task, then stop.** Don't start a second one, even if there's time left.
5. Check the work before committing: run the project's test suite and build once they exist. For research tasks, check that every claim links to its source.
6. If every check passes, commit to `main` with a clear message and push.
7. If a check fails and you can't fix it in this session, leave `main` alone. Push the work to a branch named `claude/nightly-YYYY-MM-DD` and explain in the log what's broken.
8. In the same commit, update this file:
   - tick the task off
   - add a log entry at the top of **Log**: the date, what changed, and what should come next
   - add any new tasks you found to **Up next** or **Later**
   - put decisions that belong to Will under **Questions for Will** instead of guessing
9. Stop. End with a short summary: what changed, the commit or branch, and any question for Will.

### Rules

- **Every tax rule, rate, threshold and form line must cite its source**: the CRA (or provincial) form, guide or legislation, with a URL and the tax year it applies to. Put the citation next to the code or data it supports. If a source can't be found, don't guess: log it under **Questions for Will**.
- Every calculation gets tests, using CRA worked examples where they exist.
- Never commit real taxpayer data: no names, business numbers or financial figures from real organizations. Use clearly fictional test data.
- Never force-push, rewrite history, or delete branches.
- No new paid services, external accounts, API keys or secrets.
- Keep commits focused on the night's task.

## Up next

- [ ] **Scope research.** Write `docs/research/scope.md` covering what a small Canadian corporation and a non-profit typically have to file federally each year: the T2 and its most common schedules, GIFI, the T1044 for non-profit organizations, the T3010 for registered charities, GST/HST returns, and T4 and T5 slips. For each, note who must file, the deadline, whether paper filing is allowed, and what electronic filing requires. Cite CRA pages throughout.
- [ ] **Prior art.** Write `docs/research/prior-art.md` on existing open-source Canadian tax work (for example blamario/canadian-income-tax and the LibrePlanet Ontario free tax software project), what can be reused or learned from, and licence compatibility.
- [ ] **CRA certification.** Write `docs/research/certification.md`: what Corporation Internet Filing certification involves for developers, whether open-source software has been certified, and what the alternatives are (paper filing, filling CRA's PDF forms).
- [ ] **MVP proposal.** Using the three research docs, write `docs/MVP.md` proposing the first return to support end to end (likely a simple T2 for a small Canadian-controlled private corporation with GIFI schedules 100, 125 and 141, and Schedule 1), the input format, the output (filled CRA PDF forms and/or a printable summary) and a suggested tech stack. List the decisions Will needs to make under **Questions for Will**, and add the build tasks to **Up next** below this item.
- [ ] **Project skeleton.** Once Will has answered the MVP questions: set up the chosen stack with a test runner, linting, CI on GitHub Actions, and a `data/` folder layout for year- and province-specific tax data with source citations.

## Later

- GIFI import from common bookkeeping exports (CSV first; GnuCash, Wave and QuickBooks formats later).
- Provincial and territorial corporate tax, starting with the jurisdictions contributors need.
- T1044 and T3010 for non-profits and charities.
- GST/HST return.
- Contributor guide explaining how to add a form or a tax year, with the citation rules above.

## Questions for Will

- Which open-source licence? GPL-3.0 keeps derived versions open; MIT or Apache-2.0 allow commercial reuse in closed products. Add a LICENSE file once decided.

## Log

- **2026-12-10**: Repository and nightly sessions set up. The first session starts with scope research.
