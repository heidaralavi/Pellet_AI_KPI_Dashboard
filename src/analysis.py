"""Protocol-independent read-only analytics services for PelletPulse."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import re

from data_config import DEFAULT_DATA_CONFIG as _DEFAULT_DATA_CONFIG, DataConfig
from pelletpulse_excel import read_excel



def clean(value: object) -> str:
    """Normalize a scalar workbook value into display-safe text."""
    if pd.isna(value):
        return ""
    return str(value).strip()


def jalali_date(value: object) -> str:
    """Normalize a Jalali date string and Persian/Arabic digits."""
    return _jalali_date(value)


def require_columns(frame: pd.DataFrame, required: set[str], source: Path) -> None:
    """Validate required workbook columns and raise a domain ValueError."""
    _require_columns(frame, required, source)


def _config(config: DataConfig | None) -> DataConfig:
    return config or _DEFAULT_DATA_CONFIG


def list_factory_areas(config: DataConfig | None = None) -> list[str]:
    """Return LocationName values in source order, preserving duplicates."""
    settings = _config(config)
    source = settings.locations_file
    if not source.is_file():
        raise FileNotFoundError(f"Locations workbook not found: {source}")
    locations = read_excel(source)
    if "LocationName" not in locations.columns:
        raise ValueError("Locations workbook must contain a 'LocationName' column")
    return [
        name
        for value in locations["LocationName"].tolist()
        if (name := _clean(value))
    ]


def list_jalali_years(config: DataConfig | None = None) -> list[int]:
    """Return distinct valid Jalali years in the project calendar."""
    settings = _config(config)
    calendar = read_excel(settings.calendar_file)
    _require_columns(calendar, {"JalaliDate"}, settings.calendar_file)
    years = sorted({
        int(match.group(1))
        for value in calendar["JalaliDate"]
        if (match := re.match(r"^(\d{4})/", _jalali_date(value)))
    })
    if not years:
        raise ValueError("Calendar workbook has no valid Jalali dates")
    return years


def list_equipment(config: DataConfig | None = None) -> list[dict[str, str]]:
    """Return equipment selectors enriched with their resolved area labels."""
    settings = _config(config)
    assets = read_excel(settings.assets_file)
    _require_columns(assets, {"کد دستگاه", "TagNo", "سریال نامبر", "نام دستگاه", "محل استقرار"}, settings.assets_file)
    locations = read_excel(settings.locations_file)
    _require_columns(locations, {"محل استقرار", "LocationName"}, settings.locations_file)
    location_names = {
        _clean(row["محل استقرار"]): _clean(row["LocationName"])
        for _, row in locations.iterrows()
    }
    return [
        {
            "serial_number": serial,
            "tag_number": _clean(row["TagNo"]),
            "name": _clean(row["نام دستگاه"]),
            "area_name": location_names.get(_clean(row["محل استقرار"]), "نامشخص"),
        }
        for _, row in assets.iterrows()
        if (serial := _clean(row["سریال نامبر"]))
    ]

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


def calculate_mttr(
    jalali_year: int,
    start_month: str,
    end_month: str,
    equipment: str | None = None,
    area_name: str | None = None,
    component: str | None = None,
    *,
    config: DataConfig | None = None,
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

    settings = _config(config)
    first_month = _month_number(start_month, "start_month")
    last_month = _month_number(end_month, "end_month")
    if first_month > last_month:
        raise ValueError("start_month must be less than or equal to end_month")

    assets = read_excel(settings.assets_file)
    orders = read_excel(settings.work_orders_file)
    calendar = read_excel(settings.calendar_file)
    statuses = read_excel(settings.work_order_statuses_file)
    types = read_excel(settings.work_order_types_file)
    _require_columns(assets, {"کد دستگاه", "TagNo", "سریال نامبر", "دستگاه والد", "نام دستگاه", "محل استقرار"}, settings.assets_file)
    _require_columns(orders, {"WorkOrderID", "WorkOrderNumber", "کد دستگاه", "WorkOrderStatusID", "WorkOrderTypeID", "DowntimeHours", "DowntimeMinutes"}, settings.work_orders_file)
    _require_columns(calendar, {"JalaliDate", "JalaliMonthName"}, settings.calendar_file)
    _require_columns(statuses, {"WorkOrderStatusID", "WorkOrderStatusName"}, settings.work_order_statuses_file)
    _require_columns(types, {"WorkOrderTypeID", "WorkOrderTypeName"}, settings.work_order_types_file)

    date_column = "ActualStartDate" if "ActualStartDate" in orders.columns else "ActualStar"
    if date_column not in orders.columns:
        raise ValueError(f"{settings.work_orders_file.name} must contain ActualStartDate (actual work start date)")

    area_locations: list[dict[str, str]] = []
    selected_asset: pd.Series | None = None
    if equipment is not None:
        selected_asset, family_codes = _resolve_asset_family_codes(assets, equipment)
        scope = "equipment_family"
    else:
        locations = read_excel(settings.locations_file)
        area_locations, direct_codes = _resolve_area_codes(area_name or "", locations, assets, settings)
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


def count_work_orders_by_component(
    equipment: str,
    jalali_year: int,
    start_month: str,
    end_month: str,
    include_zero_count_components: bool = False,
    *,
    config: DataConfig | None = None,
) -> dict[str, object]:
    """Count work orders by component for an equipment family and Jalali report-date range."""
    if not str(equipment).strip():
        raise ValueError("equipment must be a non-empty tag or serial number")
    if not isinstance(jalali_year, int) or isinstance(jalali_year, bool) or not 1 <= jalali_year <= 9999:
        raise ValueError("jalali_year must be an integer from 1 to 9999")
    if not isinstance(include_zero_count_components, bool):
        raise ValueError("include_zero_count_components must be a boolean")

    settings = _config(config)
    first_month = _month_number(start_month, "start_month")
    last_month = _month_number(end_month, "end_month")
    if first_month > last_month:
        raise ValueError("start_month must be less than or equal to end_month")

    assets = read_excel(settings.assets_file)
    orders = read_excel(settings.work_orders_file)
    components = read_excel(settings.asset_components_file)
    calendar = read_excel(settings.calendar_file)
    statuses = read_excel(settings.work_order_statuses_file)
    types = read_excel(settings.work_order_types_file)

    _require_columns(assets, {"کد دستگاه", "TagNo", "سریال نامبر", "دستگاه والد"}, settings.assets_file)
    _require_columns(orders, {"WorkOrderID", "WorkOrderNumber", "کد دستگاه", "محل وقوع ( دستگاه )", "تاریخ گزارش", "WorkOrderStatusID"}, settings.work_orders_file)
    _require_columns(components, {"ID", "کد دستگاه", "بالاسری", "عنوان آیتم", "TagNumber", "ComponentCode"}, settings.asset_components_file)
    _require_columns(calendar, {"JalaliDate", "GregorianDate"}, settings.calendar_file)
    _require_columns(statuses, {"WorkOrderStatusID", "WorkOrderStatusName"}, settings.work_order_statuses_file)
    _require_columns(types, {"WorkOrderTypeID", "WorkOrderTypeName"}, settings.work_order_types_file)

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
    type_names = {
        _clean(row["WorkOrderTypeID"]): _clean(row["WorkOrderTypeName"])
        for _, row in types.iterrows()
        if _clean(row["WorkOrderTypeID"])
    }
    counts: dict[str, int] = {}
    orders_by_component: dict[str, list[dict[str, str]]] = {}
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
        orders_by_component.setdefault(component_id, []).append({
            "work_order_id": _clean(order["WorkOrderID"]),
            "work_order_number": _clean(order["WorkOrderNumber"]),
            "report_date": str(_jalali_date(order["تاریخ گزارش"])),
            "status": status_names.get(status_id, "نامشخص") if status_id else "خالی",
            "work_order_type": type_names.get(_clean(order["WorkOrderTypeID"]), "نامشخص") if _clean(order["WorkOrderTypeID"]) else "خالی",
        })

    # Include zero-count components too and retain hierarchy/context identifiers.
    result_components = [
        {
            "component_id": component_id,
            "name": _clean(component["عنوان آیتم"]),
            "tag_number": _clean(component["TagNumber"]),
            "component_code": _clean(component["ComponentCode"]),
            "parent_component_id": _clean(component["بالاسری"]),
            "work_order_count": counts.get(component_id, 0),
            "work_orders": orders_by_component.get(component_id, []),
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


def _resolve_area_codes(area_name: str, locations: pd.DataFrame, assets: pd.DataFrame, config: DataConfig) -> tuple[list[dict[str, str]], set[str]]:
    _require_columns(locations, {"محل استقرار", "LocationName"}, config.locations_file)
    _require_columns(assets, {"کد دستگاه", "محل استقرار"}, config.assets_file)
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


def summarize_area_work_orders(
    area_name: str,
    jalali_year: int,
    start_month: str,
    end_month: str,
    work_order_type: str | None = None,
    *,
    config: DataConfig | None = None,
) -> dict[str, object]:
    settings = _config(config)
    if not isinstance(jalali_year, int) or isinstance(jalali_year, bool) or not 1 <= jalali_year <= 9999:
        raise ValueError("jalali_year must be an integer from 1 to 9999")
    if work_order_type is not None and not work_order_type.strip():
        raise ValueError("work_order_type must be a non-empty name when provided")
    assets = read_excel(settings.assets_file)
    locations = read_excel(settings.locations_file)
    orders = read_excel(settings.work_orders_file)
    calendar = read_excel(settings.calendar_file)
    statuses = read_excel(settings.work_order_statuses_file)
    types = read_excel(settings.work_order_types_file)

    _require_columns(orders, {"WorkOrderID", "WorkOrderNumber", "کد دستگاه", "تاریخ گزارش", "WorkOrderStatusID", "WorkOrderTypeID"}, settings.work_orders_file)
    _require_columns(calendar, {"JalaliDate", "GregorianDate"}, settings.calendar_file)
    _require_columns(statuses, {"WorkOrderStatusID", "WorkOrderStatusName"}, settings.work_order_statuses_file)
    _require_columns(types, {"WorkOrderTypeID", "WorkOrderTypeName"}, settings.work_order_types_file)
    area_matches, area_asset_codes = _resolve_area_codes(area_name, locations, assets, settings)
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


def _work_order_material_context(
    config: DataConfig,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Load and validate material-plan tables and build resolved lookup frames."""
    plans = read_excel(config.work_order_material_plan_file)
    orders = read_excel(config.work_orders_file)
    assets = read_excel(config.assets_file)
    parts = read_excel(config.parts_file)
    units = read_excel(config.units_file)
    issues = (
        read_excel(config.material_issues_file)
        if config.material_issues_file.exists()
        else pd.DataFrame(columns=["MaterialIssueLineID", "WorkOrderID", "کد قطعه", "UnitID", "IssuedQty"])
    )
    _require_columns(
        plans,
        {"WorkOrderMaterialPlanID", "WorkOrderID", "کد دستگاه", "کد قطعه", "UnitID", "WorkOrderPartQty", "StandardForecastQty", "تعداد نصبی قطعه"},
        config.work_order_material_plan_file,
    )
    _require_columns(orders, {"WorkOrderID", "WorkOrderNumber", "کد دستگاه"}, config.work_orders_file)
    _require_columns(assets, {"کد دستگاه", "TagNo", "سریال نامبر", "نام دستگاه", "دستگاه والد"}, config.assets_file)
    # AI_06_Parts has duplicate first/second headers; the shared Excel reader
    # preserves their source order and suffixes the second as "کد قطعه__2".
    _require_columns(parts, {"کد قطعه", "کد قطعه__2", "شرح قطعه"}, config.parts_file)
    _require_columns(units, {"UnitID", "UnitName"}, config.units_file)
    if config.material_issues_file.exists():
        _require_columns(issues, {"MaterialIssueLineID", "WorkOrderID", "کد قطعه", "UnitID", "IssuedQty"}, config.material_issues_file)
    for frame, key, source in (
        (plans, "WorkOrderMaterialPlanID", config.work_order_material_plan_file),
        (orders, "WorkOrderID", config.work_orders_file),
        (assets, "کد دستگاه", config.assets_file),
        (parts, "کد قطعه", config.parts_file),
        (units, "UnitID", config.units_file),
    ):
        keys = frame[key].map(_clean)
        if keys.eq("").any() or keys.duplicated().any():
            raise ValueError(f"{source.name} must have non-empty unique {key} values")

    order_by_id = {_clean(row["WorkOrderID"]): row for _, row in orders.iterrows()}
    asset_by_code = {_clean(row["کد دستگاه"]): row for _, row in assets.iterrows()}
    part_by_id = {_clean(row["کد قطعه"]): row for _, row in parts.iterrows()}
    unit_by_id = {_clean(row["UnitID"]): row for _, row in units.iterrows()}
    resolved_rows: list[dict[str, object]] = []
    unmatched_counts: dict[str, int] = {"work_order": 0, "asset": 0, "part": 0, "unit": 0}
    for _, plan in plans.iterrows():
        order_id = _clean(plan["WorkOrderID"])
        asset_code = _clean(plan["کد دستگاه"])
        part_id = _clean(plan["کد قطعه"])
        unit_id = _clean(plan["UnitID"])
        order = order_by_id.get(order_id)
        asset = asset_by_code.get(asset_code)
        part = part_by_id.get(part_id)
        unit = unit_by_id.get(unit_id)
        unmatched_counts["work_order"] += int(order is None)
        unmatched_counts["asset"] += int(asset is None)
        unmatched_counts["part"] += int(part is None)
        unmatched_counts["unit"] += int(bool(unit_id) and unit is None)
        asset_mismatch = order is not None and asset_code != _clean(order["کد دستگاه"])
        resolved_rows.append({
            "plan_id": _clean(plan["WorkOrderMaterialPlanID"]),
            "work_order_id": order_id,
            "work_order_number": _clean(order["WorkOrderNumber"]) if order is not None else "",
            "asset_code": asset_code,
            "equipment_serial_number": _clean(asset["سریال نامبر"]) if asset is not None else "",
            "equipment_tag_number": _clean(asset["TagNo"]) if asset is not None else "",
            "equipment_name": _clean(asset["نام دستگاه"]) if asset is not None else "",
            "part_id": part_id,
            "part_code": _clean(part["کد قطعه__2"]) if part is not None else "",
            "part_description": _clean(part["شرح قطعه"]) if part is not None else "",
            "unit_id": unit_id,
            "unit_name": _clean(unit["UnitName"]) if unit is not None else "",
            "asset_mismatch": bool(asset_mismatch),
            "planned_quantity": _optional_number(plan["WorkOrderPartQty"]),
            "standard_forecast_quantity": _optional_number(plan["StandardForecastQty"]),
            "installed_quantity": _optional_number(plan["تعداد نصبی قطعه"]),
            "standard_unit_price": _optional_number(plan.get("StandardUnitPrice")),
        })
    issue_rows: list[dict[str, object]] = []
    for _, issue in issues.iterrows():
        part_id = _clean(issue["کد قطعه"])
        unit_id = _clean(issue["UnitID"])
        part = part_by_id.get(part_id)
        unit = unit_by_id.get(unit_id)
        issue_rows.append({
            "issue_line_id": _clean(issue["MaterialIssueLineID"]),
            "work_order_id": _clean(issue["WorkOrderID"]),
            "part_id": part_id,
            "part_code": _clean(part["کد قطعه__2"]) if part is not None else "",
            "part_description": _clean(part["شرح قطعه"]) if part is not None else "",
            "unit_id": unit_id,
            "unit_name": _clean(unit["UnitName"]) if unit is not None else "",
            "issued_quantity": _optional_number(issue["IssuedQty"]),
        })
    issue_frame = pd.DataFrame(issue_rows, columns=["issue_line_id", "work_order_id", "part_id", "part_code", "part_description", "unit_id", "unit_name", "issued_quantity"])
    if not issue_frame.empty:
        for key in ("work_order_id", "part_id", "unit_id"):
            issue_frame[key] = issue_frame[key].map(_clean)
    return pd.DataFrame(resolved_rows), orders, assets, plans, pd.DataFrame([unmatched_counts]), issue_frame


