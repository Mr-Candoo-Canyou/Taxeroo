# Input format

A return is prepared from two plain-text files, as proposed in [`MVP.md`](./MVP.md#4-input): `return.toml` for the facts that are not in the books, and `trial-balance.csv` for the books themselves. `src/taxeroo/inputs.py` reads and checks them. A complete fictional example is in [`examples/nunavut-services/`](../examples/nunavut-services/).

Both readers report every problem they find at once, not just the first.

## `return.toml`

```toml
format_version = 1

[corporation]
name = "Example Northern Services Ltd."   # fictional
business_number = "000000000RC0001"
jurisdiction = "NU"

[tax_year]
start = 2026-01-01
end = 2026-12-31

[status]
ccpc_throughout_year = true
associated_or_related = false
first_return = false
personal_services_business = false
taxable_capital_over_10_million = false

[[shareholders]]
name = "Shareholder A (fictional)"
common_shares_percent = 60

[[schedule1.adjustments]]
kind = "meals_and_entertainment"
amount = 2400.00
note = "Client meals, account 6420"

[payments]
instalments = 6000.00
```

| Key | Required | Meaning and checks |
|---|---|---|
| `format_version` | yes | `1`. Lets later versions of the format be told apart |
| `corporation.name` | yes | The corporation's name |
| `corporation.business_number` | yes | Line 001. Nine digits, `RC`, four digits, with or without spaces (`123456789RC0001` or `123456789 RC 0001`). "The BN (business number) is a 15-character number composed of three parts", and "The "RC" identifies the corporation income tax program" ([T4012, ch. 1][t4012-ch1]) |
| `corporation.jurisdiction` | yes | Line 750: the province or territory of the permanent establishment, as a two-letter code (`AB`, `BC`, `MB`, `NB`, `NL`, `NS`, `NT`, `NU`, `ON`, `PE`, `QC`, `SK`, `YT`) |
| `tax_year.start`, `tax_year.end` | yes | Lines 060 and 061, as dates. The end can't be before the start, and the year can't be longer than 371 days: "A fiscal period cannot be longer than 53 weeks (371 days)" ([T4012, ch. 1][t4012-ch1]) |
| `status.*` | yes | Five true-or-false answers that decide whether the return fits what Taxeroo can prepare (see below) |
| `[[shareholders]]` | no | Schedule 50: one entry per shareholder holding 10% or more, with `name` and `common_shares_percent` and/or `preferred_shares_percent` (0 to 100 each; at most 100 in total for each class) |
| `[[schedule1.adjustments]]` | no | Schedule 1 adjustments that can't be read from the books. `kind` is `meals_and_entertainment` (the amount subject to the 50% limit), `other_addition` or `other_deduction`; `amount` is more than zero, in dollars and cents; `note` explains it and is required for the `other_` kinds |
| `payments.instalments` | yes | Line 840: tax instalments paid for the year, zero or more |

Unknown keys are errors, so a typo can't silently drop an answer. Amounts are read as exact decimals and must have at most two decimal places.

### What Taxeroo can prepare so far

A valid return can still be outside the MVP profile ([`MVP.md`, section 1](./MVP.md#1-the-mvp-profile)). `scope_problems()` lists the reasons: a jurisdiction other than Nunavut, a corporation that was not a CCPC throughout the year, related or associated corporations, a first return, a personal services business, or taxable capital over $10 million.

## `trial-balance.csv`

The year-end trial balance **before closing entries**, one row per account, with the GIFI item the account belongs to:

```csv
account_number,account_name,gifi_code,balance
1000,Bank chequing,1002,72090.80
3100,Retained earnings - opening,3660,-20000.00
4000,Service revenue,8000,-250000.00
5000,Salaries,9066,120000.00
```

- The first row must be exactly `account_number,account_name,gifi_code,balance`.
- `balance`: debits positive, credits negative, in dollars and cents (at most two decimal places). The balances must add up to zero.
- `gifi_code`: a GIFI amount item from RC4088's Appendix A ([`data/gifi/`](../data/gifi/README.md)). Choosing it is the user's judgment: RC4088 says to "Select an exact match", then "select the most appropriate item", and "If you cannot find an appropriate item, select the generic item". Totals and net lines (items named "Total …", and 8519, 9369, 9899, 9970 and 9999) are rejected, because Taxeroo computes them.
- Before closing entries, the retained earnings account holds the opening balance, so it maps to 3660, "Retained earnings/deficit – Start".
- Account numbers must be unique. A spreadsheet's byte-order mark at the start of the file is ignored.

The reader keeps exact cents. Rounding to whole dollars for the GIFI happens later, as described in [`data/gifi/README.md`](../data/gifi/README.md#rounding-to-whole-dollars-and-the-totals).

[t4012-ch1]: https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/t4012/t2-corporation-income-tax-guide-chapter-1-page-1-t2-return.html
