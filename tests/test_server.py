from pathlib import Path

import pytest
from openpyxl import Workbook

import server
import analysis
from data_config import DataConfig


def test_server_module_is_the_only_mcp_server_module() -> None:
    from pathlib import Path

    src_dir = Path(server.__file__).parent
    mcp_modules = [p.name for p in src_dir.glob("*_mcp.py")]

    assert Path(server.__file__).name == "server.py"
    assert mcp_modules == []


def _locations_workbook(path: Path, headers: list[object], rows: list[list[object]]) -> None:
    workbook = Workbook()
    sheet = workbook.active
    sheet.append(headers)
    for row in rows:
        sheet.append(row)
    workbook.save(path)


def test_lists_location_names_in_order_and_preserves_duplicates(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    source = tmp_path / "locations.xlsx"
    _locations_workbook(
        source,
        ["محل استقرار", "LocationName"],
        [["a", "Balling"], ["b", "Crane & Hoist"], ["c", "Balling"]],
    )
    config = DataConfig(Path("unused-assets"), Path("unused-orders"), Path("unused-components"), Path("unused-calendar"), source, Path("unused-status"), Path("unused-types"))

    assert analysis.list_factory_areas(config) == ["Balling", "Crane & Hoist", "Balling"]


def test_omits_blank_location_names(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    source = tmp_path / "locations.xlsx"
    _locations_workbook(source, ["محل استقرار", "LocationName"], [["a", " Area "], ["b", None], ["c", ""]])
    config = DataConfig(Path("unused-assets"), Path("unused-orders"), Path("unused-components"), Path("unused-calendar"), source, Path("unused-status"), Path("unused-types"))

    assert analysis.list_factory_areas(config) == ["Area"]


def test_reports_missing_location_name_column(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    source = tmp_path / "locations.xlsx"
    _locations_workbook(source, ["محل استقرار", "WrongName"], [["a", "Area"]])
    config = DataConfig(Path("unused-assets"), Path("unused-orders"), Path("unused-components"), Path("unused-calendar"), source, Path("unused-status"), Path("unused-types"))

    with pytest.raises(ValueError, match="LocationName"):
        analysis.list_factory_areas(config)


def test_registered_mcp_tool_has_expected_name() -> None:
    import asyncio

    tool = asyncio.run(server.mcp.get_tool("list_factory_areas"))

    assert tool is not None
    assert tool.name == "list_factory_areas"


def _table_workbook(path: Path, headers: list[str], rows: list[list[object]]) -> None:
    workbook = Workbook()
    sheet = workbook.active
    sheet.append(headers)
    for row in rows:
        sheet.append(row)
    workbook.save(path)


def test_component_breakdown_contains_counted_work_orders(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import pandas as pd

    orders = pd.DataFrame([
        {"WorkOrderID": "wo1", "WorkOrderNumber": "1001", "کد دستگاه": "asset-root", "محل وقوع ( دستگاه )": "component-root", "تاریخ گزارش": "1404/01/01", "WorkOrderStatusID": "status-open", "WorkOrderTypeID": "corrective"},
        {"WorkOrderID": "wo2", "WorkOrderNumber": "1002", "کد دستگاه": "asset-root", "محل وقوع ( دستگاه )": "component-root", "تاریخ گزارش": "1404/01/02", "WorkOrderStatusID": "status-open", "WorkOrderTypeID": "pm"},
    ])
    assets = pd.DataFrame([
        {"کد دستگاه": "asset-root", "TagNo": "EQ01", "سریال نامبر": "EQ01", "دستگاه والد": ""},
    ])
    components = pd.DataFrame([
        {"ID": "component-root", "کد دستگاه": "asset-root", "بالاسری": "", "عنوان آیتم": "فن", "TagNumber": "FAN", "ComponentCode": "C1"},
    ])
    calendar = pd.DataFrame([{"JalaliDate": date, "GregorianDate": date} for date in ("1404/01/01", "1404/01/02")])
    statuses = pd.DataFrame([{"WorkOrderStatusID": "status-open", "WorkOrderStatusName": "باز"}])
    types = pd.DataFrame([{"WorkOrderTypeID": "corrective", "WorkOrderTypeName": "اصلاحی"}, {"WorkOrderTypeID": "pm", "WorkOrderTypeName": "آماده سازی"}])
    from data_config import DataConfig
    config = DataConfig(tmp_path / "assets.xlsx", tmp_path / "orders.xlsx", tmp_path / "components.xlsx", tmp_path / "calendar.xlsx", tmp_path / "locations.xlsx", tmp_path / "statuses.xlsx", tmp_path / "types.xlsx")
    frames = {config.assets_file: assets, config.work_orders_file: orders, config.asset_components_file: components, config.calendar_file: calendar, config.work_order_statuses_file: statuses, config.work_order_types_file: types}
    monkeypatch.setattr(analysis, "read_excel", lambda path: frames[path])
    result = analysis.count_work_orders_by_component("EQ01", 1404, "01", "01", config=config)
    assert result["components"][0]["work_orders"] == [
        {"work_order_id": "wo1", "work_order_number": "1001", "report_date": "1404/01/01", "status": "باز", "work_order_type": "اصلاحی"},
        {"work_order_id": "wo2", "work_order_number": "1002", "report_date": "1404/01/02", "status": "باز", "work_order_type": "آماده سازی"},
    ]


def test_counts_work_orders_by_component_for_jalali_month_range(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    assets = tmp_path / "assets.xlsx"
    orders = tmp_path / "orders.xlsx"
    components = tmp_path / "components.xlsx"
    calendar = tmp_path / "calendar.xlsx"
    statuses = tmp_path / "statuses.xlsx"
    types = tmp_path / "types.xlsx"

    _table_workbook(
        assets,
        ["کد دستگاه", "TagNo", "سریال نامبر", "دستگاه والد", "نام دستگاه"],
        [["asset-root", "0710FN02", "0710FN02", None, "فن"], ["asset-child", "0710FN02", "0710FN02.ME01", "asset-root", "موتور"]],
    )
    _table_workbook(
        orders,
        ["WorkOrderID", "WorkOrderNumber", "کد دستگاه", "محل وقوع ( دستگاه )", "تاریخ گزارش", "WorkOrderStatusID", "WorkOrderTypeID"],
        [
            ["wo1", "1", "asset-root", "component-root", "1404/01/01", "status-open", "corrective"],
            ["wo2", "2", "asset-child", "component-child", "1404/10/30", "status-done", "emergency"],
            ["wo3", "3", "asset-root", "missing-component", "1404/05/12", "status-unknown", "corrective"],
            ["wo4", "4", "asset-root", "component-root", "1404/11/01", "status-open", "corrective"],
            ["wo5", "5", "other-asset", "component-root", "1404/05/01", "status-open", "corrective"],
        ],
    )
    _table_workbook(
        components,
        ["ID", "کد دستگاه", "بالاسری", "عنوان آیتم", "TagNumber", "ComponentCode"],
        [
            ["component-root", "asset-root", None, "فن", "0710FN02", "C1"],
            ["component-child", "asset-child", "component-root", "موتور", "ME01", "C2"],
            ["component-unused", "asset-root", "component-root", "قطعه بدون دستورکار", "SP01", "C3"],
        ],
    )
    calendar_rows = [
        [f"1404/{month:02d}/{day:02d}", f"2025-{month:02d}-{day:02d}"]
        for month in range(1, 11)
        for day in range(1, 31)
    ]
    calendar_rows.extend([["1404/11/01", "2026-01-21"]])
    _table_workbook(calendar, ["JalaliDate", "GregorianDate"], calendar_rows)
    _table_workbook(statuses, ["WorkOrderStatusID", "WorkOrderStatusName"], [["status-open", "باز"], ["status-done", "اتمام یافته"]])
    _table_workbook(types, ["WorkOrderTypeID", "WorkOrderTypeName"], [["corrective", "اصلاحی"], ["emergency", "اضطراری"]])

    config = DataConfig(assets, orders, components, calendar, tmp_path / "locations.xlsx", statuses, types)

    result = analysis.count_work_orders_by_component("0710FN02", 1404, "01", "10", config=config)

    assert result["date_range"] == {"jalali_start": "1404/01/01", "jalali_end": "1404/10/30", "basis": "تاریخ گزارش"}
    assert result["work_order_count"] == 3
    assert len(result["components"]) == 2
    assert result["components_omitted_zero_count"] == 1
    assert result["component_breakdown_work_order_total"] == 2
    assert {item["component_id"]: item["work_order_count"] for item in result["components"]} == {
        "component-root": 1,
        "component-child": 1,
    }
    assert result["status_counts"] == [
        {"status": "اتمام یافته", "count": 1},
        {"status": "باز", "count": 1},
        {"status": "نامشخص", "count": 1},
    ]
    assert result["unmatched_component_reference_count"] == 1
    assert result["unmatched_component_references"][0]["work_order_number"] == "3"
    assert result["unmatched_status_reference_count"] == 1
    assert result["unmatched_status_references"][0]["reference"] == "status-unknown"

    complete_result = analysis.count_work_orders_by_component(
        "0710FN02", 1404, "01", "10", include_zero_count_components=True, config=config
    )
    assert len(complete_result["components"]) == 3
    assert complete_result["components_omitted_zero_count"] == 0
    unused = next(item for item in complete_result["components"] if item["component_id"] == "component-unused")
    assert unused["work_order_count"] == 0
    assert {item["component_id"] for item in complete_result["components"]} == {
        "component-root",
        "component-child",
        "component-unused",
    }


def test_component_count_tool_rejects_invalid_month_range() -> None:
    with pytest.raises(ValueError, match="start_month"):
        analysis._month_number("13", "start_month")
    with pytest.raises(ValueError, match="start_month"):
        analysis.count_work_orders_by_component("0710FN02", 1404, "10", "01")


def test_component_count_tool_is_registered() -> None:
    import asyncio

    tool = asyncio.run(server.mcp.get_tool("count_work_orders_by_component"))

    assert tool is not None
    assert tool.name == "count_work_orders_by_component"


def test_area_work_order_summary_filters_type_and_counts_statuses(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    assets = tmp_path / "assets.xlsx"
    locations = tmp_path / "locations.xlsx"
    orders = tmp_path / "orders.xlsx"
    calendar = tmp_path / "calendar.xlsx"
    statuses = tmp_path / "statuses.xlsx"
    types = tmp_path / "types.xlsx"

    _table_workbook(assets, ["کد دستگاه", "محل استقرار"], [["asset-1", "loc-balling"]])
    _table_workbook(locations, ["محل استقرار", "LocationName"], [["loc-balling", "Balling"], ["loc-empty", "Balling"]])
    _table_workbook(
        orders,
        ["WorkOrderID", "WorkOrderNumber", "کد دستگاه", "تاریخ گزارش", "WorkOrderStatusID", "WorkOrderTypeID"],
        [
            ["wo1", "100", "asset-1", "1405/01/02", "done", "corrective"],
            ["wo2", "101", "asset-1", "1405/01/03", "cancelled", "corrective"],
            ["wo3", "102", "asset-1", "1405/02/31", "done", "corrective"],
            ["wo4", "103", "asset-1", "1405/02/05", "cancelled", "emergency"],
            ["wo5", "104", "asset-1", "1405/03/01", "done", "emergency"],
        ],
    )
    calendar_rows = [
        [f"1405/{month:02d}/{day:02d}", f"2026-{month:02d}-{day:02d}"]
        for month in (1, 2)
        for day in range(1, 32)
    ]
    calendar_rows.append(["1405/03/01", "2026-05-22"])
    _table_workbook(calendar, ["JalaliDate", "GregorianDate"], calendar_rows)
    _table_workbook(statuses, ["WorkOrderStatusID", "WorkOrderStatusName"], [["done", "اتمام یافته"], ["cancelled", "لغو شده"]])
    _table_workbook(types, ["WorkOrderTypeID", "WorkOrderTypeName"], [["corrective", "اصلاحی"], ["emergency", "اضطراری"]])

    config = DataConfig(assets, orders, tmp_path / "components.xlsx", calendar, locations, statuses, types)

    corrective = analysis.summarize_area_work_orders("Balling", 1405, "01", "02", "اصلاحی", config=config)
    assert corrective["work_order_count"] == 3
    assert corrective["work_order_types"] == [
        {
            "work_order_type": "اصلاحی",
            "count": 3,
            "statuses": [{"status": "اتمام یافته", "count": 2}, {"status": "لغو شده", "count": 1}],
        }
    ]
    emergency = analysis.summarize_area_work_orders("Balling", 1405, "01", "02", "اضطراری", config=config)
    assert emergency["work_order_count"] == 1
    assert emergency["work_order_types"][0]["statuses"] == [{"status": "لغو شده", "count": 1}]
    assert len(corrective["matched_locations"]) == 2


def test_area_work_order_summary_is_registered() -> None:
    import asyncio

    tool = asyncio.run(server.mcp.get_tool("summarize_area_work_orders"))

    assert tool is not None
    assert tool.name == "summarize_area_work_orders"


def test_calculate_mttr_for_equipment_component_and_monthly_trend(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    assets = tmp_path / "assets.xlsx"
    locations = tmp_path / "locations.xlsx"
    orders = tmp_path / "orders.xlsx"
    calendar = tmp_path / "calendar.xlsx"
    statuses = tmp_path / "statuses.xlsx"
    types = tmp_path / "types.xlsx"
    _table_workbook(
        assets,
        ["کد دستگاه", "TagNo", "سریال نامبر", "دستگاه والد", "نام دستگاه", "محل استقرار"],
        [["root", "EQ01", "EQ01", None, "نوار", "loc"], ["child", "EQ01", "EQ01.ME01", "root", "موتور", "loc"]],
    )
    _table_workbook(
        locations,
        ["محل استقرار", "LocationName"],
        [["loc", "Area A"]],
    )
    _table_workbook(
        orders,
        ["WorkOrderID", "WorkOrderNumber", "کد دستگاه", "ActualStartDate", "WorkOrderStatusID", "WorkOrderTypeID", "DowntimeHours", "DowntimeMinutes"],
        [
            ["wo1", "1", "root", "1404/01/01", "done", "corrective", 2, 30],
            ["wo2", "2", "root", "1404/01/02", "approved", "emergency", 1, 0],
            ["wo3", "3", "child", "1404/02/01", "done", "corrective", 0, 0],
            ["wo4", "4", "child", "1404/02/02", "done", "corrective", None, 10],
            ["wo5", "5", "root", "1404/02/03", "done", "pm", 5, 0],
            ["wo6", "6", "root", "1404/02/04", "open", "corrective", 5, 0],
            ["wo7", "7", "root", "1404/03/01", "done", "corrective", None, None],
        ],
    )
    calendar_rows = [
        [f"1404/{month:02d}/{day:02d}", f"2025-{month:02d}-{day:02d}", ["فروردین", "اردیبهشت", "خرداد"][month - 1]]
        for month, day in [(1, 1), (1, 2), (2, 1), (2, 2), (2, 3), (2, 4), (3, 1)]
    ]
    _table_workbook(calendar, ["JalaliDate", "GregorianDate", "JalaliMonthName"], calendar_rows)
    _table_workbook(statuses, ["WorkOrderStatusID", "WorkOrderStatusName"], [["done", "اتمام یافته"], ["approved", "تایید کار انجام شده"], ["open", "باز"]])
    _table_workbook(types, ["WorkOrderTypeID", "WorkOrderTypeName"], [["corrective", "اصلاحی"], ["emergency", "اضطراری"], ["pm", "سرویس دوره ای - PM"]])

    config = DataConfig(assets, orders, tmp_path / "components.xlsx", calendar, locations, statuses, types)

    result = analysis.calculate_mttr(1404, "01", "03", equipment="EQ01", config=config)
    assert result["work_order_count"] == 3
    assert result["total_downtime_hours"] == pytest.approx(3.5)
    assert result["mttr_hours"] == pytest.approx(3.5 / 3)
    assert result["incomplete_downtime_work_order_count"] == 1
    assert result["by_work_order_type"] == [
        {
            "work_order_type": "اصلاحی",
            "work_order_count": 2,
            "total_downtime_hours": 2.5,
            "mttr_hours": 1.25,
            "incomplete_downtime_work_order_count": 1,
        },
        {
            "work_order_type": "اضطراری",
            "work_order_count": 1,
            "total_downtime_hours": 1.0,
            "mttr_hours": 1.0,
            "incomplete_downtime_work_order_count": 0,
        },
    ]
    assert result["excluded_for_missing_both_downtime_values"] == 1
    assert result["monthly_trend"][0]["mttr_hours"] == pytest.approx(1.75)
    assert result["monthly_trend"][1]["mttr_hours"] == 0
    assert result["monthly_trend"][2]["mttr_hours"] is None
    assert result["monthly_trend"][0]["month_name"] == "فروردین"
    assert len(result["by_asset"]) == 2

    component_result = analysis.calculate_mttr(1404, "01", "03", equipment="EQ01", component="EQ01.ME01", config=config)
    assert component_result["scope"] == "component"
    assert component_result["work_order_count"] == 1
    assert component_result["mttr_hours"] == 0
    assert component_result["by_asset"][0]["serial_number"] == "EQ01.ME01"

    area_result = analysis.calculate_mttr(1404, "01", "03", area_name="Area A", config=config)
    assert area_result["scope"] == "area"
    assert area_result["work_order_count"] == 3


def test_calculate_mttr_requires_exactly_one_scope() -> None:
    with pytest.raises(ValueError, match="exactly one"):
        analysis.calculate_mttr(1404, "01", "12")
    with pytest.raises(ValueError, match="exactly one"):
        analysis.calculate_mttr(1404, "01", "12", equipment="EQ01", area_name="Area A")


def test_work_order_material_plan_compares_forecast_with_standard_and_resolves_part_and_unit(
    tmp_path: Path,
) -> None:
    assets = tmp_path / "assets.xlsx"
    orders = tmp_path / "orders.xlsx"
    parts = tmp_path / "parts.xlsx"
    units = tmp_path / "units.xlsx"
    plans = tmp_path / "plans.xlsx"
    _table_workbook(assets, ["کد دستگاه", "TagNo", "سریال نامبر", "نام دستگاه", "دستگاه والد"], [["asset-1", "EQ-1", "EQ-1", "تجهیز", None]])
    _table_workbook(orders, ["WorkOrderID", "WorkOrderNumber", "کد دستگاه", "تاریخ گزارش"], [["wo-1", "12345", "asset-1", "1404/01/01"], ["wo-2", "12346", "asset-1", "1404/01/02"]])
    # The first and second catalog headers are intentionally duplicates: their
    # positional roles are internal join key, then user-facing part code.
    _table_workbook(parts, ["کد قطعه", "کد قطعه", "شرح قطعه"], [["part-id-1", "P-100", "فیلتر"], ["part-id-2", "P-200", "روغن"]])
    _table_workbook(units, ["UnitID", "UnitName"], [["unit-1", "عدد"], ["unit-2", "لیتر"]])
    _table_workbook(
        plans,
        ["WorkOrderMaterialPlanID", "WorkOrderID", "کد دستگاه", "کد قطعه", "UnitID", "WorkOrderPartQty", "StandardForecastQty", "تعداد نصبی قطعه"],
        [
            ["plan-1", "wo-1", "asset-1", "part-id-1", "unit-1", 8, 5, None],
            ["plan-2", "wo-1", "asset-1", "part-id-2", "unit-2", 4, 4, 0],
            ["plan-3", "wo-2", "asset-1", "part-id-1", "unit-1", 10, 7, None],
            ["plan-4", "wo-2", "asset-1", "part-id-2", "unit-2", 3, None, None],
        ],
    )
    config = DataConfig(
        assets, orders, tmp_path / "components.xlsx", tmp_path / "calendar.xlsx",
        tmp_path / "locations.xlsx", tmp_path / "statuses.xlsx", tmp_path / "types.xlsx",
        parts, units, plans,
    )

    result = analysis.summarize_work_order_material_plan("12345", config=config)

    assert result["work_order"]["work_order_id"] == "wo-1"
    assert result["work_order"]["equipment_asset_code"] == "asset-1"
    assert result["work_order"]["equipment_serial_number"] == "EQ-1"
    assert result["row_count"] == 2
    assert [row["part_code"] for row in result["materials"]] == ["P-100", "P-200"]
    assert result["materials"][0]["part_description"] == "فیلتر"
    assert result["materials"][0]["unit_name"] == "عدد"
    assert result["materials"][0]["planned_quantity"] == 8
    assert result["materials"][0]["standard_forecast_quantity"] == 5
    assert result["materials"][0]["planned_minus_standard_quantity"] == 3
    assert result["materials"][1]["planned_minus_standard_quantity"] == 0


def test_work_order_material_plan_excludes_rows_with_asset_mismatch_from_totals(tmp_path: Path) -> None:
    assets = tmp_path / "assets.xlsx"
    orders = tmp_path / "orders.xlsx"
    parts = tmp_path / "parts.xlsx"
    units = tmp_path / "units.xlsx"
    plans = tmp_path / "plans.xlsx"
    _table_workbook(assets, ["کد دستگاه", "TagNo", "سریال نامبر", "نام دستگاه", "دستگاه والد"], [["asset-1", "EQ-1", "EQ-1", "تجهیز", None], ["asset-2", "EQ-2", "EQ-2", "تجهیز دوم", None]])
    _table_workbook(orders, ["WorkOrderID", "WorkOrderNumber", "کد دستگاه", "تاریخ گزارش"], [["wo-1", "12345", "asset-1", "1404/01/01"]])
    _table_workbook(parts, ["کد قطعه", "کد قطعه", "شرح قطعه"], [["part-1", "P-1", "قطعه یک"]])
    _table_workbook(units, ["UnitID", "UnitName"], [["unit-1", "عدد"]])
    _table_workbook(
        plans,
        ["WorkOrderMaterialPlanID", "WorkOrderID", "کد دستگاه", "کد قطعه", "UnitID", "WorkOrderPartQty", "StandardForecastQty", "تعداد نصبی قطعه"],
        [["valid", "wo-1", "asset-1", "part-1", "unit-1", 3, 3, None], ["mismatch", "wo-1", "asset-2", "part-1", "unit-1", 100, 100, None]],
    )
    config = DataConfig(
        assets, orders, tmp_path / "components.xlsx", tmp_path / "calendar.xlsx",
        tmp_path / "locations.xlsx", tmp_path / "statuses.xlsx", tmp_path / "types.xlsx",
        parts, units, plans,
    )

    result = analysis.summarize_work_order_material_plan("12345", config=config)

    assert result["row_count"] == 1
    assert result["totals"]["planned_quantity"] == 3
    assert result["totals"]["standard_forecast_quantity"] == 3
    assert result["data_quality"]["asset_work_order_mismatch_count"] == 1


def test_work_order_material_report_includes_issued_quantities_for_equipment_date_range(tmp_path: Path) -> None:
    assets, orders = tmp_path / "assets.xlsx", tmp_path / "orders.xlsx"
    parts, units = tmp_path / "parts.xlsx", tmp_path / "units.xlsx"
    plans, issues, calendar = tmp_path / "plans.xlsx", tmp_path / "issues.xlsx", tmp_path / "calendar.xlsx"
    _table_workbook(assets, ["کد دستگاه", "TagNo", "سریال نامبر", "نام دستگاه", "دستگاه والد"], [["asset-1", "EQ-1", "EQ-1", "تجهیز", None]])
    _table_workbook(orders, ["WorkOrderID", "WorkOrderNumber", "کد دستگاه", "تاریخ گزارش"], [["wo-1", "12345", "asset-1", "1404/01/06"]])
    _table_workbook(parts, ["کد قطعه", "کد قطعه", "شرح قطعه"], [["part-1", "P-1", "فیلتر"]])
    _table_workbook(units, ["UnitID", "UnitName"], [["unit-1", "عدد"]])
    _table_workbook(plans, ["WorkOrderMaterialPlanID", "WorkOrderID", "کد دستگاه", "کد قطعه", "UnitID", "WorkOrderPartQty", "StandardForecastQty", "تعداد نصبی قطعه"], [["plan-1", "wo-1", "asset-1", "part-1", "unit-1", 6, 4, None]])
    _table_workbook(issues, ["MaterialIssueLineID", "WorkOrderID", "کد قطعه", "UnitID", "IssuedQty", "ItemReturnDate"], [["issue-1", "wo-1", "part-1", "unit-1", 3, "1404/01/08"], ["issue-2", "wo-1", "part-1", "unit-1", 2, None]])
    _table_workbook(calendar, ["JalaliDate", "GregorianDate"], [["1404/01/06", "2025-03-26"], ["1404/05/25", "2025-08-16"]])
    config = DataConfig(assets, orders, tmp_path / "components.xlsx", calendar, tmp_path / "locations.xlsx", tmp_path / "statuses.xlsx", tmp_path / "types.xlsx", parts, units, plans, material_issues_file=issues)

    result = analysis.summarize_work_order_materials_by_equipment("EQ-1", "1404/01/06", "1404/05/25", config=config)

    assert result["work_order_count"] == 1
    assert result["work_orders"][0]["materials"][0]["planned_quantity"] == 6
    assert result["work_orders"][0]["materials"][0]["standard_forecast_quantity"] == 4
    assert result["work_orders"][0]["materials"][0]["issued_quantity"] == 5


def test_area_material_comparison_compares_forecast_and_issued_without_subtracting_returns(tmp_path: Path) -> None:
    assets, orders = tmp_path / "assets.xlsx", tmp_path / "orders.xlsx"
    parts, units = tmp_path / "parts.xlsx", tmp_path / "units.xlsx"
    plans, issues, calendar, locations = (tmp_path / name for name in ("plans.xlsx", "issues.xlsx", "calendar.xlsx", "locations.xlsx"))
    _table_workbook(assets, ["کد دستگاه", "TagNo", "سریال نامبر", "نام دستگاه", "دستگاه والد", "محل استقرار"], [["asset-1", "EQ-1", "EQ-1", "تجهیز", None, "loc-mix"]])
    _table_workbook(orders, ["WorkOrderID", "WorkOrderNumber", "کد دستگاه", "تاریخ گزارش"], [["wo-1", "1", "asset-1", "1405/02/10"]])
    _table_workbook(locations, ["محل استقرار", "LocationName"], [["loc-mix", "Mixing"]])
    _table_workbook(parts, ["کد قطعه", "کد قطعه", "شرح قطعه"], [["part-1", "P-1", "فیلتر"], ["part-2", "P-2", "روغن"]])
    _table_workbook(units, ["UnitID", "UnitName"], [["unit-1", "عدد"]])
    _table_workbook(plans, ["WorkOrderMaterialPlanID", "WorkOrderID", "کد دستگاه", "کد قطعه", "UnitID", "WorkOrderPartQty", "StandardForecastQty", "تعداد نصبی قطعه"], [["plan-1", "wo-1", "asset-1", "part-1", "unit-1", 8, 10, None], ["plan-2", "wo-1", "asset-1", "part-2", "unit-1", 4, 5, None]])
    _table_workbook(issues, ["MaterialIssueLineID", "WorkOrderID", "کد قطعه", "UnitID", "IssuedQty", "ItemReturnDate"], [["issue-1", "wo-1", "part-1", "unit-1", 3, "1405/02/11"], ["issue-2", "wo-1", "part-2", "unit-1", 12, None]])
    _table_workbook(calendar, ["JalaliDate", "GregorianDate"], [["1405/02/01", "2026-04-21"], ["1405/02/10", "2026-04-30"], ["1405/02/31", "2026-05-21"]])
    config = DataConfig(assets, orders, tmp_path / "components.xlsx", calendar, locations, tmp_path / "statuses.xlsx", tmp_path / "types.xlsx", parts, units, plans, issues)

    result = analysis.compare_forecast_and_issued_materials_by_area("Mixing", "1405/02/01", "1405/02/31", limit=1, config=config)

    assert result["top_forecast"][0]["part_code"] == "P-1"
    assert result["top_forecast"][0]["quantity"] == 10
    assert result["top_issued"][0]["part_code"] == "P-2"
    assert result["top_issued"][0]["quantity"] == 12


def test_factory_top_issued_materials_breaks_down_each_part_by_area_and_unit(tmp_path: Path) -> None:
    assets, orders = tmp_path / "assets.xlsx", tmp_path / "orders.xlsx"
    parts, units = tmp_path / "parts.xlsx", tmp_path / "units.xlsx"
    plans, issues, calendar, locations = (tmp_path / name for name in ("plans.xlsx", "issues.xlsx", "calendar.xlsx", "locations.xlsx"))
    _table_workbook(assets, ["کد دستگاه", "TagNo", "سریال نامبر", "نام دستگاه", "دستگاه والد", "محل استقرار"], [["a1", "E1", "E1", "A", None, "l1"], ["a2", "E2", "E2", "B", None, "l2"]])
    _table_workbook(orders, ["WorkOrderID", "WorkOrderNumber", "کد دستگاه", "تاریخ گزارش"], [["w1", "1", "a1", "1405/02/10"], ["w2", "2", "a2", "1405/02/11"]])
    _table_workbook(locations, ["محل استقرار", "LocationName"], [["l1", "Mixing"], ["l2", "Balling"]])
    _table_workbook(parts, ["کد قطعه", "کد قطعه", "شرح قطعه"], [["p1", "P-1", "فیلتر"], ["p2", "P-2", "روغن"]])
    _table_workbook(units, ["UnitID", "UnitName"], [["u1", "عدد"]])
    _table_workbook(plans, ["WorkOrderMaterialPlanID", "WorkOrderID", "کد دستگاه", "کد قطعه", "UnitID", "WorkOrderPartQty", "StandardForecastQty", "تعداد نصبی قطعه"], [["pl1", "w1", "a1", "p1", "u1", 1, 1, None], ["pl2", "w2", "a2", "p2", "u1", 1, 1, None]])
    _table_workbook(issues, ["MaterialIssueLineID", "WorkOrderID", "کد قطعه", "UnitID", "IssuedQty"], [["i1", "w1", "p1", "u1", 3], ["i2", "w2", "p1", "u1", 4], ["i3", "w2", "p2", "u1", 2]])
    _table_workbook(calendar, ["JalaliDate", "GregorianDate"], [["1405/02/01", "2026-04-21"], ["1405/02/10", "2026-04-30"], ["1405/02/11", "2026-05-01"], ["1405/02/31", "2026-05-21"]])
    config = DataConfig(assets, orders, tmp_path / "components.xlsx", calendar, locations, tmp_path / "statuses.xlsx", tmp_path / "types.xlsx", parts, units, plans, issues)

    result = analysis.top_materials_by_area_for_factory("1405/02/01", "1405/02/31", limit=1, config=config)

    assert result["materials"][0]["part_code"] == "P-1"
    assert result["materials"][0]["factory_issued_quantity"] == 7
    assert {row["area"]: row["issued_quantity"] for row in result["materials"][0]["areas"]} == {"Mixing": 3, "Balling": 4}


def test_top_forecast_materials_uses_inclusive_jalali_dates_and_keeps_blank_separate(
    tmp_path: Path,
) -> None:
    assets = tmp_path / "assets.xlsx"
    orders = tmp_path / "orders.xlsx"
    parts = tmp_path / "parts.xlsx"
    units = tmp_path / "units.xlsx"
    plans = tmp_path / "plans.xlsx"
    calendar = tmp_path / "calendar.xlsx"
    _table_workbook(assets, ["کد دستگاه", "TagNo", "سریال نامبر", "نام دستگاه", "دستگاه والد"], [["asset-1", "EQ-1", "EQ-1", "تجهیز", None]])
    _table_workbook(orders, ["WorkOrderID", "WorkOrderNumber", "کد دستگاه", "تاریخ گزارش"], [["wo-before", "1", "asset-1", "1404/10/30"], ["wo-start", "2", "asset-1", "1404/11/01"], ["wo-end", "3", "asset-1", "1405/05/25"], ["wo-after", "4", "asset-1", "1405/05/26"]])
    _table_workbook(parts, ["کد قطعه", "کد قطعه", "شرح قطعه"], [["part-1", "P-1", "قطعه یک"], ["part-2", "P-2", "قطعه دو"], ["part-3", "P-3", "قطعه سه"]])
    _table_workbook(units, ["UnitID", "UnitName"], [["unit-1", "عدد"]])
    _table_workbook(
        plans,
        ["WorkOrderMaterialPlanID", "WorkOrderID", "کد دستگاه", "کد قطعه", "UnitID", "WorkOrderPartQty", "StandardForecastQty", "تعداد نصبی قطعه"],
        [
            ["before", "wo-before", "asset-1", "part-1", "unit-1", 100, 100, None],
            ["start", "wo-start", "asset-1", "part-1", "unit-1", 2, 2, None],
            ["top-1", "wo-start", "asset-1", "part-2", "unit-1", 0, 10, None],
            ["top-2", "wo-end", "asset-1", "part-2", "unit-1", 1, 5, None],
            ["missing", "wo-end", "asset-1", "part-3", "unit-1", 7, None, None],
            ["after", "wo-after", "asset-1", "part-3", "unit-1", 100, 100, None],
        ],
    )
    _table_workbook(
        calendar,
        ["JalaliDate", "GregorianDate"],
        [["1404/10/30", "2026-01-20"], ["1404/11/01", "2026-01-21"], ["1405/05/25", "2026-08-16"], ["1405/05/26", "2026-08-17"]],
    )
    config = DataConfig(
        assets, orders, tmp_path / "components.xlsx", calendar, tmp_path / "locations.xlsx",
        tmp_path / "statuses.xlsx", tmp_path / "types.xlsx", parts, units, plans,
    )

    result = analysis.top_forecast_materials_by_equipment(
        "EQ-1", "1404/11/01", "1405/05/25", limit=2, config=config,
    )

    assert result["date_range"] == {"jalali_start": "1404/11/01", "jalali_end": "1405/05/25", "basis": "تاریخ گزارش دستورکار"}
    assert result["matched_work_order_count"] == 2
    assert result["plan_row_count"] == 4
    assert result["missing_standard_forecast_row_count"] == 1
    assert [item["part_code"] for item in result["materials"]] == ["P-2", "P-1"]
    assert [item["standard_forecast_quantity"] for item in result["materials"]] == [15.0, 2.0]


def test_material_plan_tools_are_registered() -> None:
    import asyncio

    detail_tool = asyncio.run(server.mcp.get_tool("summarize_work_order_material_plan"))
    top_tool = asyncio.run(server.mcp.get_tool("top_forecast_materials_by_equipment"))

    assert detail_tool is not None
    assert top_tool is not None


def test_new_material_reporting_tools_are_registered() -> None:
    import asyncio

    names = [
        "summarize_equipment_work_order_materials",
        "top_issued_materials_by_area",
        "compare_area_forecast_and_issued_materials",
        "top_factory_materials_by_area",
        "summarize_consumption",
        "list_work_orders",
    ]
    assert all(asyncio.run(server.mcp.get_tool(name)) is not None for name in names)


def test_area_forecast_material_tool_is_registered() -> None:
    import asyncio

    tool = asyncio.run(server.mcp.get_tool("top_forecast_materials_by_area"))

    assert tool is not None


def test_top_forecast_materials_by_area_ranks_material_plan_for_matching_area(tmp_path: Path) -> None:
    import asyncio

    assets = tmp_path / "assets.xlsx"
    orders = tmp_path / "orders.xlsx"
    locations = tmp_path / "locations.xlsx"
    parts = tmp_path / "parts.xlsx"
    units = tmp_path / "units.xlsx"
    plans = tmp_path / "plans.xlsx"
    calendar = tmp_path / "calendar.xlsx"
    _table_workbook(
        assets,
        ["کد دستگاه", "TagNo", "سریال نامبر", "نام دستگاه", "دستگاه والد", "محل استقرار"],
        [["asset-1", "EQ-1", "EQ-1", "تجهیز", None, "loc-mix"], ["child-1", "EQ-1", "EQ-1.P1", "جزء", "asset-1", "loc-mix"]],
    )
    _table_workbook(locations, ["محل استقرار", "LocationName"], [["loc-mix", "Mixing"], ["loc-other", "Other"]])
    _table_workbook(
        orders,
        ["WorkOrderID", "WorkOrderNumber", "کد دستگاه", "تاریخ گزارش"],
        [["wo-in", "1", "child-1", "1404/06/02"], ["wo-out", "2", "child-1", "1404/07/01"], ["wo-other", "3", "other", "1404/06/02"]],
    )
    _table_workbook(parts, ["کد قطعه", "کد قطعه", "شرح قطعه"], [["part-a", "A", "الف"], ["part-b", "B", "ب"]])
    _table_workbook(units, ["UnitID", "UnitName"], [["unit-each", "عدد"]])
    _table_workbook(
        plans,
        ["WorkOrderMaterialPlanID", "WorkOrderID", "کد دستگاه", "کد قطعه", "UnitID", "WorkOrderPartQty", "StandardForecastQty", "تعداد نصبی قطعه"],
        [["p1", "wo-in", "child-1", "part-a", "unit-each", 3, 3, None], ["p2", "wo-in", "child-1", "part-b", "unit-each", 5, 5, None], ["p3", "wo-out", "child-1", "part-a", "unit-each", 100, 100, None], ["p4", "wo-other", "other", "part-b", "unit-each", 200, 200, None]],
    )
    _table_workbook(calendar, ["JalaliDate", "GregorianDate"], [["1404/06/01", "2025-08-23"], ["1404/06/02", "2025-08-24"], ["1404/06/30", "2025-09-21"], ["1404/07/01", "2025-09-23"]])
    config = DataConfig(
        assets, orders, tmp_path / "components.xlsx", calendar, locations,
        tmp_path / "statuses.xlsx", tmp_path / "types.xlsx", parts, units, plans,
    )

    result = analysis.top_forecast_materials_by_area("Mixing", "1404/06/01", "1404/06/30", limit=1, config=config)

    assert result["matched_work_order_count"] == 1
    assert result["plan_row_count"] == 2
    assert result["materials"][0]["part_code"] == "B"
    assert result["materials"][0]["standard_forecast_quantity"] == 5
    assert asyncio.run(server.mcp.get_tool("top_forecast_materials_by_area")) is not None


def test_mttr_tool_is_registered() -> None:
    import asyncio

    tool = asyncio.run(server.mcp.get_tool("calculate_mttr"))
    assert tool is not None
    assert tool.name == "calculate_mttr"