def _optional_number(value: object) -> float | None:
    """Preserve missing numbers as None and numeric zero as 0.0."""
    if value is None or (isinstance(value, str) and not value.strip()) or pd.isna(value):
        return None
    try:
        return float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Expected numeric material-plan quantity, got {value!r}") from exc


def _material_totals(rows: pd.DataFrame) -> dict[str, object]:
    """Summarize plan, standard, and installed amounts without conflating blanks."""
    def total(column: str) -> float | None:
        values = [value for value in rows[column].tolist() if pd.notna(value)]
        return float(sum(values)) if values else None

    planned = total("planned_quantity")
    standard = total("standard_forecast_quantity")
    installed = total("installed_quantity")
    return {
        "planned_quantity": planned,
        "standard_forecast_quantity": standard,
        "installed_quantity": installed,
        "planned_minus_standard_quantity": planned - standard if planned is not None and standard is not None else None,
        "standard_forecast_missing_count": int(rows["standard_forecast_quantity"].isna().sum()),
    }


def summarize_work_order_material_plan(
    work_order: str,
    *,
    config: DataConfig | None = None,
) -> dict[str, object]:
    """List planned parts and compare required quantity with standard forecast for one work order."""
    if not str(work_order).strip():
        raise ValueError("work_order must be a non-empty work-order number or ID")
    settings = _config(config)
    resolved, orders, _assets, _plans, _, issue_rows = _work_order_material_context(settings)
    query = str(work_order).strip().casefold()
    order_matches = orders[
        orders["WorkOrderNumber"].map(_clean).str.casefold().eq(query)
        | orders["WorkOrderID"].map(_clean).str.casefold().eq(query)
    ]
    if order_matches.empty:
        raise ValueError(f"Work order not found by exact number or ID: {work_order}")
    if order_matches["WorkOrderID"].map(_clean).nunique() != 1:
        raise ValueError(f"Work-order number or ID is ambiguous: {work_order}")
    order = order_matches.iloc[0]
    selected_all = resolved[resolved["work_order_id"].eq(_clean(order["WorkOrderID"]))]
    selected = selected_all[~selected_all["asset_mismatch"]].copy()
    details = selected.drop(columns=["asset_mismatch"]).where(pd.notna(selected), None).to_dict(orient="records")
    for detail in details:
        detail["planned_minus_standard_quantity"] = (
            detail["planned_quantity"] - detail["standard_forecast_quantity"]
            if detail["planned_quantity"] is not None and detail["standard_forecast_quantity"] is not None
            else None
        )
    issue_selected = issue_rows
    issue_selected = issue_selected[issue_selected["work_order_id"].eq(_clean(order["WorkOrderID"]))]
    issued = issue_selected.groupby(["part_id", "unit_id"])["issued_quantity"].sum(min_count=1).to_dict()
    for detail in details:
        detail["issued_quantity"] = issued.get((detail["part_id"], detail["unit_id"]))
    return {
        "work_order": {
            "work_order_id": _clean(order["WorkOrderID"]),
            "work_order_number": _clean(order["WorkOrderNumber"]),
            "equipment_asset_code": _clean(order["کد دستگاه"]),
            "equipment_serial_number": _clean(selected.iloc[0]["equipment_serial_number"]) if not selected.empty else "",
        },
        "row_count": len(selected),
        "totals": _material_totals(selected),
        "data_quality": {
            "missing_unit_id_count": int(selected["unit_id"].eq("").sum()),
            "unmatched_unit_reference_count": int((selected["unit_id"].ne("") & selected["unit_name"].eq("")).sum()),
            "unmatched_part_reference_count": int(selected["part_code"].eq("").sum()),
            "asset_work_order_mismatch_count": int(selected_all["asset_mismatch"].sum()),
        },
        "materials": details,
    }


