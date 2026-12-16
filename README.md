# Taxeroo

Open-source corporate tax preparation software to help small Canadian corporations and non-profit organizations prepare their federal tax returns. Every calculation is traceable to its CRA source.

**Status:** early research. Nothing here is ready to use for a real return yet.

## Principles

- **Traceable:** every rule, rate and form line links to the CRA form, guide or legislation it comes from, with the tax year it applies to.
- **Tested:** every calculation has tests, using CRA worked examples where they exist.
- **Data, not code:** rates and thresholds that change by year or province live in versioned data files.
- **Honest about limits:** most corporations must file the T2 [electronically, using CRA-certified software](https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/corporations/corporation-income-tax-return.html). Taxeroo plans to get certified and offer e-filing in the future. Until then, it prepares complete returns for review, and their figures are entered into certified software to file. Corporations outside the e-filing mandate, such as non-profits exempt from tax under section 149, can file on paper.

## How work happens here

Development is planned in [NIGHTLY.md](./NIGHTLY.md): the goal, the rules, the task list and a log of what's been done.

## Licence

Taxeroo is free software, licensed under the [GNU General Public License](./LICENSE), version 3 or (at your option) any later version (SPDX: `GPL-3.0-or-later`). Anyone can use, study, change and share it, and modified versions they distribute must stay under the same licence.

Some parts may come from other free software projects under the GNU General Public License or the GNU Affero General Public License v3.0. Those parts are kept as separate modules, keep their own licence, and are listed here when added. If you run Taxeroo with AGPL parts as a network service, the AGPL's section 13 (offering the source code to users who interact with it over a network) may apply to you.

### Government of Canada material

Some files in this repository may be copies of Canada Revenue Agency (CRA) or other Government of Canada material, such as forms, guides and XML schemas. They are kept in `third_party/cra/`, each with its title, source URL and edition. These copies:

- are **not** covered by the GPL;
- are copies of the official works, reproduced for non-commercial purposes under the [canada.ca Terms and conditions](https://www.canada.ca/en/transparency/terms.html);
- **may not be sold or otherwise redistributed commercially** without prior written permission from the Government of Canada's copyright administrator.

If you distribute Taxeroo commercially, remove those files or get that permission first.

## Disclaimer

This software does not provide tax or legal advice. You are responsible for the accuracy of any return you file. Check results against CRA guidance or with a qualified professional.
