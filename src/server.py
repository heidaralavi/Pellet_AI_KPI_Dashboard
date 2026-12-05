"""Read-only MCP tools for PelletPulse factory data.

All MCP tools for this project are registered in this single server module.
"""

from __future__ import annotations

import os
from pathlib import Path

import pandas as pd
from fastmcp import FastMCP

from pelletpulse_excel import read_excel

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
DEFAULT_LOCATIONS_FILE = DATA_DIR / "AI_18_Locations.xlsx"
LOCATIONS_FILE = Path(os.environ.get("PELLETPULSE_LOCATIONS_FILE", DEFAULT_LOCATIONS_FILE)).resolve()
ASSETS_FILE = Path(os.environ.get("PELLETPULSE_ASSETS_FILE", DATA_DIR / "AI_02_Assets.xlsx")).resolve()
WORK_ORDERS_FILE = Path(os.environ.get("PELLETPULSE_WORK_ORDERS_FILE", DATA_DIR / "AI_08_WorkOrders.xlsx")).resolve()
ASSET_COMPONENTS_FILE = Path(os.environ.get("PELLETPULSE_ASSET_COMPONENTS_FILE", DATA_DIR / "AI_32_AssetComponent.xlsx")).resolve()
CALENDAR_FILE = Path(os.environ.get("PELLETPULSE_CALENDAR_FILE", DATA_DIR / "AI_01_Calendar.xlsx")).resolve()
WORK_ORDER_STATUSES_FILE = Path(
    os.environ.get("PELLETPULSE_WORK_ORDER_STATUSES_FILE", DATA_DIR / "AI_04_WorkOrderStatuses.xlsx")
).resolve()
WORK_ORDER_TYPES_FILE = Path(
    os.environ.get("PELLETPULSE_WORK_ORDER_TYPES_FILE", DATA_DIR / "AI_03_WorkOrderTypes.xlsx")
).resolve()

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


def _require_columns(frame: pd.DataFrame, required: set[str], source: Path) -> None:
    missing = sorted(required - set(frame.columns))
    if missing:
        raise ValueError(f"{source.name} is missing required columns: {', '.join(missing)}")


def _clean(value: object) -> str:
    if pd.isna(value):
        return ""
    return str(value).strip()


def _ascii_digits(value: str) -> str:
    return value.translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789")).translate(
        str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")
    )


def _jalali_date(value: object) -> str:
    return _ascii_digits(_clean(value)).replace("-", "/")


def _month_number(value: str, name: str) -> int:
    digits = _ascii_digits(str(value).strip())
    if not digits.isdigit() or not 1 <= int(digits) <= 12:
        raise ValueError(f"{name} must be a Jalali month from 01 to 12")
    return int(digits)


def _load_jalali_date_range(calendar: pd.DataFrame, year: int, start_month: str, end_month: str) -> tuple[set[str], str, str]:
    first_month = _month_number(start_month, "start_month")
    last_month = _month_number(end_month, "end_month")
    if first_month > last_month:
        raise ValueError("start_month must be less than or equal to end_month")

    jalali_dates = calendar["JalaliDate"].map(_jalali_date)
    parsed_dates = jalali_dates.str.extract(r"^(\d{4})/(\d{2})/(\d{2})$")
    month_numbers = pd.to_numeric(parsed_dates[1], errors="coerce")
    in_range = parsed_dates[0].eq(str(year)) & month_numbers.between(first_month, last_month)
    selected_dates = set(jalali_dates[in_range])
    if not selected_dates:
        raise ValueError(f"Calendar has no dates for Jalali range {year}/{first_month:02d} through {year}/{last_month:02d}")
    available_months = set(month_numbers[in_range].dropna().astype(int).tolist())
    missing = sorted(set(range(first_month, last_month + 1)) - available_months)
    if missing:
        raise ValueError(f"Calendar is missing Jalali months: {', '.join(f'{year}/{month:02d}' for month in missing)}")
    return selected_dates, min(selected_dates), max(selected_dates)