def top_forecast_materials_by_equipment(
    equipment: str,
    start_date: str,
    end_date: str,
    limit: int = 10,
    *,
    config: DataConfig | None = None,
) -> dict[str, object]:
    """Rank planned standard-forecast quantities by part for work orders in an inclusive Jalali date range."""
    if not str(equipment).strip():
        raise ValueError("equipment must be a non-empty TagNo or serial number")
    if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 100:
        raise ValueError("limit must be an integer from 1 to 100")
    start = _jalali_date(start_date)
    end = _jalali_date(end_date)
    date_pattern = re.compile(r"^(\d{4})/(\d{2})/(\d{2})$")
    start_match = date_pattern.fullmatch(start)
    end_match = date_pattern.fullmatch(end)
    if not start_match or not end_match:
        raise ValueError("start_date and end_date must be Jalali dates in YYYY/MM/DD format")
    if start > end:
        raise ValueError("start_date must be less than or equal to end_date")

    settings = _config(config)
    resolved, orders, assets, _plans, unmatched, _issue_rows = _work_order_material_context(settings)
    calendar = read_excel(settings.calendar_file)
    _require_columns(calendar, {"JalaliDate"}, settings.calendar_file)
    calendar_dates = calendar["JalaliDate"].map(_jalali_date)
    valid_dates = set(calendar_dates[calendar_dates.str.fullmatch(date_pattern)])
    if start not in valid_dates or end not in valid_dates:
        raise ValueError("Date range endpoints must exist in the Jalali calendar")
    selected_dates = {value for value in valid_dates if start <= value <= end}
    if not selected_dates:
        raise ValueError("Calendar has no dates in the requested Jalali range")
    asset, family_codes = _resolve_asset_family_codes(assets, equipment)
    order_dates = orders["تاریخ گزارش"].map(_jalali_date)
    order_mask = (
        orders["کد دستگاه"].map(_clean).isin(family_codes)
        & order_dates.isin(selected_dates)
    )
    selected_orders = orders.loc[order_mask].copy()
    if selected_orders["WorkOrderID"].map(_clean).eq("").any():
        raise ValueError("Selected work orders contain blank WorkOrderID values")
    selected_orders = selected_orders.drop_duplicates(subset=["WorkOrderID"], keep="first")
    selected_ids = set(selected_orders["WorkOrderID"].map(_clean))
    selected_plan_rows = resolved[resolved["work_order_id"].isin(selected_ids)].copy()
    selected = selected_plan_rows[selected_plan_rows["standard_forecast_quantity"].notna()].copy()
    grouped: list[dict[str, object]] = []
    for (part_id, unit_id), group in selected.groupby(["part_id", "unit_id"], sort=False, dropna=False):
        first = group.iloc[0]
        planned_total = float(group["planned_quantity"].dropna().sum()) if group["planned_quantity"].notna().any() else None
        standard_total = float(group["standard_forecast_quantity"].sum())
        grouped.append({
            "part_id": part_id,
            "part_code": first["part_code"],
            "part_description": first["part_description"],
            "unit_id": first["unit_id"],
            "unit_name": first["unit_name"],
            "standard_forecast_quantity": standard_total,
            "planned_quantity": planned_total,
            "planned_minus_standard_quantity": planned_total - standard_total if planned_total is not None else None,
            "installed_quantity": float(group["installed_quantity"].dropna().sum()) if group["installed_quantity"].notna().any() else None,
            "plan_row_count": int(len(group)),
            "work_order_count": int(group["work_order_id"].nunique()),
        })
    grouped.sort(key=lambda row: (-float(row["standard_forecast_quantity"]), str(row["part_code"]).casefold(), str(row["part_id"])))
    return {
        "equipment": {
            "query": equipment.strip(),
            "serial_number": _clean(asset["سریال نامبر"]),
            "tag_number": _clean(asset["TagNo"]),
            "name": _clean(asset["نام دستگاه"]),
            "family_asset_count": len(family_codes),
        },
        "date_range": {"jalali_start": min(selected_dates), "jalali_end": max(selected_dates), "basis": "تاریخ گزارش دستورکار"},
        "matched_work_order_count": len(selected_ids),
        "plan_row_count": len(selected_plan_rows),
        "missing_standard_forecast_row_count": int(
            selected_plan_rows["standard_forecast_quantity"].isna().sum()
        ),
        "data_quality": {
            **{key: int(value) for key, value in unmatched.iloc[0].to_dict().items()},
            "missing_unit_id_count": int(selected_plan_rows["unit_id"].eq("").sum()),
            "unmatched_unit_reference_count": int((selected_plan_rows["unit_id"].ne("") & selected_plan_rows["unit_name"].eq("")).sum()),
            "unmatched_part_reference_count": int(selected_plan_rows["part_code"].eq("").sum()),
            "unmatched_work_order_reference_count": int((~selected_plan_rows["work_order_id"].isin(set(orders["WorkOrderID"].map(_clean)))).sum()),
            "unmatched_asset_reference_count": int(selected_plan_rows["equipment_serial_number"].eq("").sum()),
            "asset_work_order_mismatch_count": int(selected_plan_rows["asset_mismatch"].sum()),
        },
        "ranking_basis": "sum(StandardForecastQty) grouped by part across material-plan rows",
        "ranking_unit_note": "Quantities are summed by part ID as stored; verify unit consistency before interpreting cross-part magnitudes.",
        "materials": grouped[:limit],
    }


