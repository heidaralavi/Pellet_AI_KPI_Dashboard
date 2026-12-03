"""Excel ingestion helpers with deterministic handling of duplicate headers."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd


def _unique_headers(values: tuple[Any, ...]) -> list[str]:
    """Return non-empty, unique headers while retaining their source order."""
    result: list[str] = []
    used: set[str] = set()

    for position, value in enumerate(values, start=1):
        base = "" if value is None or pd.isna(value) else " ".join(str(value).split())
        if not base or base.lower().startswith("unnamed:"):
            base = f"unnamed_column_{position}"

        candidate = base
        suffix = 2
        while candidate in used:
            candidate = f"{base}__{suffix}"
            suffix += 1
        used.add(candidate)
        result.append(candidate)

    return result


def read_excel(
    path: str | Path,
    *,
    sheet_name: str | int = 0,
    **kwargs: Any,
) -> pd.DataFrame:
    """Read a worksheet without failing or losing fields on repeated headers.

    Repeated headers receive stable ``__2``, ``__3`` suffixes. Empty header
    cells receive positional ``unnamed_column_N`` names. Source files remain
    unchanged; the original header row is retained in ``DataFrame.attrs``.
    """
    if "header" in kwargs or "names" in kwargs:
        raise TypeError("header and names are managed by this Excel reader")

    raw = pd.read_excel(path, sheet_name=sheet_name, header=None, **kwargs)
    if raw.empty:
        return raw

    original_headers = tuple(raw.iloc[0].tolist())
    headers = _unique_headers(original_headers)
    frame = raw.iloc[1:].copy().reset_index(drop=True)
    frame.columns = headers
    frame.attrs["original_headers"] = original_headers
    return frame