def _resolve_asset_family_codes(assets: pd.DataFrame, equipment: str) -> tuple[pd.Series, set[str]]:
    """Resolve an exact equipment identifier to its root asset and descendants."""
    lookup = equipment.strip().casefold()
    serial_matches = assets[assets["سریال نامبر"].map(_clean).str.casefold().eq(lookup)]
    matches = serial_matches if not serial_matches.empty else assets[assets["TagNo"].map(_clean).str.casefold().eq(lookup)]
    if matches.empty:
        raise ValueError(f"Equipment not found by exact TagNo or serial number: {equipment}")

    parent_by_code = {_clean(row["کد دستگاه"]): _clean(row["دستگاه والد"]) for _, row in assets.iterrows()}
    root_codes: set[str] = set()
    for value in matches["کد دستگاه"]:
        code = _clean(value)
        seen: set[str] = set()
        while code and parent_by_code.get(code) and code not in seen:
            seen.add(code)
            code = parent_by_code[code]
        if code:
            root_codes.add(code)
    if len(root_codes) > 1:
        raise ValueError(f"Equipment identifier is ambiguous across asset families: {equipment}")

    family_codes = set(root_codes)
    changed = True
    while changed:
        descendants = {code for code, parent in parent_by_code.items() if parent in family_codes}
        new_codes = descendants - family_codes
        changed = bool(new_codes)
        family_codes.update(new_codes)
    return matches.iloc[0], family_codes


