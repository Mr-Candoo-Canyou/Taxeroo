# SPDX-License-Identifier: GPL-3.0-or-later
"""Citations shared by the T2 rules. Details and dates: docs/research/t2-lines.md."""

from __future__ import annotations

from taxeroo.engine import Citation

_T4012 = "https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/t4012/"
T4012_EDITION = "2025 guide, T4012(E) Rev. 25, modified 2026-05-28"


def t4012(chapter: int, locator: str, quote: str = "") -> Citation:
    pages = {
        1: "t2-corporation-income-tax-guide-chapter-1-page-1-t2-return.html",
        3: "t2-corporation-income-tax-guide-chapter-3-page-3-t2-return.html",
        4: "t2-corporation-income-tax-guide-chapter-4-page-4-t2-return.html",
        5: "t2-corporation-income-tax-guide-chapter-5-page-5-t2-return.html",
        7: "t2-corporation-income-tax-guide-chapter-7-page-8-t2-return.html",
        8: "t2-corporation-income-tax-guide-chapter-8-page-9-t2-return.html",
    }
    return Citation(
        "T4012 T2 Corporation – Income Tax Guide",
        T4012_EDITION,
        f"Chapter {chapter}, {locator}",
        _T4012 + pages[chapter],
        quote,
    )


#: The Schedule 1 form. canada.ca refuses the fetch tool for its PDFs, so the form was read
#: from a copy of the CRA's form hosted by CCH (third party). It is the edition for "2019
#: and later tax years"; the 2026 edition is still to be checked (t2-lines.md, open items).
SCH1_EDITION = "T2 SCH 1 E (19), code 1901, 2019 and later tax years (copy hosted by CCH)"
SCH1_URL = "https://www.cchwebsites.com/content/pdf/tax_forms/ca/en/t2sch1_en.pdf"


def sch1(locator: str, quote: str = "") -> Citation:
    return Citation(
        "T2 Schedule 1, Net Income (Loss) for Income Tax Purposes",
        SCH1_EDITION,
        locator,
        SCH1_URL,
        quote,
    )


#: The T2 return and Schedule 7, read like Schedule 1 from copies hosted by CCH: the T2 is
#: the 2022 edition and Schedule 7 the 2021 edition. The CRA lists 2026 editions of both, so
#: their wording is still to be checked against those (t2-lines.md, open items).
T2_EDITION = "T2 E (22), code 2102, 2021 and later tax years (copy hosted by CCH)"
T2_URL = "https://www.cchwebsites.com/content/pdf/tax_forms/ca/en/t2_en.pdf"
SCH7_EDITION = "T2 SCH 7 E (21), code 1902, 2019 and later tax years (copy hosted by CCH)"
SCH7_URL = "https://www.cchwebsites.com/content/pdf/tax_forms/ca/en/t2sch7_en.pdf"


def t2form(locator: str, quote: str = "") -> Citation:
    return Citation("T2 Corporation Income Tax Return", T2_EDITION, locator, T2_URL, quote)


def sch7(locator: str, quote: str = "") -> Citation:
    return Citation(
        "T2 Schedule 7, Aggregate Investment Income and Income Eligible for the Small "
        "Business Deduction",
        SCH7_EDITION,
        locator,
        SCH7_URL,
        quote,
    )


RC4088_URL = (
    "https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/"
    "rc4088/general-index-financial-information-gifi.html"
)


def rc4088(locator: str, quote: str = "") -> Citation:
    return Citation(
        "RC4088 General Index of Financial Information (GIFI)",
        "RC4088(E) Rev. 23, modified 2023-08-24",
        locator,
        RC4088_URL,
        quote,
    )
