# Contributing to Taxeroo

Thank you for your interest. Taxeroo is early, and **outside contributions can't be merged yet**: the contributor licence agreement below is a draft waiting for the maintainer's approval (`NIGHTLY.md`, Rules). Issues and comments are welcome now.

## Setting up

You need Python 3.12 or later.

```sh
python -m venv .venv
. .venv/bin/activate            # Windows: .venv\Scripts\activate
python -m pip install -e ".[dev]"
```

Before you open a pull request, run the same checks as CI:

```sh
ruff check .          # lint
ruff format --check . # formatting (run "ruff format ." to fix)
mypy                  # type check
pytest                # tests
```

## How the code fits together

[`docs/developer-guide.md`](./docs/developer-guide.md) walks through the layers and gives the steps for adding a rule, a tax year, a parameter, a province or territory, or an input, with the citation rules applied.

## Ground rules

These are the project's rules from `NIGHTLY.md`, in short:

- **Cite everything.** Every tax rule, rate, threshold and form line cites the CRA (or provincial or territorial) form, guide or legislation it comes from, with a URL and the tax year it applies to, next to the code or data it supports. If you can't find a source, say so in the pull request instead of guessing.
- **Rates are data.** Values that change by year or jurisdiction go in `data/`, in the format described in [`data/README.md`](./data/README.md), never in code.
- **Test every calculation,** using CRA worked examples where they exist.
- **No real taxpayer data.** Only clearly fictional names, business numbers and figures.
- **Licence headers.** New source files start with `SPDX-License-Identifier: GPL-3.0-or-later`.
- **Permissive dependencies only.** Anything that ships with Taxeroo must be under a permissive licence (MIT, BSD, Apache-2.0 and similar) or public domain, and is listed in `README.md` with its licence. GPL or AGPL code from other projects is allowed only as a separate, removable module (see `README.md`).
- **CRA files** (forms, guides, schemas) go only in `third_party/cra/`, with their title, source URL, edition and download date.

## Contributor licence agreement (draft)

### Why there is one

Taxeroo is licensed under GPL-3.0-or-later. Filing a T2 over the internet requires software certified by the CRA, and the CRA has said that certified software "cannot be modified from its original certified version, reprogrammed, nor can it be redistributed" (`docs/research/certification.md`, section 3). A certified build of Taxeroo may therefore have to be released on terms other than the GPL. That is only possible if every line of Taxeroo can be relicensed, so contributors are asked to grant that right. The public project stays under GPL-3.0-or-later.

### Status

**Draft, not in effect.** The maintainer has not approved it yet, and the licensee's legal name is still a placeholder. It is written in plain language and is not legal advice; the maintainer may want a lawyer to review it before it is used.

### Text

> **Taxeroo Individual Contributor Licence Agreement, version 0.1 (draft)**
>
> This agreement is between you (the person making a contribution) and **[maintainer's full legal name]** (the "Maintainer"), and anyone the Maintainer transfers the Taxeroo project to.
>
> 1. **Contribution.** A "Contribution" is any work you submit to the Taxeroo project, such as code, data, documentation or tests, in a pull request, patch, issue or any other way, unless you mark it clearly as "Not a Contribution" when you submit it.
> 2. **You keep your copyright.** You remain the owner of the copyright in your Contributions.
> 3. **Copyright licence.** You grant the Maintainer a perpetual, worldwide, non-exclusive, royalty-free, irrevocable licence to use, reproduce, modify, prepare derivative works of, publicly display, publicly perform, sublicense and distribute your Contributions and derivative works of them, **under any licence terms, including terms other than the GNU General Public License and proprietary terms**.
> 4. **Patent licence.** You grant the Maintainer, and everyone who receives Taxeroo from the Maintainer, a perpetual, worldwide, non-exclusive, royalty-free, irrevocable licence under any patent claims you can license that your Contribution necessarily infringes, alone or combined with Taxeroo, to make, use, sell, offer to sell, import and otherwise transfer Taxeroo.
> 5. **The Maintainer's promise.** The Maintainer will keep every Contribution that is accepted into the project available to the public under the GNU General Public License, version 3 or (at the user's option) any later version, in the project's public source code, for as long as the Maintainer publishes that source code. Releasing a version on other terms, such as a CRA-certified build, does not take away that public availability.
> 6. **Your promises.** Each Contribution is your original work, or you have the right to submit it under this agreement. If your employer or anyone else has rights in it, you have their permission to make this agreement. You will tell the Maintainer if any of this stops being true.
> 7. **No warranty, no obligation.** You provide your Contributions "as is", without warranty. The Maintainer does not have to use them.
> 8. **Signing.** You accept this agreement by adding a line to `CONTRIBUTORS.md` in your first pull request, with your name, your GitHub username, the date and "CLA 0.1", and by ticking the agreement box in the pull request. That line, kept in the project's history, is the record that you agreed.

### Alternatives considered

- **Copyright assignment** (the contributor transfers ownership): also allows relicensing, but asks more of contributors and may need formalities that differ by jurisdiction. Not recommended for a small project.
- **Developer Certificate of Origin only** (a `Signed-off-by` line certifying the right to submit): common and light, but it grants no right to relicense, so it does not meet the project's relicensing rule on its own.
