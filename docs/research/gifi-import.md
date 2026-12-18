# GIFI import files: is the layout documented?

Research note, written 2026-12-18, for the "GIFI import file" task in `NIGHTLY.md`. The MVP proposal hoped Taxeroo could write a file that certified T2 software imports, so the financial statements need not be retyped ([`MVP.md`, section 5](../MVP.md#5-output)). Before writing one, the layout has to be documented somewhere.

**Finding: no public page read documents the layout of a GIFI import file.** The pages give file extensions and which programs read or write them, but no field order, separators, header, sign convention, decimals, or how Schedule 100 and Schedule 125 amounts are told apart.

| Page | What it says about the format | Date |
|---|---|---|
| [TaxCycle: Import GIFI from a file][taxcycle] | TaxCycle can import GIFI "from a file with a GFI, CSV or TXT extension", into "the GIFI schedules (S100, S101, and S125)". A CSV made by hand should "follow the sample file format", which is a sample file shipped with TaxCycle ("Just copy the format provided"); the page doesn't describe it | Updated 2025-07-15 |
| [CaseWare: Export to GIFI][caseware] | For TaxPrep, "Data is exported to a comma-delimited file (.GFI)"; for ProFile, "a comma-delimited file (.GFI) or to a ProFile T2 file (.GT2)"; for TaxCycle, a TaxCycle T2 file. "The export automatically adjusts for positive and negative balances as required for GIFI filing purposes" (a ($10,000.00) balance in 3600 "will export as 10,000.00"), and "Balances including cents should be adjusted within the tax application" | No date shown |
| [Intuit: How to use GIFI Import in Pro Tax][intuit] | "The .gfi file is a standard format." "Files can be generated from other accounting programs like Sage and Caseware." | Published 2026-04-02 |
| [Sage 50: Export GIFI Codes][sage] | Menu steps only: "Consult the manual of your tax reporting software for instructions for importing the GIFI codes." | Published 2017-06-19 |
| [fileinfo.com: .GFI][fileinfo] (aggregator) | "Financial information file saved in the General Index of Financial Information (GIFI) format", used by QuickBooks and TurboTax | Updated 2014-12-30 |

All are third-party vendor pages; none is from the CRA. Whether the products named are on the CRA's certified list wasn't checked.

## What this means

- Writing a `.gfi` file from guesses (for example, one `code,amount` pair per line) risks a file that imports wrongly without saying so. That would be worse than no file, because the worksheet already lists every GIFI amount for typing in.
- Three ways forward, for Will to choose (`NIGHTLY.md`, Questions):
  1. **A real sample.** A `.gfi` or CSV exported from accounting software or certified T2 software for a *fictional* company, or TaxCycle's shipped sample CSV, would show the actual layout. Taxeroo would then write the same layout, cite the sample, and test against it.
  2. **Ask a vendor** for their import specification, if one is published to developers.
  3. **Skip it for the MVP.** The worksheet and `results.json` already give every GIFI amount by code.

## Sources

Pages read 2026-12-18, some from cached copies.

[taxcycle]: https://www.taxcycle.com/documentation/data-import/gifi-import
[caseware]: https://www.caseware.com/docs/en/desktop/working-papers/practice/tax-canada/export-gifi
[intuit]: https://quickbooks.intuit.com/learn-support/en-ca/help-article/accountant-reports/use-gifi-import-pro-tax/L4CdWQNLb_CA_en_CA
[sage]: https://help-sage50.na.sage.com/en-ca/core/2017/Content/Accounts/ExportGIFI.htm
[fileinfo]: https://fileinfo.com/extension/gfi
