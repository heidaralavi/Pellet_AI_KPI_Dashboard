"""Excel ingestion helpers with deterministic handling of duplicate headers."""

from __future__ import annotations

import zipfile
from functools import lru_cache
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


def _read_excel_frame(
    path: str,
    sheet_name: str | int,
    file_mtime_ns: int,
    file_size: int,
    kwargs_items: tuple[tuple[str, Any], ...],
) -> pd.DataFrame:
    """Read one workbook snapshot and retain it in the process-local cache."""
    del file_mtime_ns, file_size  # Included in the cache key for invalidation.
    options = dict(kwargs_items)
    try:
        with zipfile.ZipFile(path) as workbook:
            if "xl/workbook.xml" not in workbook.namelist():
                raise ValueError("workbook has no worksheets")
        raw = pd.read_excel(path, sheet_name=sheet_name, header=None, **options)
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        raise ValueError("Unable to read Excel workbook: invalid format or unreadable structure") from exc
    if raw.empty:
        raise ValueError("Excel workbook is empty or has no header row")

    original_headers = tuple(raw.iloc[0].tolist())
    frame = raw.iloc[1:].copy().reset_index(drop=True)
    frame.columns = _unique_headers(original_headers)
    frame.attrs["original_headers"] = original_headers
    return frame


_read_excel_frame_cached = lru_cache(maxsize=16)(_read_excel_frame)


def read_excel(
    path: str | Path,
    *,
    sheet_name: str | int = 0,
    **kwargs: Any,
) -> pd.DataFrame:
    """Read a worksheet safely, using a copy of a cached file snapshot.

    Repeated headers receive stable ``__2``, ``__3`` suffixes. Empty header
    cells receive positional ``unnamed_column_N`` names. Source files remain
    unchanged. Results are cached per file modification time/size and a copy
    is returned to prevent callers from mutating the shared cached frame.
    """
    if "header" in kwargs or "names" in kwargs:
        raise TypeError("header and names are managed by this Excel reader")

    source = Path(path).resolve(strict=True)
    stat = source.stat()
    options = tuple(sorted(kwargs.items()))
    frame = _read_excel_frame_cached(
        str(source), sheet_name, stat.st_mtime_ns, stat.st_size, options
    )
    return frame.copy(deep=True)