def top_forecast_materials_by_area(
    area_name: str,
    start_date: str,
    end_date: str,
    limit: int = 5,
    *,
    config: DataConfig | None = None,
) -> dict[str, object]:
    """Rank planned standard-forecast quantities for work orders in a named factory area."""
    if not str(area_name).strip():
        raise ValueError("area_name must be non-empty")
    if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 100:
        raise ValueError("limit must be an integer from 1 to 100")
    start = _jalali_date(start_date)
    end = _jalali_date(end_date)
    date_pattern = re.compile(r"^(\d{4})/(\d{2})/(\d{2})$")
    if not date_pattern.fullmatch(start) or not date_pattern.fullmatch(end):
        raise ValueError("start_date and end_date must be Jalali dates in YYYY/MM/DD format")
    if start > end:
        raise ValueError("start_date must be less than or equal to end_date")

    settings = _config(config)
    resolved, orders, assets, _plans, unmatched, _issue_rows = _work_order_material_context(settings)
    locations = read_excel(settings.locations_file)
    _require_columns(locations, {"محل استقرار", "LocationName"}, settings.locations_file)
    area_rows = locations[locations["LocationName"].map(_clean).str.casefold().eq(area_name.strip().casefold())]
    if area_rows.empty:
        raise ValueError(f"Factory area not found: {area_name}")
    location_ids = set(area_rows["محل استقرار"].map(_clean))
    direct_codes = set(assets.loc[assets["محل استقرار"].map(_clean).isin(location_ids), "کد دستگاه"].map(_clean))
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

    calendar = read_excel(settings.calendar_file)
    _require_columns(calendar, {"JalaliDate"}, settings.calendar_file)
    calendar_dates = calendar["JalaliDate"].map(_jalali_date)
    valid_dates = set(calendar_dates[calendar_dates.str.fullmatch(date_pattern)])
    if start not in valid_dates or end not in valid_dates:
        raise ValueError("Date range endpoints must exist in the Jalali calendar")
    selected_dates = {value for value in valid_dates if start <= value <= end}
    order_dates = orders["تاریخ گزارش"].map(_jalali_date)
    selected_orders = orders.loc[
        orders["کد دستگاه"].map(_clean).isin(family_codes) & order_dates.isin(selected_dates)
    ].copy()
    if selected_orders["WorkOrderID"].map(_clean).eq("").any():
        raise ValueError("Selected work orders contain blank WorkOrderID values")
    selected_orders = selected_orders.drop_duplicates(subset=["WorkOrderID"], keep="first")
    selected_ids = set(selected_orders["WorkOrderID"].map(_clean))
    selected_plan_rows = resolved[resolved["work_order_id"].isin(selected_ids)].copy()
    selected = selected_plan_rows[selected_plan_rows["standard_forecast_quantity"].notna()].copy()

    grouped: list[dict[str, object]] = []
    for (part_id, unit_id), group in selected.groupby(["part_id", "unit_id"], sort=False, dropna=False):
        first = group.iloc[0]
        planned_total = float(group["planned_quantity"].dropna().sum()) if group["planned_quantity"].notna().any() else None
        standard_total = float(group["standard_forecast_quantity"].sum())
        grouped.append({
            "part_id": part_id,
            "part_code": first["part_code"],
            "part_description": first["part_description"],
            "unit_id": unit_id,
            "unit_name": first["unit_name"],
            "standard_forecast_quantity": standard_total,
            "planned_quantity": planned_total,
            "planned_minus_standard_quantity": planned_total - standard_total if planned_total is not None else None,
            "installed_quantity": float(group["installed_quantity"].dropna().sum()) if group["installed_quantity"].notna().any() else None,
            "plan_row_count": int(len(group)),
            "work_order_count": int(group["work_order_id"].nunique()),
        })
    grouped.sort(key=lambda row: (-float(row["standard_forecast_quantity"]), str(row["part_code"]).casefold(), str(row["part_id"])))
    area_locations = [
        {"location_id": _clean(row["محل استقرار"]), "area_name": _clean(row["LocationName"])}
        for _, row in area_rows.iterrows()
    ]
    return {
        "area": area_name,
        "matched_locations": area_locations,
        "date_range": {"jalali_start": min(selected_dates), "jalali_end": max(selected_dates), "basis": "تاریخ گزارش دستورکار"},
        "matched_work_order_count": len(selected_ids),
        "plan_row_count": len(selected_plan_rows),
        "missing_standard_forecast_row_count": int(selected_plan_rows["standard_forecast_quantity"].isna().sum()),
        "data_quality": {
            **{key: int(value) for key, value in unmatched.iloc[0].to_dict().items()},
            "missing_unit_id_count": int(selected_plan_rows["unit_id"].eq("").sum()),
            "unmatched_unit_reference_count": int((selected_plan_rows["unit_id"].ne("") & selected_plan_rows["unit_name"].eq("")).sum()),
            "unmatched_part_reference_count": int(selected_plan_rows["part_code"].eq("").sum()),
            "unmatched_work_order_reference_count": int((~selected_plan_rows["work_order_id"].isin(set(orders["WorkOrderID"].map(_clean)))).sum()),
            "unmatched_asset_reference_count": int(selected_plan_rows["equipment_serial_number"].eq("").sum()),
            "asset_work_order_mismatch_count": int(selected_plan_rows["asset_mismatch"].sum()),
        },
        "ranking_basis": "sum(StandardForecastQty) grouped by part across material-plan rows",
        "ranking_unit_note": "Quantities are summed by part and UnitID; different units are not combined.",
        "materials": grouped[:limit],
    }


