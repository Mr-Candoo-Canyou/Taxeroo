# SPDX-License-Identifier: GPL-3.0-or-later
"""Packaging checks: version, licence headers."""

from __future__ import annotations

from importlib.metadata import metadata, version
from pathlib import Path

import taxeroo

ROOT = Path(__file__).resolve().parent.parent
SPDX = "SPDX-License-Identifier: GPL-3.0-or-later"


def test_version_matches_installed_metadata() -> None:
    assert taxeroo.__version__ == version("taxeroo")


def test_declared_licence_is_gpl3_or_later() -> None:
    assert metadata("taxeroo")["License-Expression"] == "GPL-3.0-or-later"


def test_every_source_file_has_spdx_header() -> None:
    """NIGHTLY.md, Rules: new source files carry the SPDX identifier."""
    files = [
        *ROOT.joinpath("src").rglob("*.py"),
        *ROOT.joinpath("tests").rglob("*.py"),
        *ROOT.joinpath("data").rglob("*.toml"),
        *ROOT.joinpath(".github", "workflows").glob("*.yml"),
        ROOT / "pyproject.toml",
    ]
    missing = [str(f.relative_to(ROOT)) for f in files if SPDX not in f.read_text("utf-8")[:300]]
    assert not missing, f"files without '{SPDX}': {missing}"
