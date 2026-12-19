# Taxeroo

Open-source corporate tax preparation software to help small Canadian corporations and non-profit organizations prepare their federal tax returns. Every calculation is traceable to its CRA source.

**Status:** early development. Taxeroo can prepare a review worksheet for one kind of return: a T2 for a small CCPC in any province or territory except Quebec and Alberta (which have their own corporate returns) with active business income and interest from Canadian sources (with the refundable tax and the dividend refund), CCA Classes 8 and 10, non-capital losses carried forward or back, charitable donations, and a first return after incorporation. The figures still need to be checked against certified software. Nothing here is ready to use for a real return yet.

## Principles

- **Traceable:** every rule, rate and form line links to the CRA form, guide or legislation it comes from, with the tax year it applies to.
- **Tested:** every calculation has tests, using CRA worked examples where they exist.
- **Data, not code:** rates and thresholds that change by year or province live in versioned data files.
- **Honest about limits:** most corporations must file the T2 [electronically, using CRA-certified software](https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/corporations/corporation-income-tax-return.html). Taxeroo plans to get certified and offer e-filing in the future. Until then, it prepares complete returns for review, and their figures are entered into certified software to file. Corporations outside the e-filing mandate, such as non-profits exempt from tax under section 149, can file on paper.

## Development

Taxeroo is written in Python (3.12 or later). Tax rates and thresholds live in [`data/`](./data/README.md) as dated, cited values. To set up and run the checks:

```sh
python -m venv .venv && . .venv/bin/activate
python -m pip install -e ".[dev]"
ruff check . && ruff format --check . && mypy && pytest
```

To prepare the fictional example return and write a review worksheet and a JSON file to `examples/nunavut-services/out/`:

```sh
taxeroo prepare examples/nunavut-services
```

The input files are described in [docs/input-format.md](./docs/input-format.md).

Taxeroo also prepares a GST/HST return worksheet for one reporting period, by the regular or quick method (`taxeroo gst-hst examples/gst-hst-ontario`; input in [docs/input-format.md](./docs/input-format.md#gst-hsttoml-gsthst-return)). It also works out the dividend boxes of T5 slips and the T5 Summary for a calendar year (`taxeroo t5 examples/t5-dividends`; input in [docs/input-format.md](./docs/input-format.md#t5toml-t5-slips-for-dividends)).

For bookkeeping in GnuCash, [`gnucash/`](./gnucash/README.md) has a chart of accounts with one account per GIFI item, each coded with its GIFI number (`taxeroo gnucash-template` regenerates it).

See [CONTRIBUTING.md](./CONTRIBUTING.md) for the ground rules and [docs/developer-guide.md](./docs/developer-guide.md) for how to add rules, tax years and jurisdictions. Outside contributions can't be merged yet: the contributor licence agreement there is a draft.

### Dependencies

Everything that ships with Taxeroo must be under a permissive licence or public domain, so that Taxeroo can be relicensed if CRA certification needs it. Licences below are from each package's own metadata.

| Package | Used for | Ships with Taxeroo? | Licence |
|---|---|---|---|
| Python standard library | Most of Taxeroo | Yes | PSF License Version 2 |
| Jinja2 3.1.6 | The HTML review worksheet | Yes | BSD (3-clause licence text) |
| MarkupSafe 3.0.4 | Used by Jinja2 for escaping | Yes | BSD-3-Clause |
| setuptools | Building the package | No (build only) | MIT |
| pytest 9.2.0 | Tests | No (development only) | MIT |
| Ruff 0.17.8 | Linting and formatting | No (development only) | MIT |
| mypy 2.5.0 | Type checking | No (development only) | MIT; it installs pathspec, which is MPL-2.0 |

No GPL or AGPL modules from other projects are included.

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