def _mttr_report(
    jalali_year: int,
    start_month: str,
    end_month: str,
    equipment: str | None = None,
    area_name: str | None = None,
    component: str | None = None,
) -> dict[str, object]:
    """Calculate MTTR for an equipment family or area over Jalali months."""
    if (equipment is None) == (area_name is None):
        raise ValueError("Provide exactly one of equipment or area_name")
    if equipment is not None and not equipment.strip():
        raise ValueError("equipment must be non-empty")
    if area_name is not None and not area_name.strip():
        raise ValueError("area_name must be non-empty")
    if component is not None and (not component.strip() or equipment is None):
        raise ValueError("component must be non-empty and requires equipment")
    if not isinstance(jalali_year, int) or isinstance(jalali_year, bool) or not 1 <= jalali_year <= 9999:
        raise ValueError("jalali_year must be an integer from 1 to 9999")

    first_month = _month_number(start_month, "start_month")
    last_month = _month_number(end_month, "end_month")
    if first_month > last_month:
        raise ValueError("start_month must be less than or equal to end_month")

    assets = read_excel(ASSETS_FILE)
    orders = read_excel(WORK_ORDERS_FILE)
    calendar = read_excel(CALENDAR_FILE)
    statuses = read_excel(WORK_ORDER_STATUSES_FILE)
    types = read_excel(WORK_ORDER_TYPES_FILE)
    _require_columns(assets, {"کد دستگاه", "TagNo", "سریال نامبر", "دستگاه والد", "نام دستگاه", "محل استقرار"}, ASSETS_FILE)
    _require_columns(orders, {"WorkOrderID", "WorkOrderNumber", "کد دستگاه", "WorkOrderStatusID", "WorkOrderTypeID", "DowntimeHours", "DowntimeMinutes"}, WORK_ORDERS_FILE)
    _require_columns(calendar, {"JalaliDate", "JalaliMonthName"}, CALENDAR_FILE)
    _require_columns(statuses, {"WorkOrderStatusID", "WorkOrderStatusName"}, WORK_ORDER_STATUSES_FILE)
    _require_columns(types, {"WorkOrderTypeID", "WorkOrderTypeName"}, WORK_ORDER_TYPES_FILE)

    date_column = "ActualStartDate" if "ActualStartDate" in orders.columns else "ActualStar"
    if date_column not in orders.columns:
        raise ValueError(f"{WORK_ORDERS_FILE.name} must contain ActualStartDate (actual work start date)")

    area_locations: list[dict[str, str]] = []
    selected_asset: pd.Series | None = None
    if equipment is not None:
        selected_asset, family_codes = _resolve_asset_family_codes(assets, equipment)
        scope = "equipment_family"
    else:
        locations = read_excel(LOCATIONS_FILE)
        area_locations, direct_codes = _resolve_area_codes(area_name or "", locations, assets)
        parent_by_code = {_clean(row["کد دستگاه"]): _clean(row["دستگاه والد"]) for _, row in assets.iterrows()}
        family_codes = set(direct_codes)
        changed = True
        while changed:
            descendants = {code for code, parent in parent_by_code.items() if parent in family_codes}
            new_codes = descendants - family_codes
            changed = bool(new_codes)
            family_codes.update(new_codes)
        if not family_codes:
            raise ValueError(f"No assets are linked to factory area: {area_name}")
        scope = "area"

    if component is not None:
        component_asset, _component_codes = _resolve_asset_family_codes(assets, component)
        component_code = _clean(component_asset["کد دستگاه"])
        if component_code not in family_codes or component_code == _clean(selected_asset["کد دستگاه"]):
            raise ValueError(f"Component is not a descendant of equipment: {component}")
        family_codes = {component_code}
        scope = "component"

    date_set, range_start, range_end = _load_jalali_date_range(calendar, jalali_year, start_month, end_month)
    calendar_dates = calendar[["JalaliDate", "JalaliMonthName"]].copy()
    calendar_dates["_date"] = calendar_dates["JalaliDate"].map(_jalali_date)
    date_to_month = {
        _clean(row["_date"]): (int(_jalali_date(row["_date"])[5:7]), _clean(row["JalaliMonthName"]))
        for _, row in calendar_dates.iterrows()
        if _jalali_date(row["_date"]) in date_set
    }

    selected = orders[
        orders["کد دستگاه"].map(_clean).isin(family_codes)
        & orders[date_column].map(_jalali_date).isin(date_set)
    ].copy()
    if selected["WorkOrderID"].map(_clean).eq("").any():
        raise ValueError("Selected work orders contain blank WorkOrderID values")
    selected = selected.drop_duplicates(subset=["WorkOrderID"], keep="first")
    status_counts = statuses["WorkOrderStatusID"].map(_clean).value_counts()
    type_counts = types["WorkOrderTypeID"].map(_clean).value_counts()
    if (status_counts > 1).any() and selected["WorkOrderStatusID"].map(_clean).isin(status_counts[status_counts > 1].index).any():
        raise ValueError("Selected work orders reference duplicate WorkOrderStatusID values")
    if (type_counts > 1).any() and selected["WorkOrderTypeID"].map(_clean).isin(type_counts[type_counts > 1].index).any():
        raise ValueError("Selected work orders reference duplicate WorkOrderTypeID values")
    status_names = {_clean(row["WorkOrderStatusID"]): _clean(row["WorkOrderStatusName"]) for _, row in statuses.iterrows()}
    type_names = {_clean(row["WorkOrderTypeID"]): _clean(row["WorkOrderTypeName"]) for _, row in types.iterrows()}
    selected["_status"] = selected["WorkOrderStatusID"].map(lambda value: status_names.get(_clean(value), "نامشخص"))
    selected["_type"] = selected["WorkOrderTypeID"].map(lambda value: type_names.get(_clean(value), "نامشخص"))
    selected["_date"] = selected[date_column].map(_jalali_date)
    selected["_month"] = selected["_date"].map(lambda value: date_to_month.get(value, (None, ""))[0])
    completed = {"اتمام یافته", "تایید کار انجام شده"}
    measure_orders = selected[
        selected["_type"].isin({"اصلاحی", "اضطراری"})
        & selected["_status"].isin(completed)
        & (selected["DowntimeHours"].notna() | selected["DowntimeMinutes"].notna())
    ].copy()
    measure_orders["_complete_downtime"] = measure_orders["DowntimeHours"].notna() & measure_orders["DowntimeMinutes"].notna()
    valid = measure_orders[measure_orders["_complete_downtime"]].copy()
    valid["_downtime_hours"] = valid["DowntimeHours"] + valid["DowntimeMinutes"] / 60

    def summarize(group: pd.DataFrame) -> dict[str, object]:
        hours = float(group["_downtime_hours"].sum()) if not group.empty else 0.0
        count = int(group["WorkOrderID"].map(_clean).nunique())
        return {"work_order_count": count, "total_downtime_hours": hours, "mttr_hours": hours / count if count else None}

    def incomplete_count(group: pd.DataFrame) -> int:
        return int((~group["_complete_downtime"]).sum())

    by_work_order_type: list[dict[str, object]] = []
    for work_order_type in ("اصلاحی", "اضطراری"):
        type_all = measure_orders[measure_orders["_type"].eq(work_order_type)]
        type_valid = valid[valid["_type"].eq(work_order_type)]
        by_work_order_type.append({
            "work_order_type": work_order_type,
            **summarize(type_valid),
            "incomplete_downtime_work_order_count": incomplete_count(type_all),
        })

    by_asset: list[dict[str, object]] = []
    asset_rows = assets[assets["کد دستگاه"].map(_clean).isin(family_codes)]
    for _, asset in asset_rows.iterrows():
        code = _clean(asset["کد دستگاه"])
        group_all = measure_orders[measure_orders["کد دستگاه"].map(_clean).eq(code)]
        group_valid = valid[valid["کد دستگاه"].map(_clean).eq(code)]
        by_asset.append({
            "asset_code": code,
            "serial_number": _clean(asset["سریال نامبر"]),
            "tag_number": _clean(asset["TagNo"]),
            "name": _clean(asset["نام دستگاه"]),
            **summarize(group_valid),
            "incomplete_downtime_work_order_count": incomplete_count(group_all),
        })
    by_asset.sort(key=lambda row: (row["serial_number"].casefold(), row["asset_code"]))

    monthly: list[dict[str, object]] = []
    for month in range(first_month, last_month + 1):
        all_month = measure_orders[measure_orders["_month"].eq(month)]
        valid_month = valid[valid["_month"].eq(month)]
        month_name_values = calendar_dates.loc[
            calendar_dates["_date"].map(lambda value: value in date_set and _jalali_date(value)[5:7] == f"{month:02d}"),
            "JalaliMonthName",
        ]
        month_name = _clean(month_name_values.iloc[0]) if not month_name_values.empty else ""
        monthly.append({
            "jalali_month": f"{jalali_year}/{month:02d}",
            "month_name": month_name,
            **summarize(valid_month),
            "incomplete_downtime_work_order_count": incomplete_count(all_month),
        })

    return {
        "scope": scope,
        "equipment": equipment,
        "component": component,
        "area": area_name,
        "matched_locations": area_locations,
        "date_range": {"jalali_start": range_start, "jalali_end": range_end, "basis": date_column},
        "work_order_filters": {"types": ["اصلاحی", "اضطراری"], "completed_statuses": sorted(completed), "has_any_downtime_value": True},
        **summarize(valid),
        "incomplete_downtime_work_order_count": incomplete_count(measure_orders),
        "by_work_order_type": by_work_order_type,
        "excluded_for_missing_both_downtime_values": int((
            selected["_type"].isin({"اصلاحی", "اضطراری"}) & selected["_status"].isin(completed)
        ).sum() - len(measure_orders)),
        "monthly_trend": monthly,
        "by_asset": by_asset,
    }