def _material_report_for_orders(
    order_ids: set[str], resolved: pd.DataFrame, issue_rows: pd.DataFrame
) -> list[dict[str, object]]:
    """Attach plan quantities and actual issued quantities to each selected order."""
    selected = resolved[resolved["work_order_id"].isin(order_ids) & ~resolved["asset_mismatch"]]
    issues = issue_rows[issue_rows["work_order_id"].isin(order_ids)]
    issued = issues.groupby(["work_order_id", "part_id", "unit_id"])["issued_quantity"].sum(min_count=1).to_dict()
    result = []
    for work_order_id, lines in selected.groupby("work_order_id", sort=False):
        materials = []
        for (part_id, unit_id), group in lines.groupby(["part_id", "unit_id"], sort=False, dropna=False):
            first = group.iloc[0]
            planned, forecast = group["planned_quantity"].dropna(), group["standard_forecast_quantity"].dropna()
            materials.append({"part_id": part_id, "part_code": first["part_code"], "part_description": first["part_description"], "unit_id": unit_id, "unit_name": first["unit_name"], "planned_quantity": float(planned.sum()) if not planned.empty else None, "standard_forecast_quantity": float(forecast.sum()) if not forecast.empty else None, "issued_quantity": issued.get((work_order_id, part_id, unit_id)), "plan_row_count": len(group)})
        result.append({"work_order_id": work_order_id, "materials": materials})
    return result


