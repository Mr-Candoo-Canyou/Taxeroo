# Taxeroo

Open-source corporate tax preparation software to help small Canadian corporations and non-profit organizations prepare their federal tax returns. Every calculation is traceable to its CRA source.

**Status:** early research. Nothing here is ready to use for a real return yet.

## Principles

- **Traceable:** every rule, rate and form line links to the CRA form, guide or legislation it comes from, with the tax year it applies to.
- **Tested:** every calculation has tests, using CRA worked examples where they exist.
- **Data, not code:** rates and thresholds that change by year or province live in versioned data files.
- **Honest about limits:** filing a T2 over the internet requires CRA-certified software. Until this project is certified (if ever), it prepares returns for review and paper filing.

## How work happens here

Development is planned in [NIGHTLY.md](./NIGHTLY.md): the goal, the rules, the task list and a log of what's been done.

## Licence

Taxeroo is free software, licensed under the [GNU General Public License v3.0](./LICENSE). Anyone can use, study, change and share it, and modified versions they distribute must stay under the same licence.

## Disclaimer

This software does not provide tax or legal advice. You are responsible for the accuracy of any return you file. Check results against CRA guidance or with a qualified professional.