def _work_order_component_counts(
    equipment: str,
    jalali_year: int,
    start_month: str,
    end_month: str,
    include_zero_count_components: bool = False,
) -> dict[str, object]:
    """Count work orders by component for an equipment family and Jalali report-date range."""
    if not str(equipment).strip():
        raise ValueError("equipment must be a non-empty tag or serial number")
    if not isinstance(jalali_year, int) or isinstance(jalali_year, bool) or not 1 <= jalali_year <= 9999:
        raise ValueError("jalali_year must be an integer from 1 to 9999")
    if not isinstance(include_zero_count_components, bool):
        raise ValueError("include_zero_count_components must be a boolean")

    first_month = _month_number(start_month, "start_month")
    last_month = _month_number(end_month, "end_month")
    if first_month > last_month:
        raise ValueError("start_month must be less than or equal to end_month")

    assets = read_excel(ASSETS_FILE)
    orders = read_excel(WORK_ORDERS_FILE)
    components = read_excel(ASSET_COMPONENTS_FILE)
    calendar = read_excel(CALENDAR_FILE)
    statuses = read_excel(WORK_ORDER_STATUSES_FILE)

    _require_columns(assets, {"کد دستگاه", "TagNo", "سریال نامبر", "دستگاه والد"}, ASSETS_FILE)
    _require_columns(orders, {"WorkOrderID", "WorkOrderNumber", "کد دستگاه", "محل وقوع ( دستگاه )", "تاریخ گزارش", "WorkOrderStatusID"}, WORK_ORDERS_FILE)
    _require_columns(components, {"ID", "کد دستگاه", "بالاسری", "عنوان آیتم", "TagNumber", "ComponentCode"}, ASSET_COMPONENTS_FILE)
    _require_columns(calendar, {"JalaliDate", "GregorianDate"}, CALENDAR_FILE)
    _require_columns(statuses, {"WorkOrderStatusID", "WorkOrderStatusName"}, WORK_ORDER_STATUSES_FILE)

    lookup = str(equipment).strip().casefold()
    serial_matches = assets[assets["سریال نامبر"].map(_clean).str.casefold().eq(lookup)]
    matches = serial_matches if not serial_matches.empty else assets[assets["TagNo"].map(_clean).str.casefold().eq(lookup)]
    if matches.empty:
        raise ValueError(f"Equipment not found by exact TagNo or serial number: {equipment}")

    parent_by_code = {_clean(row["کد دستگاه"]): _clean(row["دستگاه والد"]) for _, row in assets.iterrows()}
    # Resolve matching rows to their top-level asset so a shared TagNo for components
    # identifies the entire equipment family rather than unrelated same-tag records.
    root_codes: set[str] = set()
    for value in matches["کد دستگاه"]:
        code = _clean(value)
        seen: set[str] = set()
        while code and parent_by_code.get(code) and code not in seen:
            seen.add(code)
            code = parent_by_code[code]
        if code:
            root_codes.add(code)
    if len(root_codes) > 1:
        raise ValueError(f"Equipment identifier is ambiguous across asset families: {equipment}")

    # Include all asset descendants, not similarly named or unrelated equipment.
    family_codes = set(root_codes)
    changed = True
    while changed:
        descendants = {code for code, parent in parent_by_code.items() if parent in family_codes}
        new_codes = descendants - family_codes
        changed = bool(new_codes)
        family_codes.update(new_codes)
    missing_parent_codes = {parent for parent in parent_by_code.values() if parent and parent not in parent_by_code}
    if any(parent_by_code.get(code, "") in missing_parent_codes for code in family_codes):
        raise ValueError("Equipment family has an unresolved parent asset reference")

    range_jalali_dates, range_start, range_end = _load_jalali_date_range(
        calendar, jalali_year, start_month, end_month
    )
    order_dates = orders["تاریخ گزارش"].map(_jalali_date)
    date_mask = order_dates.isin(range_jalali_dates)
    family_mask = orders["کد دستگاه"].map(_clean).isin(family_codes)
    selected = orders.loc[date_mask & family_mask].copy()
    duplicate_work_order_ids = selected["WorkOrderID"].map(_clean).duplicated(keep="first")
    duplicate_work_order_numbers = selected["WorkOrderNumber"].map(_clean).duplicated(keep="first")
    duplicate_work_order_count = int((duplicate_work_order_ids | duplicate_work_order_numbers).sum())
    selected = selected.drop_duplicates(subset=["WorkOrderID"], keep="first")
    missing_work_order_id = selected["WorkOrderID"].map(_clean).eq("")
    if missing_work_order_id.any():
        raise ValueError("Selected work orders contain blank WorkOrderID values")

    family_components = components[components["کد دستگاه"].map(_clean).isin(family_codes)]
    component_id_counts = family_components["ID"].map(_clean).value_counts()
    duplicate_component_ids = set(component_id_counts[component_id_counts > 1].index)
    component_by_id = {
        _clean(row["ID"]): row
        for _, row in components.iterrows()
        if _clean(row["ID"])
        and _clean(row["کد دستگاه"]) in family_codes
        and _clean(row["ID"]) not in duplicate_component_ids
    }
    status_names = {
        _clean(row["WorkOrderStatusID"]): _clean(row["WorkOrderStatusName"])
        for _, row in statuses.iterrows()
        if _clean(row["WorkOrderStatusID"])
    }
    counts: dict[str, int] = {}
    unmatched: list[dict[str, str]] = []
    status_unmatched: list[dict[str, str]] = []
    component_ids_any_family = set(components["ID"].map(_clean))
    for _, order in selected.iterrows():
        status_id = _clean(order["WorkOrderStatusID"])
        if status_id and status_id not in status_names:
            status_unmatched.append({"work_order_number": _clean(order["WorkOrderNumber"]), "reference": status_id})
        component_id = _clean(order["محل وقوع ( دستگاه )"])
        if component_id in duplicate_component_ids:
            unmatched.append({"work_order_number": _clean(order["WorkOrderNumber"]), "reference": component_id, "reason": "ambiguous_component_id"})
            continue
        if not component_id:
            unmatched.append({"work_order_number": _clean(order["WorkOrderNumber"]), "reference": "", "reason": "blank_component_reference"})
            continue
        component = component_by_id.get(component_id)
        if component is None:
            reason = "component_belongs_to_other_equipment_family" if component_id in component_ids_any_family else "component_not_found_in_component_table"
            unmatched.append({"work_order_number": _clean(order["WorkOrderNumber"]), "reference": component_id, "reason": reason})
            continue
        counts[component_id] = counts.get(component_id, 0) + 1

    # Include zero-count components too and retain hierarchy/context identifiers.
    result_components = [
        {
            "component_id": component_id,
            "name": _clean(component["عنوان آیتم"]),
            "tag_number": _clean(component["TagNumber"]),
            "component_code": _clean(component["ComponentCode"]),
            "parent_component_id": _clean(component["بالاسری"]),
            "work_order_count": counts.get(component_id, 0),
        }
        for component_id, component in component_by_id.items()
        if include_zero_count_components or counts.get(component_id, 0) > 0
    ]
    result_components.sort(key=lambda row: (row["name"].casefold(), row["tag_number"].casefold(), row["component_id"]))

    selected_asset = matches.iloc[0]
    return {
        "equipment": {
            "query": str(equipment).strip(),
            "tag_number": _clean(selected_asset["TagNo"]),
            "serial_number": _clean(selected_asset["سریال نامبر"]),
            "name": _clean(selected_asset.get("نام دستگاه", "")),
            "asset_code": _clean(selected_asset["کد دستگاه"]),
            "family_asset_count": len(family_codes),
        },
        "date_range": {"jalali_start": range_start, "jalali_end": range_end, "basis": "تاریخ گزارش"},
        "work_order_count": len(selected),
        "duplicate_work_order_records_ignored": duplicate_work_order_count,
        "component_breakdown_scope": "all_components" if include_zero_count_components else "components_with_work_orders",
        "component_breakdown_work_order_total": sum(item["work_order_count"] for item in result_components),
        "components_omitted_zero_count": len(component_by_id) - len(result_components),
        "status_counts": _status_counts(selected, status_names),
        "unmatched_status_references": status_unmatched,
        "unmatched_status_reference_count": len(status_unmatched),
        "components": result_components,
        "unmatched_component_references": unmatched,
        "unmatched_component_reference_count": len(unmatched),
    }