def _validated_jalali_range(
    start_date: str, end_date: str, settings: DataConfig
) -> tuple[str, str, set[str]]:
    """Validate date endpoints against the project's Jalali calendar."""
    start, end = _jalali_date(start_date), _jalali_date(end_date)
    pattern = re.compile(r"^\d{4}/\d{2}/\d{2}$")
    if not pattern.fullmatch(start) or not pattern.fullmatch(end) or start > end:
        raise ValueError("Dates must be ordered Jalali YYYY/MM/DD dates")
    calendar = read_excel(settings.calendar_file)
    _require_columns(calendar, {"JalaliDate"}, settings.calendar_file)
    dates = calendar["JalaliDate"].map(_jalali_date)
    valid = set(dates[dates.str.fullmatch(pattern)])
    if start not in valid or end not in valid:
        raise ValueError("Date range endpoints must exist in the Jalali calendar")
    return start, end, {date for date in valid if start <= date <= end}


def summarize_work_order_materials_by_equipment(
    equipment: str,
    start_date: str,
    end_date: str,
    *,
    config: DataConfig | None = None,
) -> dict[str, object]:
    """List work orders and their planned, standard and issued material quantities."""
    settings = _config(config)
    start, end, valid_dates = _validated_jalali_range(start_date, end_date, settings)
    resolved, orders, assets, _, _, issue_rows = _work_order_material_context(settings)
    asset, family = _resolve_asset_family_codes(assets, equipment)
    dates = orders["تاریخ گزارش"].map(_jalali_date)
    selected = orders[orders["کد دستگاه"].map(_clean).isin(family) & dates.isin(valid_dates)].drop_duplicates("WorkOrderID")
    ids = set(selected["WorkOrderID"].map(_clean))
    materials = {row["work_order_id"]: row["materials"] for row in _material_report_for_orders(ids, resolved, issue_rows)}
    rows = [
        {
            "work_order_id": _clean(row["WorkOrderID"]),
            "work_order_number": _clean(row["WorkOrderNumber"]),
            "report_date": _jalali_date(row["تاریخ گزارش"]),
            "materials": materials.get(_clean(row["WorkOrderID"]), []),
        }
        for _, row in selected.iterrows()
    ]
    return {"equipment": {"query": equipment, "serial_number": _clean(asset["سریال نامبر"]), "tag_number": _clean(asset["TagNo"]), "name": _clean(asset["نام دستگاه"])}, "date_range": {"start": start, "end": end, "basis": "تاریخ گزارش دستورکار"}, "work_order_count": len(rows), "work_orders": rows}


def top_issued_materials_by_area(area_name: str, start_date: str, end_date: str, limit: int = 5, *, config: DataConfig | None = None) -> dict[str, object]:
    """Rank parts by actual issued quantity for a factory area and date range."""
    settings = _config(config)
    if not 1 <= limit <= 100:
        raise ValueError("limit must be from 1 to 100")
    start, end, valid_dates = _validated_jalali_range(start_date, end_date, settings)
    resolved, orders, assets, _, _, issue_rows = _work_order_material_context(settings)
    locations = read_excel(settings.locations_file)
    _require_columns(locations, {"محل استقرار", "LocationName"}, settings.locations_file)
    matches = locations[locations["LocationName"].map(_clean).str.casefold().eq(area_name.strip().casefold())]
    if matches.empty:
        raise ValueError(f"Factory area not found: {area_name}")
    loc_ids = set(matches["محل استقرار"].map(_clean))
    codes = set(assets.loc[assets["محل استقرار"].map(_clean).isin(loc_ids), "کد دستگاه"].map(_clean))
    parent = {_clean(r["کد دستگاه"]): _clean(r["دستگاه والد"]) for _, r in assets.iterrows()}
    family = set(codes)
    while True:
        children = {c for c, p in parent.items() if p in family} - family
        if not children: break
        family |= children
    dates = orders["تاریخ گزارش"].map(_jalali_date)
    selected = orders[orders["کد دستگاه"].map(_clean).isin(family) & dates.isin(valid_dates)].drop_duplicates("WorkOrderID")
    ids = set(selected["WorkOrderID"].map(_clean))
    issued = issue_rows[issue_rows["work_order_id"].isin(ids) & issue_rows["issued_quantity"].notna()]
    rows = []
    for (part_id, unit_id), group in issued.groupby(["part_id", "unit_id"], sort=False, dropna=False):
        if not part_id:
            continue
        first = group.iloc[0]
        rows.append({"part_id": part_id, "part_code": first["part_code"], "part_description": first["part_description"], "unit_id": unit_id, "unit_name": first["unit_name"], "issued_quantity": float(group["issued_quantity"].sum()), "work_order_count": int(group["work_order_id"].nunique())})
    rows.sort(key=lambda x: (-x["issued_quantity"], str(x["part_code"]).casefold()))
    return {"area": area_name, "date_range": {"start": start, "end": end, "basis": "تاریخ گزارش دستورکار"}, "work_order_count": len(ids), "ranking_basis": "sum(IssuedQty) from issue lines; returns are not subtracted", "materials": rows[:limit]}


