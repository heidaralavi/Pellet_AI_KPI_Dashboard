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


@mcp.tool(
    name="summarize_work_order_material_plan",
    description=(
        "List planned parts/materials for one exact work-order number or WorkOrderID. "
        "Returns user-facing part code and description, unit, planned WorkOrderPartQty, "
        "StandardForecastQty, installed quantity when present, and their comparison. "
        "This is the material plan, not proof of warehouse delivery or actual consumption."
    ),
)
def summarize_work_order_material_plan(work_order: str) -> dict[str, object]:
    """Compare a work order's planned material with its standard forecast."""
    return analysis.summarize_work_order_material_plan(work_order, config=DEFAULT_DATA_CONFIG)


@mcp.tool(name="summarize_equipment_work_order_materials", description="List work orders in a Jalali date range for an equipment, including planned, standard forecast and actual warehouse issued quantities by part and unit. Returns are not subtracted.")
def summarize_equipment_work_order_materials(equipment: str, start_date: str, end_date: str) -> dict[str, object]:
    """Report equipment work orders and planned/standard/issued material quantities."""
    return analysis.summarize_work_order_materials_by_equipment(equipment, start_date, end_date, config=DEFAULT_DATA_CONFIG)


@mcp.tool(
    name="top_forecast_materials_by_equipment",
    description=(
        "Return the top N parts by summed StandardForecastQty for work orders belonging to an equipment family "
        "whose Jalali report dates fall in the inclusive YYYY/MM/DD range. Equipment accepts exact serial number or TagNo. "
        "Quantities are grouped by part and UnitID; different units are kept separate. Missing forecast rows are reported. "
        "This ranks plan forecasts, not actual issues or consumption."
    ),
)
def top_forecast_materials_by_equipment(
    equipment: str,
    start_date: str,
    end_date: str,
    limit: int = 10,
) -> dict[str, object]:
    """Rank forecast quantities of planned materials for an equipment family and inclusive Jalali date range."""
    return analysis.top_forecast_materials_by_equipment(
        equipment, start_date, end_date, limit, config=DEFAULT_DATA_CONFIG
    )


@mcp.tool(
    name="top_forecast_materials_by_area",
    description=(
        "Return the top N materials by summed StandardForecastQty for a named factory area and inclusive Jalali date range. "
        "Uses work-order report date and area-to-asset links, including asset descendants. "
        "Quantities are grouped by part and UnitID; this is planned forecast, not actual consumption."
    ),
)
def top_forecast_materials_by_area(
    area_name: str,
    start_date: str,
    end_date: str,
    limit: int = 5,
) -> dict[str, object]:
    """Rank planned forecast materials for a factory area and inclusive Jalali date range."""
    return analysis.top_forecast_materials_by_area(
        area_name, start_date, end_date, limit, config=DEFAULT_DATA_CONFIG
    )


@mcp.tool(name="top_issued_materials_by_area", description="Rank materials by actual IssuedQty delivered for work orders in an area and Jalali date range; returns are not subtracted and units remain separate.")
def top_issued_materials_by_area(area_name: str, start_date: str, end_date: str, limit: int = 5) -> dict[str, object]:
    """Rank actual issued materials for an area."""
    return analysis.top_issued_materials_by_area(area_name, start_date, end_date, limit, config=DEFAULT_DATA_CONFIG)


@mcp.tool(name="compare_area_forecast_and_issued_materials", description="Compare top planned StandardForecastQty parts with top warehouse IssuedQty parts in an area and Jalali date range; units stay separate and returns are not subtracted.")
def compare_area_forecast_and_issued_materials(area_name: str, start_date: str, end_date: str, limit: int = 5) -> dict[str, object]:
    """Compare forecast and warehouse issues for an area."""
    return analysis.compare_forecast_and_issued_materials_by_area(area_name, start_date, end_date, limit, config=DEFAULT_DATA_CONFIG)


@mcp.tool(name="top_factory_materials_by_area", description="Find the top materials factory-wide by actual issued quantity in a Jalali date range and break each material down by factory area. Units are kept separate.")
def top_factory_materials_by_area(start_date: str, end_date: str, limit: int = 10) -> dict[str, object]:
    """Rank factory-wide issued materials and report area breakdown."""
    return analysis.top_materials_by_area_for_factory(start_date, end_date, limit, config=DEFAULT_DATA_CONFIG)


@mcp.tool(name="summarize_consumption", description="Return issue/consumption report data at factory, area, equipment or work-order scope for an inclusive Jalali date range. Forecast and plan quantities remain separately labeled; issued quantities use IssuedQty without subtracting returns.")
def summarize_consumption(scope: str, start_date: str, end_date: str, area_name: str | None = None, equipment: str | None = None, work_order: str | None = None, limit: int = 10) -> dict[str, object]:
    """Select consumption report scope and return its planned/forecast/issued data."""
    return analysis.summarize_consumption_scope(scope, start_date, end_date, area_name=area_name, equipment=equipment, work_order=work_order, limit=limit, config=DEFAULT_DATA_CONFIG)


@mcp.tool(name="list_work_orders", description="List exact work-order numbers in an inclusive Jalali report-date range. Can be used to select an order before requesting its material report.")
def list_work_orders(start_date: str, end_date: str, equipment: str | None = None) -> list[dict[str, str]]:
    """List reportable work orders, optionally scoped to equipment family."""
    if equipment:
        return analysis.list_work_orders_for_equipment(equipment, start_date, end_date, config=DEFAULT_DATA_CONFIG)
    return analysis.list_work_orders(DEFAULT_DATA_CONFIG, start_date, end_date)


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
