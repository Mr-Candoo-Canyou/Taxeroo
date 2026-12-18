# Tax data

Every rate, threshold and limit that Taxeroo uses lives here, as a dated value with its source. Code never hard-codes them (`NIGHTLY.md`, Known constraints and Rules). The calculation engine reads these files; `src/taxeroo/data_files.py` loads and checks them, and the test suite checks every file on each run.

## Layout

```
data/
  ca/          federal parameters
  ca-nu/       Nunavut
  ca-on/       Ontario
  ...
  gifi/        the GIFI item table (a reference table, not dated parameters; see gifi/README.md)
```

- One folder per jurisdiction. `ca` is federal. A province or territory is `ca-` plus its two-letter code from ISO 3166-2:CA, in lower case: `ab`, `bc`, `mb`, `nb`, `nl`, `ns`, `nt`, `nu`, `on`, `pe`, `qc`, `sk`, `yt`.
- One file per parameter, named in `snake_case` after what it is, for example `data/ca/small_business_deduction_rate.toml` or `data/ca-nu/lower_rate.toml`. The engine refers to it as `ca/small_business_deduction_rate`.
- A parameter's whole history stays in one file. A new value is a new entry, never an edit of the old one, so returns for earlier years keep working.

## File format

```toml
# SPDX-License-Identifier: GPL-3.0-or-later
description = "Nunavut lower rate of corporate income tax (income eligible for the federal small business deduction)"
unit = "fraction"

[[values]]
effective = 2019-07-01
value = 0.03
source = "https://nunavutlegislation.ca/iu/file-download/download/public/2811"
quote = "replacing \"4%\" wherever it appears with \"3%\""
accessed = 2026-12-18
note = "S.Nu. 2019, c. 20, s. 3(1)(b) and s. 6(2): applies to a taxation year that includes July 1, 2019; a straddling year is split by days (s. 5)."
```

(This example is illustrative; the Nunavut task adds the real file.)

| Key | Required | Meaning |
|---|---|---|
| `description` | yes | What the parameter is, in plain words |
| `unit` | yes | `fraction` (a rate: 0.03 is 3%), `CAD` (dollars), or `days` |
| `values` | yes | One or more dated entries, oldest first |
| `values.effective` | yes | First day the value applies, as a TOML date (no time) |
| `values.value` | yes | The value. Read as an exact decimal, never a binary float |
| `values.source` | yes | `https://` URL of the CRA, provincial or territorial page, form, guide or legislation it comes from |
| `values.quote` | yes | The words in the source that state the value |
| `values.accessed` | yes | Date the source was read |
| `values.effective_known` | no | `false` when `effective` is only the earliest date a source confirms, not the true start. The engine then refuses tax years that start before it rather than guess. Default `true` |
| `values.note` | no | Anything else a reviewer needs: section numbers, transitional rules, caveats |

Rules, all checked by the tests:

- every value has a source URL, a quote and an access date;
- `effective` dates are strictly increasing within a file;
- a `fraction` is between 0 and 1, `CAD` and `days` are not negative, and `days` is a whole number;
- unknown keys are errors, so a typo can't silently drop a citation.

When a value changes during a tax year, the engine prorates by days, as the CRA requires for provincial and territorial rates ([Corporation tax rates](https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/corporations/corporation-tax-rates.html): "If the rate changes during the tax year, you have to base your calculation on the number of days in the year that each rate is in effect"). Where a law sets a different transitional rule, record it in `note`; the rule that applies it cites it too.

The files hold factual values with short quotes for traceability, not copies of CRA documents. Whether such values count as reproducing CRA material is an open item in `docs/research/prior-art.md`; whole CRA files go in `third_party/cra/` instead (see `README.md`).
