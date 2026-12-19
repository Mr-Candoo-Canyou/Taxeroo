# SPDX-License-Identifier: GPL-3.0-or-later
"""Load and check the dated, cited parameter files in ``data/``.

The layout and format are described in ``data/README.md``. This module only
reads and validates the files. Looking up the value in force for a tax year,
and prorating by days when it changes, belong to the calculation engine.
"""

from __future__ import annotations

import datetime as dt
import itertools
import re
import tomllib
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Any

#: ``ca`` is federal; the rest are ``ca-`` plus the ISO 3166-2:CA code.
JURISDICTIONS = frozenset(
    {"ca"}
    | {
        f"ca-{code}"
        for code in ("ab", "bc", "mb", "nb", "nl", "ns", "nt", "nu", "on", "pe", "qc", "sk", "yt")
    }
)

#: Folders of reference tables that are not dated parameters (see data/README.md).
REFERENCE_FOLDERS = frozenset({"gifi", "gst-quick"})

UNITS = frozenset({"fraction", "CAD", "days"})

_NAME = re.compile(r"^[a-z][a-z0-9_]*$")
_FILE_KEYS = {"description", "unit", "values"}
_VALUE_REQUIRED = {"effective", "value", "source", "quote", "accessed"}
_VALUE_OPTIONAL = {"effective_known", "note"}


class DataFileError(ValueError):
    """A parameter file is missing, malformed, or lacks a citation."""


@dataclass(frozen=True)
class DatedValue:
    """One value of a parameter, from its effective date until the next one."""

    effective: dt.date
    value: Decimal
    source: str
    quote: str
    accessed: dt.date
    effective_known: bool = True
    note: str | None = None


@dataclass(frozen=True)
class Parameter:
    """A rate, threshold or limit, with its full dated history."""

    jurisdiction: str
    name: str
    description: str
    unit: str
    values: tuple[DatedValue, ...]

    @property
    def key(self) -> str:
        """The name the engine uses, for example ``ca-nu/lower_rate``."""
        return f"{self.jurisdiction}/{self.name}"


def load_parameter(path: Path) -> Parameter:
    """Read one parameter file and check it against the rules in ``data/README.md``."""
    jurisdiction = path.parent.name
    name = path.stem
    if jurisdiction not in JURISDICTIONS:
        raise DataFileError(f"{path}: folder {jurisdiction!r} is not a known jurisdiction")
    if path.suffix != ".toml" or not _NAME.match(name):
        raise DataFileError(f"{path}: file name must be snake_case with a .toml extension")

    try:
        with path.open("rb") as f:
            raw = tomllib.load(f, parse_float=Decimal)
    except tomllib.TOMLDecodeError as e:
        raise DataFileError(f"{path}: not valid TOML: {e}") from e

    _check_keys(path, "file", raw, required=_FILE_KEYS, optional=set())
    description = _nonempty_str(path, "description", raw["description"])
    unit = raw["unit"]
    if unit not in UNITS:
        raise DataFileError(f"{path}: unit {unit!r} is not one of {sorted(UNITS)}")
    entries = raw["values"]
    if not isinstance(entries, list) or not entries:
        raise DataFileError(f"{path}: 'values' must be a non-empty array of tables")

    values = tuple(_dated_value(path, i, entry, unit) for i, entry in enumerate(entries))
    for earlier, later in itertools.pairwise(values):
        if later.effective <= earlier.effective:
            raise DataFileError(
                f"{path}: effective dates must be strictly increasing "
                f"({earlier.effective} then {later.effective})"
            )
    return Parameter(jurisdiction, name, description, unit, values)


def load_all(data_dir: Path) -> dict[str, Parameter]:
    """Load every parameter file under ``data_dir``, keyed by ``jurisdiction/name``.

    Reference folders such as ``gifi/`` are skipped; they have their own loaders.
    """
    files = [
        p
        for p in data_dir.rglob("*.toml")
        if p.relative_to(data_dir).parts[0] not in REFERENCE_FOLDERS
    ]
    stray = [p for p in files if p.parent.parent != data_dir]
    if stray:
        raise DataFileError(f"parameter files must be exactly one folder deep: {stray}")
    params: dict[str, Parameter] = {}
    for path in sorted(files):
        param = load_parameter(path)
        params[param.key] = param
    return params


def _dated_value(path: Path, index: int, entry: Any, unit: str) -> DatedValue:
    where = f"values[{index}]"
    if not isinstance(entry, dict):
        raise DataFileError(f"{path}: {where} must be a table")
    _check_keys(path, where, entry, required=_VALUE_REQUIRED, optional=_VALUE_OPTIONAL)

    effective = _date(path, f"{where}.effective", entry["effective"])
    accessed = _date(path, f"{where}.accessed", entry["accessed"])
    value = _number(path, f"{where}.value", entry["value"], unit)

    source = _nonempty_str(path, f"{where}.source", entry["source"])
    if not source.startswith("https://"):
        raise DataFileError(f"{path}: {where}.source must be an https:// URL")
    quote = _nonempty_str(path, f"{where}.quote", entry["quote"])

    effective_known = entry.get("effective_known", True)
    if not isinstance(effective_known, bool):
        raise DataFileError(f"{path}: {where}.effective_known must be true or false")
    note = entry.get("note")
    if note is not None:
        note = _nonempty_str(path, f"{where}.note", note)

    return DatedValue(effective, value, source, quote, accessed, effective_known, note)


def _check_keys(
    path: Path, where: str, table: dict[str, Any], *, required: set[str], optional: set[str]
) -> None:
    missing = required - table.keys()
    if missing:
        raise DataFileError(f"{path}: {where} is missing {sorted(missing)}")
    unknown = table.keys() - required - optional
    if unknown:
        raise DataFileError(f"{path}: {where} has unknown keys {sorted(unknown)}")


def _nonempty_str(path: Path, where: str, value: Any) -> str:
    if not isinstance(value, str) or not value.strip():
        raise DataFileError(f"{path}: {where} must be a non-empty string")
    return value


def _date(path: Path, where: str, value: Any) -> dt.date:
    # A TOML date-time is a datetime, which is also a date: reject it explicitly.
    if not isinstance(value, dt.date) or isinstance(value, dt.datetime):
        raise DataFileError(f"{path}: {where} must be a date such as 2026-01-01, with no time")
    return value


def _number(path: Path, where: str, value: Any, unit: str) -> Decimal:
    if isinstance(value, bool) or not isinstance(value, int | Decimal):
        raise DataFileError(f"{path}: {where} must be a number")
    number = Decimal(value)
    if not number.is_finite():
        raise DataFileError(f"{path}: {where} must be finite")
    if unit == "fraction" and not Decimal(0) <= number <= Decimal(1):
        raise DataFileError(f"{path}: {where} is a fraction and must be between 0 and 1")
    if unit in {"CAD", "days"} and number < 0:
        raise DataFileError(f"{path}: {where} must not be negative")
    if unit == "days" and number != number.to_integral_value():
        raise DataFileError(f"{path}: {where} is a number of days and must be whole")
    return number
