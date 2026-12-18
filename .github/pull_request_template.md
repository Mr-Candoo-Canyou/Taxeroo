## What this changes

<!-- One or two sentences. Link the NIGHTLY.md task if there is one. -->

## Checklist

- [ ] Every new tax rule, rate, threshold or form line cites its source (URL and tax year) next to the code or data it supports.
- [ ] New calculations have tests, using CRA worked examples where they exist.
- [ ] No real taxpayer data: only clearly fictional names, numbers and figures.
- [ ] New source files start with `SPDX-License-Identifier: GPL-3.0-or-later`.
- [ ] New dependencies, if any, are under a permissive licence and listed in `README.md` with their licence.
- [ ] `ruff check .`, `ruff format --check .`, `mypy` and `pytest` pass.

## Contributor licence agreement

Outside contributions can't be merged until the contributor agreement in `CONTRIBUTING.md` is in effect.

- [ ] I have read the Taxeroo Contributor Licence Agreement in `CONTRIBUTING.md` and agree to it for this contribution, and I have added my name to `CONTRIBUTORS.md` in this pull request (first contribution only).