def _status_counts(orders: pd.DataFrame, names: dict[str, str]) -> list[dict[str, object]]:
    counts: dict[str, int] = {}
    for status_id in orders["WorkOrderStatusID"].map(_clean):
        name = names.get(status_id, "نامشخص") if status_id else "خالی"
        counts[name] = counts.get(name, 0) + 1
    return [{"status": status, "count": count} for status, count in sorted(counts.items())]


def _resolve_area_codes(area_name: str, locations: pd.DataFrame, assets: pd.DataFrame) -> tuple[list[dict[str, str]], set[str]]:
    _require_columns(locations, {"محل استقرار", "LocationName"}, LOCATIONS_FILE)
    _require_columns(assets, {"کد دستگاه", "محل استقرار"}, ASSETS_FILE)
    normalized_area = area_name.strip().casefold()
    if not normalized_area:
        raise ValueError("area_name must be non-empty")

    area_rows = locations[locations["LocationName"].map(_clean).str.casefold().eq(normalized_area)]
    if area_rows.empty:
        raise ValueError(f"Factory area not found: {area_name}")

    matches: list[dict[str, str]] = []
    asset_codes: set[str] = set()
    for _, row in area_rows.iterrows():
        location_id = _clean(row["محل استقرار"])
        area_assets = assets[assets["محل استقرار"].map(_clean).eq(location_id)]
        codes = {_clean(code) for code in area_assets["کد دستگاه"] if _clean(code)}
        asset_codes.update(codes)
        matches.append({"location_id": location_id, "area_name": _clean(row["LocationName"]), "asset_count": str(len(codes))})
    return matches, asset_codes


