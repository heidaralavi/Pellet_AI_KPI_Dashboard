"""Read-only MCP tools for PelletPulse factory data.

All MCP tools for this project are registered in this single server module.
"""

from __future__ import annotations

import os
from pathlib import Path

import pandas as pd
from fastmcp import FastMCP

from pelletpulse_excel import read_excel

DEFAULT_LOCATIONS_FILE = Path(__file__).resolve().parents[1] / "data" / "AI_18_Locations.xlsx"
LOCATIONS_FILE = Path(os.environ.get("PELLETPULSE_LOCATIONS_FILE", DEFAULT_LOCATIONS_FILE)).resolve()

mcp = FastMCP("PelletPulse")


def _read_location_names(path: Path | None = None) -> list[str]:
    """Return LocationName values in source order, preserving duplicates."""
    source = LOCATIONS_FILE if path is None else path
    if not source.is_file():
        raise FileNotFoundError(f"Locations workbook not found: {source}")

    locations = read_excel(source)
    if "LocationName" not in locations.columns:
        raise ValueError("Locations workbook must contain a 'LocationName' column")

    values: list[str] = []
    for value in locations["LocationName"].tolist():
        if pd.isna(value):
            continue
        name = str(value).strip()
        if name:
            values.append(name)
    return values


@mcp.tool(
    name="list_factory_areas",
    description=(
        "Return the factory area names from the Locations table. "
        "Currently returns LocationName values only; duplicate names and source order are preserved."
    ),
)
def list_factory_areas() -> list[str]:
    """List factory area names. Tags may be added to the output in a future version."""
    return _read_location_names()


def main() -> None:
    """Run the MCP server using the selected FastMCP transport."""
    transport = os.environ.get("PELLETPULSE_MCP_TRANSPORT", "stdio").strip().lower()
    if transport not in {"stdio", "http"}:
        raise ValueError("PELLETPULSE_MCP_TRANSPORT must be 'stdio' or 'http'")
    if transport == "http":
        mcp.run(transport="http", host="127.0.0.1", port=8000)
    else:
        mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
