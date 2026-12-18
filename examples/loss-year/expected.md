# Expected results: Example Polar Design Inc. (fictional)

Calendar 2026, Nunavut, a loss year. Sources: [`../SOURCES.md`](../SOURCES.md).

**GIFI (RC4088).** Fees 120,000 − expenses 141,000 = **9999 = −21,000**. No income taxes.

**Schedule 8.** Class 10: 30% × 6,000 = **1,800** (the maximum is claimed by default; a corporation in a loss year may prefer to claim less, which `claim` in `return.toml` allows).

**Schedule 1.** A −21,000 + 104 3,000 + 121 500 = B −17,500; − 403 1,800 = C **−19,300** → line 300.

**T2.** 360 = 0 ("If the result is a loss, enter "0" on line 360", T4012 ch. 3). 400 = 0, so the SBD base is 0 and every Part I line is 0. **700 = 0**, **760 = 0**.

**Schedule 4** (form T2 SCH 4 E (21), Part 1). No losses brought forward. The current-year non-capital loss is the net loss on line 300: **line 110 = 19,300** ("If amount 1L is negative, enter it on line 110 as a positive"). Nothing is applied (line 130 = 0), so **line 180 = 19,300** carries forward. Carrying it back to earlier years (lines 901 to 903) isn't supported yet.

**Summary.** 770 = 0; instalments 2,000; **refund 2,000**.
