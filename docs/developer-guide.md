# Developer guide: adding rules, tax years, jurisdictions and forms

How Taxeroo is put together, and the steps for the changes contributors make most. The ground rules (cite everything, rates are data, test every calculation, no real taxpayer data, SPDX headers, permissive dependencies) are in [`CONTRIBUTING.md`](../CONTRIBUTING.md); this guide shows where each rule bites.

## How a return flows through the code

```
return.toml ─┐                                   ┌─ worksheet.html
             ├─ inputs.py ─ gifi_statements.py ─ t2/facts.py ─ engine.py + t2/*.py ─ prepare.py ─ render.py ─┤
trial-balance.csv ┘     (GIFI 100/125)          (flat facts)   (rules, data/)                       └─ results.json
```

| Layer | Code | What it does |
|---|---|---|
| Input | `src/taxeroo/inputs.py` | Reads `return.toml` and `trial-balance.csv` into typed records and reports every problem at once ([`input-format.md`](./input-format.md)) |
| GIFI | `gifi.py`, `gifi_statements.py`, `data/gifi/` | The RC4088 item table, RC4088's checks, and Schedules 100 and 125 built from the trial balance with the rounding decision in `data/gifi/README.md` |
| Facts | `t2/facts.py` | Flattens inputs and GIFI amounts into the keys rules read (`gifi.9999`, `status.…`, `schedule8.classes`, …) |
| Parameters | `data_files.py`, `data/<jurisdiction>/` | Dated, cited rates and limits ([`data/README.md`](../data/README.md)) |
| Rules | `engine.py`, `t2/*.py` | One named rule per T2 or schedule line, each with citations, the tax years it applies to and a basis (stated or inferred) |
| Pipeline | `prepare.py` | Runs a return and lists the lines in form order (`T2_LINES`, `SCHEDULE1_LINES`, `SCHEDULE8_LINES`) |
| Output | `render.py`, `templates/worksheet.html` | The JSON file and the review worksheet, built from the trace only |

The engine knows nothing about forms or output, and renderers never call rules. That separation is what lets a later e-file or PDF output reuse the same calculation (`docs/MVP.md`, section 3).

## Citations

Every rule cites at least one source; the `Rule` class refuses one without. A `Citation` has:

- `document`: what it is ("T4012 T2 Corporation – Income Tax Guide", "Income Tax Regulations, section 1100", "T2 Schedule 1, Net Income (Loss) for Income Tax Purposes");
- `edition`: which version, with its date ("2025 guide, T4012(E) Rev. 25, modified 2026-05-28");
- `locator`: where in it ("Chapter 4, Line 430", "subsection 1100(3)", "line 403");
- `url`: an `https://` link to the source itself;
- `quote`: the words that state the rule, copied exactly. Prefer a quote; leave it empty only when the source's wording couldn't be read word for word, and say so in the rule's `note`.

Shared citations live in `t2/sources.py` (`t4012()`, `sch1()`, `rc4088()`). Research notes mark every claim as read word for word, read only in summary, or inferred; carry that through. If a source can't be found, don't guess: add it to **Questions for Will** in `NIGHTLY.md`.

### Stated or inferred

`basis="stated"` means the formula is the source's own. `basis="inferred"` means the formula was worked out from a description (for example, line 638 before the T2's page 5 calculation could be read); the rule must then explain itself in `note`, and the worksheet tags the line "inferred". Change an inferred rule to stated only when the source's own calculation has been read.

## Adding or changing a rule

1. **Find the source** and read it word for word. Record anything new in the relevant research note (`docs/research/t2-lines.md` for T2 lines).
2. **Write the rule** in the module for its schedule or page (`t2/schedule1.py`, `t2/part1.py`, `t2/territories.py`, `t2/ontario.py`, …), inside that module's `register()`:

   ```python
   @rules.rule(
       "t2.line_430",
       "Small business deduction",
       sources=[t4012(4, "Line 430", "Multiply the least of lines 400, 405, 410, and 428 by 19%.")],
   )
   def line_430(ctx: Context) -> Decimal:
       return ctx.amount("t2.sbd_base") * ctx.parameter("ca/small_business_deduction_rate")
   ```

   - Read other lines with `ctx.amount()` (a non-amount stops this line too), `ctx.amounts()` (several at once; every missing input is reported together) or `ctx.amount_or_zero()` (counts "not applicable" as nil).
   - Read facts with `ctx.input()` and `ctx.has_input()`; a missing fact makes the line `MissingInput`, never zero.
   - Read rates and limits with `ctx.parameter()`, or `ctx.prorated()` when a value can change during the tax year (it splits by days, as the CRA requires).
   - End early with `ctx.not_applicable(reason)` when the line doesn't apply, or `ctx.unsupported(reason)` when the return needs something Taxeroo can't calculate yet.
   - Work in exact `Decimal`s. Never round inside a rule; rounding belongs to form maps and output.
3. **Register a new module** in `t2/rules.py` if you added one.
4. **Show it**: add the line to the right list in `prepare.py` so it appears on the worksheet in form order.
5. **Test it** (see below).

## Adding a tax year

When the CRA publishes a new guide or form edition (for example, the 2026 T4012):

