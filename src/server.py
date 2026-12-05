"""Read-only MCP tools for PelletPulse factory data.

All MCP tools for this project are registered in this single server module.
"""

from __future__ import annotations

import os

from fastmcp import FastMCP

import analysis
from data_config import DEFAULT_DATA_CONFIG

mcp = FastMCP("PelletPulse")


@mcp.tool(
    name="list_factory_areas",
    description=(
        "Return the factory area names from the Locations table. "
        "Currently returns LocationName values only; duplicate names and source order are preserved."
    ),
)
def list_factory_areas() -> list[str]:
    """List factory area names. Tags may be added to the output in a future version."""
    return analysis.list_factory_areas(DEFAULT_DATA_CONFIG)


@mcp.tool(
    name="calculate_mttr",
    description=(
        "Calculate MTTR in hours for an equipment family, an equipment component, or a factory area "
        "within an inclusive Jalali month range, optionally returning a monthly trend. "
        "Only corrective/emergency work orders in completed statuses with at least one downtime value qualify. "
        "Equipment accepts exact TagNo or serial number; component is an asset TagNo or serial number within equipment."
    ),
)
def calculate_mttr(
    jalali_year: int,
    start_month: str,
    end_month: str,
    equipment: str | None = None,
    area_name: str | None = None,
    component: str | None = None,
) -> dict[str, object]:
    """Calculate MTTR and monthly trend for equipment/component/area."""
    return analysis.calculate_mttr(
        jalali_year, start_month, end_month, equipment, area_name, component, config=DEFAULT_DATA_CONFIG
    )


@mcp.tool(
    name="summarize_area_work_orders",
    description=(
        "Summarize work orders for a factory area in an inclusive Jalali month range, grouped by work-order type and status. "
        "Optionally filter by an exact WorkOrderTypeName such as اصلاحی or اضطراری. Uses report date and area location joins."
    ),
)
def summarize_area_work_orders(
    area_name: str,
    jalali_year: int,
    start_month: str,
    end_month: str,
    work_order_type: str | None = None,
) -> dict[str, object]:
    """Summarize area work orders by type and status for an inclusive Jalali month range."""
    return analysis.summarize_area_work_orders(
        area_name, jalali_year, start_month, end_month, work_order_type, config=DEFAULT_DATA_CONFIG
    )


@mcp.tool(
    name="count_work_orders_by_component",
    description=(
        "Count work orders for an equipment and all asset descendants, grouped by referenced component, "
        "within inclusive Jalali report-date months. Equipment accepts exact TagNo or serial number. "
        "By default returns only components with work orders, status totals, and unresolved references; "
        "set include_zero_count_components=true to include every component."
    ),
)
def count_work_orders_by_component(
    equipment: str,
    jalali_year: int,
    start_month: str,
    end_month: str,
    include_zero_count_components: bool = False,
) -> dict[str, object]:
    """Count work orders by component for inclusive Jalali months of report date."""
    return analysis.count_work_orders_by_component(
        equipment,
        jalali_year,
        start_month,
        end_month,
        include_zero_count_components=include_zero_count_components,
        config=DEFAULT_DATA_CONFIG,
    )

_require_columns = analysis._require_columns
_clean = analysis._clean
_ascii_digits = analysis._ascii_digits
_jalali_date = analysis._jalali_date
_month_number = analysis._month_number
_load_jalali_date_range = analysis._load_jalali_date_range
_resolve_asset_family_codes = analysis._resolve_asset_family_codes
_status_counts = analysis._status_counts
_resolve_area_codes = analysis._resolve_area_codes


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