def top_materials_by_area_for_factory(start_date: str, end_date: str, limit: int = 10, *, config: DataConfig | None = None) -> dict[str, object]:
    """Return factory-wide top parts with their per-area issued-quantity breakdown."""
    settings = _config(config)
    start, end, valid_dates = _validated_jalali_range(start_date, end_date, settings)
    if not 1 <= limit <= 100:
        raise ValueError("limit must be from 1 to 100")
    resolved, orders, assets, _, _, issue_rows = _work_order_material_context(settings)
    locations = read_excel(settings.locations_file)
    _require_columns(locations, {"محل استقرار", "LocationName"}, settings.locations_file)
    locations = locations.drop_duplicates(subset=["محل استقرار"], keep="first")
    asset_locations = assets[["کد دستگاه", "محل استقرار"]].copy()
    asset_locations["asset_code"] = asset_locations["کد دستگاه"].map(_clean)
    parent = {_clean(r["کد دستگاه"]): _clean(r["دستگاه والد"]) for _, r in assets.iterrows()}
    date_mask = orders["تاریخ گزارش"].map(_jalali_date).isin(valid_dates)
    selected_orders = orders.loc[date_mask, ["WorkOrderID", "کد دستگاه"]].drop_duplicates("WorkOrderID")
    selected_orders["asset_code"] = selected_orders["کد دستگاه"].map(_clean)
    frames=[]
    for location_id in asset_locations["محل استقرار"].map(_clean).unique():
        location_rows = locations[locations["محل استقرار"].map(_clean).eq(location_id)]
        if location_rows.empty:
            continue
        area = _clean(location_rows.iloc[0]["LocationName"])
        family = set(asset_locations.loc[asset_locations["محل استقرار"].map(_clean).eq(location_id), "asset_code"])
        while True:
            children = {c for c,p in parent.items() if p in family} - family
            if not children: break
            family |= children
        ids = set(selected_orders.loc[selected_orders["asset_code"].isin(family), "WorkOrderID"].map(_clean))
        f = issue_rows[issue_rows["work_order_id"].isin(ids)].copy()
        f = f.merge(
            resolved[["part_id", "part_code", "part_description"]].drop_duplicates("part_id"),
            on="part_id",
            how="left",
            suffixes=("", "_plan"),
        )
        f["part_code"] = f["part_code"].replace("", pd.NA).fillna(f["part_code_plan"])
        f["part_description"] = f["part_description"].replace("", pd.NA).fillna(f["part_description_plan"])
        f["area_name"] = area
        frames.append(f)
    all_issues = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    plan_part_ids = set(resolved["part_id"].map(_clean))
    extra_part_ids = set(all_issues["part_id"].map(_clean)) - plan_part_ids
    if extra_part_ids:
        parts = read_excel(settings.parts_file)
        _require_columns(parts, {"کد قطعه", "کد قطعه__2", "شرح قطعه"}, settings.parts_file)
        extra_parts = parts[parts["کد قطعه"].map(_clean).isin(extra_part_ids)][["کد قطعه", "کد قطعه__2", "شرح قطعه"]].copy()
        extra_parts["part_id"] = extra_parts["کد قطعه"].map(_clean)
        extra_parts = extra_parts.rename(columns={"کد قطعه__2": "part_code_catalog", "شرح قطعه": "part_description_catalog"})
        all_issues = all_issues.merge(extra_parts[["part_id", "part_code_catalog", "part_description_catalog"]], on="part_id", how="left")
        all_issues["part_code"] = all_issues["part_code"].replace("", pd.NA).fillna(all_issues["part_code_catalog"])
        all_issues["part_description"] = all_issues["part_description"].replace("", pd.NA).fillna(all_issues["part_description_catalog"])
    top_ids = all_issues.dropna(subset=["issued_quantity"]).groupby(["part_id", "unit_id"], dropna=False)["issued_quantity"].sum().sort_values(ascending=False, kind="stable").head(limit).index
    materials=[]
    for part_id, unit_id in top_ids:
        part_rows=all_issues[all_issues["part_id"].eq(part_id) & all_issues["unit_id"].eq(unit_id)]
        area_rows=[]
        for area, group in part_rows.groupby("area_name", sort=False):
            group = group.dropna(subset=["issued_quantity"])
            if group.empty:
                continue
            area_rows.append({"area": area, "issued_quantity": float(group["issued_quantity"].sum()), "work_order_count": int(group["work_order_id"].nunique())})
        first=part_rows.iloc[0]
        catalog_match = all_issues[all_issues["part_id"].eq(part_id)].iloc[0]
        materials.append({"part_id": part_id, "part_code": catalog_match["part_code"], "part_description": catalog_match["part_description"], "unit_id": unit_id, "unit_name": first["unit_name"], "factory_issued_quantity": float(part_rows["issued_quantity"].sum(min_count=1)), "areas": area_rows})
    return {"date_range": {"start": start, "end": end, "basis": "تاریخ گزارش دستورکار"}, "ranking_basis": "factory-wide sum(IssuedQty) grouped by part and unit; returns are not subtracted", "materials": materials}


def list_work_orders(config: DataConfig | None = None, start_date: str | None = None, end_date: str | None = None) -> list[dict[str, str]]:
    """Return reportable work-order numbers and IDs for consumption filtering."""
    settings = _config(config)
    orders = read_excel(settings.work_orders_file)
    _require_columns(orders, {"WorkOrderID", "WorkOrderNumber"}, settings.work_orders_file)
    selected = orders
    if start_date is not None and end_date is not None:
        _start, _end, valid_dates = _validated_jalali_range(start_date, end_date, settings)
        _require_columns(orders, {"تاریخ گزارش"}, settings.work_orders_file)
        selected = orders[orders["تاریخ گزارش"].map(_jalali_date).isin(valid_dates)]
    return [
        {"work_order_id": _clean(row["WorkOrderID"]), "work_order_number": _clean(row["WorkOrderNumber"])}
        for _, row in selected.iterrows()
        if _clean(row["WorkOrderID"]) and _clean(row["WorkOrderNumber"])
    ]


def list_work_orders_for_equipment(
    equipment: str, start_date: str, end_date: str, *, config: DataConfig | None = None
) -> list[dict[str, str]]:
    """List report-date work orders for an equipment family and date range."""
    settings = _config(config)
    _, _, valid_dates = _validated_jalali_range(start_date, end_date, settings)
    orders, assets = read_excel(settings.work_orders_file), read_excel(settings.assets_file)
    _require_columns(orders, {"WorkOrderID", "WorkOrderNumber", "کد دستگاه", "تاریخ گزارش"}, settings.work_orders_file)
    _asset, family = _resolve_asset_family_codes(assets, equipment)
    selected = orders[orders["کد دستگاه"].map(_clean).isin(family) & orders["تاریخ گزارش"].map(_jalali_date).isin(valid_dates)]
    return [
        {"work_order_id": _clean(row["WorkOrderID"]), "work_order_number": _clean(row["WorkOrderNumber"])}
        for _, row in selected.drop_duplicates("WorkOrderID").iterrows()
        if _clean(row["WorkOrderID"]) and _clean(row["WorkOrderNumber"])
    ]