1. Re-read every rule's source in the new edition. If the wording and the calculation are unchanged, update the citation's `edition`.
2. If a rule changes, keep the old one and add a new version with non-overlapping `years`:

   ```python
   rules.add(
       Rule("t2.line_x", "…", old_formula, (old_cite,), TaxYears(ending_to=dt.date(2026, 12, 31)))
   )
   rules.add(
       Rule("t2.line_x", "…", new_formula, (new_cite,), TaxYears(ending_from=dt.date(2027, 1, 1)))
   )
   ```

   The engine picks the version by the date the tax year ends and refuses overlapping versions.
3. If a rate or limit changes, add a new dated entry to its file in `data/`; never edit an old value. The engine prorates by days when the change falls inside a tax year.
4. If RC4088 gets a new edition, add a new items CSV and `source.toml` next to the old one in `data/gifi/`.
5. Run the end-to-end examples (`tests/test_end_to_end.py`). Changes there must be explained in the example's `expected.md`.

## Adding a parameter or a new value

Follow [`data/README.md`](../data/README.md): one TOML file per parameter in its jurisdiction's folder, every value with `effective`, `value`, `source`, `quote` and `accessed`. If a source confirms a value only from some date, set `effective_known = false`: the engine then refuses earlier tax years instead of guessing. The test suite checks every file.

## Adding a province or territory

Nunavut and the Northwest Territories (`t2/territories.py`, `data/ca-nu/`, `data/ca-nt/`) are the model; British Columbia, Manitoba, New Brunswick and Newfoundland and Labrador were added the same way, each with a `_province()` entry built from its CRA page. A jurisdiction with the same shape (a lower rate on the federal SBD amount, a higher rate on the rest, the federal business limit, and no credits the profile needs) is one more `Territory` entry:

1. Research the jurisdiction's rates, business limit, their dates and any credits, citing the CRA's page for it and the jurisdiction's own legislation. Note whether its business limit differs from the federal one, and which Schedule 5 line its tax goes on.
2. Add `data/ca-xx/lower_rate.toml`, `higher_rate.toml` and `business_limit.toml`.
3. Add a `Territory` to `TERRITORIES` in `t2/territories.py` (its rules get the prefix you give it; `jurisdictions.py` picks it up), and add the code to `SUPPORTED_JURISDICTIONS` in `inputs.py`. A jurisdiction whose business limit is above the federal one (Prince Edward Island, Nova Scotia and Saskatchewan) passes `own_limit`, the CRA's sentence stating its limit; its lower rate then applies to the least of lines 400, 405 and its own limit for the year, with a `<prefix>.business_limit` rule and a `data/ca-xx/business_limit.toml` that may change during the year. A province with its own small business rules, surtaxes or common credits needs its own module.
4. Test with the CRA's [Dual tax rates](https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/corporations/provincial-territorial-corporation-tax/dual-tax-rates.html) examples and combined federal-plus-provincial rates.

A province with its own calculation gets its own module. **Ontario** (`t2/ontario.py`, `data/ca-on/`, research in [`docs/research/ontario.md`](./research/ontario.md)) is the model: its rules follow Schedule 500 amount by amount (`on.taxable_income` is 1A, `on.small_business_deduction` is 2O and Schedule 5 line 402, `on.tax` is Schedule 5 line 290), its rates are dated parameters prorated by days, and the module exports `LINES` for the worksheet. To add such a module:

1. Write the rules under the jurisdiction's own prefix, each refusing (`ctx.unsupported`) when the return's jurisdiction is another one, and ending in a `<prefix>.tax` rule for the net tax.
2. Register the module in `t2/rules.py`, and add its code to `TAX_RULES` and `lines()` in `t2/jurisdictions.py`, which owns line 760 and picks the jurisdiction's rules and worksheet lines.
3. Add the code to `SUPPORTED_JURISDICTIONS` in `inputs.py`, and test as above (Ontario's tests are in `tests/test_t2_ontario.py`, including a rate change in the middle of the year).

Where a provincial amount is defined from a federal line but deliberately leaves something out (Ontario's business limit starts from line 410, not 428, because it ignores the passive income reduction), use the federal pieces it shares (`t2.business_limit_assigned`) rather than the federal total, so the difference stays visible.

Quebec and Alberta have their own corporate returns and are a different kind of project.

## Adding an input

1. Add the field to the dataclass and the reader in `inputs.py`, with validation that reports a clear problem (and quotes the form's or guide's wording when the check comes from one). Unknown keys stay errors.
2. Document it in [`input-format.md`](./input-format.md).
3. Expose it to rules in `t2/facts.py`, keeping "not answered" distinct from zero (leave the fact out; the rule then reports `MissingInput`).
4. Update the example returns in `examples/` if they need it.

## Tests

- **Rule tests** with figures worked by hand, the source quoted in the test's docstring.
- **CRA and Finance worked examples** wherever they exist (T4012's Schedule 8 examples, the CRA's dual-rate example, the GIFI appendix examples). Note any misprint you find.
- **Invariants** over generated returns, such as the CRA's net rates of 9% and 15% (`tests/test_t2_part1.py`) and the GIFI balance checks (`tests/test_gifi_statements.py`).
- **End-to-end examples** in `examples/`: each has `return.toml`, `trial-balance.csv`, a worked `expected.md` citing `examples/SOURCES.md`, and `expected.toml`. Work the expected figures independently of the code, and have someone (or an agent) who hasn't seen the code check them before they become regression tests.
- Only fictional names, business numbers and figures, labelled as fictional.

Before a pull request: `ruff check .`, `ruff format --check .`, `mypy` and `pytest`, the same as CI.