def _work_order_area_type_summary(
    area_name: str,
    jalali_year: int,
    start_month: str,
    end_month: str,
    work_order_type: str | None = None,
) -> dict[str, object]:
    if not isinstance(jalali_year, int) or isinstance(jalali_year, bool) or not 1 <= jalali_year <= 9999:
        raise ValueError("jalali_year must be an integer from 1 to 9999")
    if work_order_type is not None and not work_order_type.strip():
        raise ValueError("work_order_type must be a non-empty name when provided")
    assets = read_excel(ASSETS_FILE)
    locations = read_excel(LOCATIONS_FILE)
    orders = read_excel(WORK_ORDERS_FILE)
    calendar = read_excel(CALENDAR_FILE)
    statuses = read_excel(WORK_ORDER_STATUSES_FILE)
    types = read_excel(WORK_ORDER_TYPES_FILE)

    _require_columns(orders, {"WorkOrderID", "WorkOrderNumber", "کد دستگاه", "تاریخ گزارش", "WorkOrderStatusID", "WorkOrderTypeID"}, WORK_ORDERS_FILE)
    _require_columns(calendar, {"JalaliDate", "GregorianDate"}, CALENDAR_FILE)
    _require_columns(statuses, {"WorkOrderStatusID", "WorkOrderStatusName"}, WORK_ORDER_STATUSES_FILE)
    _require_columns(types, {"WorkOrderTypeID", "WorkOrderTypeName"}, WORK_ORDER_TYPES_FILE)
    area_matches, area_asset_codes = _resolve_area_codes(area_name, locations, assets)
    if not area_asset_codes:
        raise ValueError(f"No assets are linked to factory area: {area_name}")
    date_set, range_start, range_end = _load_jalali_date_range(calendar, jalali_year, start_month, end_month)

    duplicate_type_ids = set(types["WorkOrderTypeID"].map(_clean).value_counts().pipe(lambda counts: counts[counts > 1]).index)
    type_names: dict[str, str] = {}
    type_ids_by_name: dict[str, set[str]] = {}
    for _, row in types.iterrows():
        type_id, type_label = _clean(row["WorkOrderTypeID"]), _clean(row["WorkOrderTypeName"])
        if type_id:
            type_names[type_id] = type_label
            type_ids_by_name.setdefault(type_label.casefold(), set()).add(type_id)
    duplicate_type_names = {name: ids for name, ids in type_ids_by_name.items() if len(ids) > 1}
    if work_order_type:
        wanted = work_order_type.strip().casefold()
        matching_type_ids = type_ids_by_name.get(wanted, set())
        if not matching_type_ids:
            raise ValueError(f"Work-order type not found: {work_order_type}")
        if wanted in duplicate_type_names:
            raise ValueError(f"Work-order type name is ambiguous: {work_order_type}")

    order_dates = orders["تاریخ گزارش"].map(_jalali_date)
    area_mask = orders["کد دستگاه"].map(_clean).isin(area_asset_codes)
    date_mask = order_dates.isin(date_set)
    type_mask = (
        orders["WorkOrderTypeID"].map(_clean).isin(matching_type_ids)
        if work_order_type
        else pd.Series(True, index=orders.index)
    )
    selected = orders.loc[area_mask & date_mask & type_mask].copy()
    if selected["WorkOrderTypeID"].map(_clean).isin(duplicate_type_ids).any():
        raise ValueError("Selected work orders reference duplicate WorkOrderTypeID values")
    if selected["WorkOrderID"].map(_clean).eq("").any():
        raise ValueError("Selected work orders contain blank WorkOrderID values")
    selected = selected.drop_duplicates(subset=["WorkOrderID"], keep="first")

    status_id_counts = statuses["WorkOrderStatusID"].map(_clean).value_counts()
    duplicate_status_ids = set(status_id_counts[status_id_counts > 1].index)
    selected_status_ids = set(selected["WorkOrderStatusID"].map(_clean))
    if selected_status_ids & duplicate_status_ids:
        raise ValueError("Selected work orders reference duplicate WorkOrderStatusID values")
    status_names = {_clean(row["WorkOrderStatusID"]): _clean(row["WorkOrderStatusName"]) for _, row in statuses.iterrows() if _clean(row["WorkOrderStatusID"])}
    type_counts: dict[str, int] = {}
    status_counts: dict[tuple[str, str], int] = {}
    unmatched_status: list[dict[str, str]] = []
    for _, row in selected.iterrows():
        type_name = type_names.get(_clean(row["WorkOrderTypeID"]), "نامشخص")
        status_id = _clean(row["WorkOrderStatusID"])
        status_name = status_names.get(status_id, "نامشخص") if status_id else "خالی"
        if status_id and status_id not in status_names:
            unmatched_status.append({"work_order_number": _clean(row["WorkOrderNumber"]), "reference": status_id})
        if work_order_type:
            type_counts[type_name] = type_counts.get(type_name, 0) + 1
        key = (type_name, status_name)
        status_counts[key] = status_counts.get(key, 0) + 1

    by_type = []
    for type_name in sorted(type_counts):
        by_type.append({
            "work_order_type": type_name,
            "count": type_counts[type_name],
            "statuses": [
                {"status": status, "count": count}
                for (name, status), count in sorted(status_counts.items())
                if name == type_name
            ],
        })
    return {
        "area": area_name,
        "matched_locations": area_matches,
        "date_range": {"jalali_start": range_start, "jalali_end": range_end, "basis": "تاریخ گزارش"},
        "type_filter": work_order_type,
        "work_order_count": len(selected),
        "work_order_types": by_type,
        "status_counts": _status_counts(selected, status_names),
        "unmatched_status_references": unmatched_status,
        "unmatched_status_reference_count": len(unmatched_status),
    }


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
    return _mttr_report(jalali_year, start_month, end_month, equipment, area_name, component)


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
    return _work_order_area_type_summary(area_name, jalali_year, start_month, end_month, work_order_type)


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
    return _work_order_component_counts(
        equipment,
        jalali_year,
        start_month,
        end_month,
        include_zero_count_components=include_zero_count_components,
    )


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