def top_planned_materials_by_area(area_name: str, start_date: str, end_date: str, limit: int = 10, *, config: DataConfig | None = None) -> dict[str, object]:
    """Rank forecast and planned quantity by area, preserving part units."""
    forecast = top_forecast_materials_by_area(area_name, start_date, end_date, limit, config=config)
    settings = _config(config)
    resolved, orders, assets, _, _, _issues = _work_order_material_context(settings)
    locations = read_excel(settings.locations_file)
    area_rows = locations[locations["LocationName"].map(_clean).str.casefold().eq(area_name.strip().casefold())]
    location_ids = set(area_rows["محل استقرار"].map(_clean))
    direct = set(assets.loc[assets["محل استقرار"].map(_clean).isin(location_ids), "کد دستگاه"].map(_clean))
    parents = {_clean(row["کد دستگاه"]): _clean(row["دستگاه والد"]) for _, row in assets.iterrows()}
    family = set(direct)
    while True:
        children = {code for code, parent in parents.items() if parent in family} - family
        if not children:
            break
        family.update(children)
    start, end, valid_dates = _validated_jalali_range(start_date, end_date, settings)
    dates = orders["تاریخ گزارش"].map(_jalali_date)
    ids = set(orders.loc[orders["کد دستگاه"].map(_clean).isin(family) & dates.isin(valid_dates), "WorkOrderID"].map(_clean))
    selected = resolved[resolved["work_order_id"].isin(ids) & ~resolved["asset_mismatch"]]
    planned_rows = []
    for (part_id, unit_id), group in selected.groupby(["part_id", "unit_id"], sort=False, dropna=False):
        first = group.iloc[0]
        vals = group["planned_quantity"].dropna()
        planned_rows.append({"part_id": part_id, "part_code": first["part_code"], "part_description": first["part_description"], "unit_id": unit_id, "unit_name": first["unit_name"], "planned_quantity": float(vals.sum()) if not vals.empty else None})
    planned_by_key = {(item["part_id"], item["unit_id"]): item["planned_quantity"] for item in planned_rows}
    materials = []
    for row in forecast["materials"]:
        item = dict(row)
        item["planned_quantity"] = planned_by_key.get((item["part_id"], item["unit_id"]))
        materials.append(item)
    return {**forecast, "date_range": {"jalali_start": start, "jalali_end": end, "basis": "تاریخ گزارش دستورکار"}, "materials": materials}


def summarize_consumption_scope(
    scope: str,
    start_date: str,
    end_date: str,
    *,
    area_name: str | None = None,
    equipment: str | None = None,
    work_order: str | None = None,
    limit: int = 10,
    config: DataConfig | None = None,
) -> dict[str, object]:
    """Return data payload selected by the UI's consumption scope."""
    if scope == "factory":
        if not 1 <= limit <= 100:
            raise ValueError("limit must be from 1 to 100")
        result = top_materials_by_area_for_factory(start_date, end_date, limit, config=config)
        return {"scope": scope, **result, "materials": [{"part_id": item["part_id"], "part_code": item["part_code"], "part_description": item["part_description"], "unit_id": item["unit_id"], "unit_name": item["unit_name"], "quantity": item["factory_issued_quantity"]} for item in result["materials"]]}
    if scope == "area":
        if not 1 <= limit <= 100:
            raise ValueError("limit must be from 1 to 100")
        if not area_name:
            raise ValueError("area_name is required for area scope")
        result = top_issued_materials_by_area(area_name, start_date, end_date, limit, config=config)
        return {
            "scope": scope,
            "area": area_name,
            "date_range": result["date_range"],
            "ranking_basis": result["ranking_basis"],
            "materials": [
                {
                    **row,
                    "quantity": row["issued_quantity"],
                }
                for row in result["materials"]
            ],
        }
    if scope == "equipment":
        if not equipment:
            raise ValueError("equipment is required for equipment scope")
        result = summarize_work_order_materials_by_equipment(equipment, start_date, end_date, config=config)
        grouped: dict[tuple[str, str], dict[str, object]] = {}
        for order in result["work_orders"]:
            for item in order["materials"]:
                key = (item["part_id"], item["unit_id"])
                current = grouped.setdefault(key, {**item, "planned_quantity": 0.0, "standard_forecast_quantity": 0.0, "issued_quantity": 0.0, "work_order_count": 0})
                for field in ("planned_quantity", "standard_forecast_quantity", "issued_quantity"):
                    if item[field] is not None:
                        current[field] = (current[field] or 0.0) + float(item[field])
                current["work_order_count"] = int(current["work_order_count"]) + 1
        return {"scope": scope, "equipment": result["equipment"], "date_range": result["date_range"], "work_order_count": result["work_order_count"], "materials": list(grouped.values())}
    if scope == "work_order":
        if not work_order or not equipment:
            raise ValueError("equipment and work_order are required for work_order scope")
        settings = _config(config)
        start, end, valid_dates = _validated_jalali_range(start_date, end_date, settings)
        orders = read_excel(settings.work_orders_file)
        _require_columns(orders, {"WorkOrderID", "WorkOrderNumber", "تاریخ گزارش"}, settings.work_orders_file)
        query = str(work_order).strip().casefold()
        matches = orders[
            orders["WorkOrderNumber"].map(_clean).str.casefold().eq(query)
            | orders["WorkOrderID"].map(_clean).str.casefold().eq(query)
        ]
        if matches.empty:
            raise ValueError(f"Work order not found by exact number or ID: {work_order}")
        eligible_ids = set(
            orders.loc[
                orders["تاریخ گزارش"].map(_jalali_date).isin(valid_dates), "WorkOrderID"
            ].map(_clean)
        )
        if not matches["WorkOrderID"].map(_clean).isin(eligible_ids).any():
            raise ValueError("Work order is outside the selected report-date range")
        _selected_asset, equipment_family = _resolve_asset_family_codes(read_excel(settings.assets_file), equipment)
        if not matches["کد دستگاه"].map(_clean).isin(equipment_family).any():
            raise ValueError("Work order does not belong to the selected equipment family")
        result = summarize_work_order_material_plan(work_order, config=config)
        return {"scope": scope, "work_order": result["work_order"], "date_range": {"start": start, "end": end, "basis": "تاریخ گزارش دستورکار"}, "materials": result["materials"], "totals": result["totals"]}
    raise ValueError("scope must be one of factory, area, equipment, work_order")


def compare_forecast_and_issued_materials_by_area(area_name: str, start_date: str, end_date: str, limit: int = 5, *, config: DataConfig | None = None) -> dict[str, object]:
    """Compare top planned standard forecast and actual issues for one area."""
    forecast = top_forecast_materials_by_area(area_name, start_date, end_date, limit, config=config)
    issued = top_issued_materials_by_area(area_name, start_date, end_date, limit, config=config)
    return {
        "area": area_name,
        "date_range": forecast["date_range"],
        "top_forecast": [{"part_id": row["part_id"], "part_code": row["part_code"], "part_description": row["part_description"], "unit_id": row["unit_id"], "unit_name": row["unit_name"], "quantity": row["standard_forecast_quantity"]} for row in forecast["materials"]],
        "top_issued": [{"part_id": row["part_id"], "part_code": row["part_code"], "part_description": row["part_description"], "unit_id": row["unit_id"], "unit_name": row["unit_name"], "quantity": row["issued_quantity"]} for row in issued["materials"]],
    }
