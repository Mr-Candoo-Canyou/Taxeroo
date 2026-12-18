# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for the parameter-file loader and the rules in data/README.md."""

from __future__ import annotations

import datetime as dt
import re
from decimal import Decimal
from pathlib import Path

import pytest

from taxeroo.data_files import DataFileError, load_all, load_parameter

REPO_DATA = Path(__file__).resolve().parent.parent / "data"

# Fictional values: these tests check the file format, not any real rate.
VALID = """\
# SPDX-License-Identifier: GPL-3.0-or-later
description = "Example rate"
unit = "fraction"

[[values]]
effective = 2019-01-01
value = 0.04
source = "https://example.org/old"
quote = "the rate is 4%"
accessed = 2026-12-18
effective_known = false

[[values]]
effective = 2019-07-01
value = 0.03
source = "https://example.org/new"
quote = "the rate is 3%"
accessed = 2026-12-18
note = "Applies to taxation years that include July 1, 2019."
"""


def write(tmp_path: Path, text: str, folder: str = "ca-nu", name: str = "example_rate") -> Path:
    path = tmp_path / folder / f"{name}.toml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def test_valid_file_loads_with_exact_decimals(tmp_path: Path) -> None:
    param = load_parameter(write(tmp_path, VALID))
    assert param.key == "ca-nu/example_rate"
    assert param.unit == "fraction"
    assert [v.effective for v in param.values] == [dt.date(2019, 1, 1), dt.date(2019, 7, 1)]
    # Exact decimals, not binary floats: Decimal("0.03") != Decimal(0.03).
    assert param.values[1].value == Decimal("0.03")
    assert param.values[0].effective_known is False
    assert param.values[1].effective_known is True
    assert param.values[1].note is not None
    assert param.values[0].note is None


def test_integer_dollar_amount_becomes_decimal(tmp_path: Path) -> None:
    text = VALID.replace('unit = "fraction"', 'unit = "CAD"').replace("0.04", "500000")
    param = load_parameter(write(tmp_path, text))
    assert param.values[0].value == Decimal(500000)
    assert isinstance(param.values[0].value, Decimal)


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (('source = "https://example.org/new"\n', ""), "missing ['source']"),
        (('quote = "the rate is 3%"\n', ""), "missing ['quote']"),
        (("accessed = 2026-12-18\nnote", "note"), "missing ['accessed']"),
        (('source = "https://example.org/new"', 'source = "http://example.org/new"'), "https://"),
        (('quote = "the rate is 3%"', 'quote = "  "'), "non-empty string"),
        (('unit = "fraction"', 'unit = "percent"'), "unit 'percent'"),
        (("value = 0.03", "value = 3"), "between 0 and 1"),
        (("value = 0.03", "value = -0.01"), "between 0 and 1"),
        (("value = 0.03", "value = true"), "must be a number"),
        (("value = 0.03", 'value = "0.03"'), "must be a number"),
        (("effective = 2019-07-01", "effective = 2019-07-01T00:00:00"), "with no time"),
        (("effective = 2019-07-01", "effective = 2019-01-01"), "strictly increasing"),
        (("effective = 2019-07-01", "effective = 2018-12-31"), "strictly increasing"),
        (("effective_known = false", 'effective_known = "no"'), "true or false"),
        (("effective_known = false", "efective_known = false"), "unknown keys"),
        (('description = "Example rate"', 'description = "Example rate"\nsource = "x"'), "unknown"),
        (
            ('note = "Applies to taxation years that include July 1, 2019."', 'note = ""'),
            "non-empty",
        ),
    ],
)
def test_invalid_files_are_rejected(tmp_path: Path, change: tuple[str, str], message: str) -> None:
    old, new = change
    assert old in VALID, f"test setup: {old!r} not in VALID"
    path = write(tmp_path, VALID.replace(old, new, 1))
    with pytest.raises(DataFileError, match=re.escape(message)):
        load_parameter(path)


def test_days_must_be_whole(tmp_path: Path) -> None:
    text = VALID.replace('unit = "fraction"', 'unit = "days"').replace("0.03", "1.5")
    with pytest.raises(DataFileError, match="must be whole"):
        load_parameter(write(tmp_path, text))


def test_empty_values_rejected(tmp_path: Path) -> None:
    text = 'description = "x"\nunit = "CAD"\nvalues = []\n'
    with pytest.raises(DataFileError, match="non-empty array"):
        load_parameter(write(tmp_path, text))


def test_invalid_toml_rejected(tmp_path: Path) -> None:
    with pytest.raises(DataFileError, match="not valid TOML"):
        load_parameter(write(tmp_path, "description = \n"))


def test_unknown_jurisdiction_folder_rejected(tmp_path: Path) -> None:
    with pytest.raises(DataFileError, match="not a known jurisdiction"):
        load_parameter(write(tmp_path, VALID, folder="nunavut"))


def test_bad_file_name_rejected(tmp_path: Path) -> None:
    with pytest.raises(DataFileError, match="snake_case"):
        load_parameter(write(tmp_path, VALID, name="Lower-Rate"))


def test_load_all_keys_by_jurisdiction_and_name(tmp_path: Path) -> None:
    write(tmp_path, VALID, folder="ca", name="a_rate")
    write(tmp_path, VALID, folder="ca-nu", name="b_rate")
    assert sorted(load_all(tmp_path)) == ["ca-nu/b_rate", "ca/a_rate"]


@pytest.mark.parametrize("relative", ["loose.toml", "ca/nested/deep.toml"])
def test_load_all_rejects_files_at_the_wrong_depth(tmp_path: Path, relative: str) -> None:
    path = tmp_path / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(VALID, encoding="utf-8")
    with pytest.raises(DataFileError, match="exactly one folder deep"):
        load_all(tmp_path)


def test_every_repository_data_file_is_valid() -> None:
    """Every parameter shipped in data/ follows the rules, citations included."""
    assert (REPO_DATA / "README.md").is_file()
    for param in load_all(REPO_DATA).values():
        assert param.values, param.key


def test_load_all_skips_reference_folders(tmp_path: Path) -> None:
    """data/gifi/ holds a reference table with its own loader, not dated parameters."""
    (tmp_path / "gifi").mkdir()
    (tmp_path / "gifi" / "source.toml").write_text('title = "x"\n', encoding="utf-8")
    write(tmp_path, VALID, folder="ca", name="a_rate")
    assert list(load_all(tmp_path)) == ["ca/a_rate"]
