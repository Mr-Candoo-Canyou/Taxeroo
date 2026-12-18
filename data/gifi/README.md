# GIFI items

The General Index of Financial Information (GIFI) is "a standard list of codes that you use to prepare your financial statements", and "All corporations (except for insurance corporations) should prepare their financial statement information using the GIFI ... codes and file it with their T2 returns" ([CRA, GIFI][gifi-page], modified 2026-10-19).

- `rc4088-rev23-items.csv`: every item in RC4088's Appendix A, "Complete listing of the GIFI items" ([RC4088][rc4088], RC4088(E) Rev. 23, modified 2023-08-24): 769 codes.
- `source.toml`: where the table comes from and how it was transcribed. Tests check the table against it.

Unlike the files in the jurisdiction folders, this is not a dated parameter: a new edition of RC4088 gets a new CSV next to this one, and the engine chooses the edition by tax year.

## Columns

| Column | Meaning |
|---|---|
| `code` | Four-digit GIFI code, as printed (`0001` to `0003` are the income statement's text fields) |
| `name` | The item's name, word for word from RC4088. RC4088's descriptions are not copied |
| `section` | Where RC4088 lists it, by code range: current assets, capital assets, long-term assets, assets held in trust and total assets, current liabilities, long-term liabilities, shareholder equity, partners' capital, retained earnings, income statement information, other comprehensive income, revenue, cost of sales, operating expenses, farming revenue, farming expenses, and net income, extraordinary items and income taxes |
| `schedule` | `100` (balance sheet, including retained earnings) or `125` (income statement) |
| `marked` | `*` where RC4088 prints an asterisk before the code (1787, 2920, 8237, 8242). What the asterisk means is not stated in the text read |
| `note` | Transcription notes, for example where a name was read across a page-window boundary |

## Validity checks

`src/taxeroo/gifi.py` applies the checks RC4088 states, each with its quote:

- **Required items.** A corporation's GIFI "must include the following items": 2599 Total assets, 3499 Total liabilities, 3620 Total shareholder equity, 8299 Total revenue ("must be reported if there is no farming revenue"), 9368 Total expenses ("must be reported if there are no farming expenses"), 9659 Total farm revenue ("must be reported if there are no amounts under any of items 8000 to 8299"), 9898 Total farm expenses ("must be reported if there are no amounts under any of items 8300 to 9368"), 3849 Retained earnings/deficit – End ("must be reported if you are reporting retained earnings") and 9999 ("Item 9999 must be reported"). "The amount of a required item may be nil. If so, enter "0.""
- **Whole dollars.** "Report your financial statement amounts in actual dollars. Do not report cents."
- **Balance sheet.** "total assets = (equals) total liabilities + (plus) total equity".
- **Income statement.** "total revenue − (minus) total expenses = (equals) net non-farming income" (8299 − 9368 = 9369); "total farm revenue − (minus) total farm expenses = (equals) net farm income" (9659 − 9898 = 9899); 9970 is "the sum of item 9369 – Net non-farming income, and item 9899 – Net farm income"; and RC4088's Appendix B example works 9368 = 8518 + 9367.
- **Retained earnings.** 3849 "should be the same amount reported under item 3600 – Retained earnings/deficit"; 3680 "should be equal to the amount reported under item 9999", and "If there is an amount reported under item 9998, item 3680 should be equal to item 9999 plus or minus item 9998."

Not checked yet: that each total equals the sum of the items in its range. RC4088 says "The generic item at the start of each block does not represent the total of the items in the block", and contra items (allowances, accumulated amortization) carry signs, so these sums belong with the task that builds Schedules 100 and 125 from the trial balance.

## Rounding to whole dollars, and the totals

RC4088 requires whole dollars and gives one example, "report cash of $10,500.75 as 10501 under item 1001 – Cash". It gives no rule for what to do when rounded items no longer add up to a total, but the information "has to balance", and RC4088 says "Do not report only subtotals and totals". Taxeroo therefore does this (decided 2026-12-18; the reasoning is mine, the constraints are RC4088's):

1. **Add first, then round.** Each GIFI item's amount is the exact sum, in cents, of the trial-balance accounts mapped to it. That sum is rounded once, to the nearest dollar, with halves rounded away from zero (consistent with the 10,500.75 → 10,501 example; RC4088 has no example of exactly 50 cents). Negative amounts are allowed: "you should mark negative amounts using brackets or a minus sign".
2. **Totals come from rounded items.** Every total and net line (1599, 2599, 3499, 3620, 8299, 9368, 9369, 9999 and the rest) is the sum of the rounded items under it, never the rounded exact total. That way the statements as filed add up.
3. **Balance by adjusting the largest rounding remainder.** Rounding each item can leave the balance sheet (2599 = 3499 + 3620) or the retained-earnings tie (3680 = 9999) out by a few dollars. When that happens, Taxeroo moves the difference, one dollar at a time, onto the items whose rounding moved them furthest in the needed direction (the largest-remainder method), so no item is ever more than one dollar from its exact amount. Remainders are compared as exact decimals; a tie goes to the lower GIFI code, which puts balance-sheet items before income-statement items, so net income (9999) moves only when nothing else can. Opening retained earnings (3660) is never adjusted, because it must match last year's closing figure. The worksheet lists every adjustment; none is silent. (An independent check of the example return found exactly such a tie, between 2621 and 8811, on 2026-12-18.)
4. **Checks run on the rounded figures**, which are what the CRA receives.

`src/taxeroo/gifi_statements.py` does all four steps when it builds Schedules 100 and 125 from the trial balance. Each total there records its formula, the RC4088 words it rests on, and whether the formula is stated by RC4088 or inferred.

### Signs and formulas that are inferred, not stated

RC4088's Appendix D shows accumulated amortization and a deficit in brackets, and expenses, income taxes and net income as positive figures. So Taxeroo keeps the books' sign for assets, cost of sales, expenses and income taxes, and reverses it for liabilities, equity, retained earnings and revenue. Points RC4088 doesn't settle in the text read, to confirm against certified software:

- **Dividends declared (3700 to 3702)** are reported as negative amounts, so that 3849 is "the sum of all retained earnings amounts". RC4088's examples have no dividends.
- **9999** is computed as 9970 − 9990 − 9995. RC4088 calls it "the net amount of" 9970, 9975, 9976, 9980, 9985, 9990, 9995 and 9998 without giving signs. Appendix D's figures fit (5,446 − 1,400 = 4,046). The other items aren't supported yet.
- **3499** includes 3460 (subordinated debt) and 3470 (amounts held in trust), which RC4088 lists after 3450 but before 3499. **1599, 2589, 3139, 3450, 3640 and 8089** have no description in RC4088; they are computed as the sums their names and positions suggest.

[gifi-page]: https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/corporations/corporation-income-tax-return/completing-your-corporation-income-tax-t2-return/general-index-financial-information-gifi.html
[rc4088]: https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/rc4088/general-index-financial-information-gifi.html
