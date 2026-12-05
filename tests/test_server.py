from pathlib import Path

import pytest
from openpyxl import Workbook

import server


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
    monkeypatch.setattr(server, "LOCATIONS_FILE", source)

    assert server.list_factory_areas() == ["Balling", "Crane & Hoist", "Balling"]


def test_omits_blank_location_names(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    source = tmp_path / "locations.xlsx"
    _locations_workbook(source, ["محل استقرار", "LocationName"], [["a", " Area "], ["b", None], ["c", ""]])
    monkeypatch.setattr(server, "LOCATIONS_FILE", source)

    assert server.list_factory_areas() == ["Area"]


def test_reports_missing_location_name_column(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    source = tmp_path / "locations.xlsx"
    _locations_workbook(source, ["محل استقرار", "WrongName"], [["a", "Area"]])
    monkeypatch.setattr(server, "LOCATIONS_FILE", source)

    with pytest.raises(ValueError, match="LocationName"):
        server.list_factory_areas()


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


def test_counts_work_orders_by_component_for_jalali_month_range(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    assets = tmp_path / "assets.xlsx"
    orders = tmp_path / "orders.xlsx"
    components = tmp_path / "components.xlsx"
    calendar = tmp_path / "calendar.xlsx"
    statuses = tmp_path / "statuses.xlsx"

    _table_workbook(
        assets,
        ["کد دستگاه", "TagNo", "سریال نامبر", "دستگاه والد", "نام دستگاه"],
        [["asset-root", "0710FN02", "0710FN02", None, "فن"], ["asset-child", "0710FN02", "0710FN02.ME01", "asset-root", "موتور"]],
    )
    _table_workbook(
        orders,
        ["WorkOrderID", "WorkOrderNumber", "کد دستگاه", "محل وقوع ( دستگاه )", "تاریخ گزارش", "WorkOrderStatusID"],
        [
            ["wo1", "1", "asset-root", "component-root", "1404/01/01", "status-open"],
            ["wo2", "2", "asset-child", "component-child", "1404/10/30", "status-done"],
            ["wo3", "3", "asset-root", "missing-component", "1404/05/12", "status-unknown"],
            ["wo4", "4", "asset-root", "component-root", "1404/11/01", "status-open"],
            ["wo5", "5", "other-asset", "component-root", "1404/05/01", "status-open"],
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

    monkeypatch.setattr(server, "ASSETS_FILE", assets)
    monkeypatch.setattr(server, "WORK_ORDERS_FILE", orders)
    monkeypatch.setattr(server, "ASSET_COMPONENTS_FILE", components)
    monkeypatch.setattr(server, "CALENDAR_FILE", calendar)
    monkeypatch.setattr(server, "WORK_ORDER_STATUSES_FILE", statuses)

    result = server.count_work_orders_by_component("0710FN02", 1404, "01", "10")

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

    complete_result = server.count_work_orders_by_component(
        "0710FN02", 1404, "01", "10", include_zero_count_components=True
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
        server._month_number("13", "start_month")
    with pytest.raises(ValueError, match="start_month"):
        server._work_order_component_counts("0710FN02", 1404, "10", "01")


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

    monkeypatch.setattr(server, "ASSETS_FILE", assets)
    monkeypatch.setattr(server, "LOCATIONS_FILE", locations)
    monkeypatch.setattr(server, "WORK_ORDERS_FILE", orders)
    monkeypatch.setattr(server, "CALENDAR_FILE", calendar)
    monkeypatch.setattr(server, "WORK_ORDER_STATUSES_FILE", statuses)
    monkeypatch.setattr(server, "WORK_ORDER_TYPES_FILE", types)

    corrective = server.summarize_area_work_orders("Balling", 1405, "01", "02", "اصلاحی")
    assert corrective["work_order_count"] == 3
    assert corrective["work_order_types"] == [
        {
            "work_order_type": "اصلاحی",
            "count": 3,
            "statuses": [{"status": "اتمام یافته", "count": 2}, {"status": "لغو شده", "count": 1}],
        }
    ]
    emergency = server.summarize_area_work_orders("Balling", 1405, "01", "02", "اضطراری")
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

    monkeypatch.setattr(server, "ASSETS_FILE", assets)
    monkeypatch.setattr(server, "LOCATIONS_FILE", locations)
    monkeypatch.setattr(server, "WORK_ORDERS_FILE", orders)
    monkeypatch.setattr(server, "CALENDAR_FILE", calendar)
    monkeypatch.setattr(server, "WORK_ORDER_STATUSES_FILE", statuses)
    monkeypatch.setattr(server, "WORK_ORDER_TYPES_FILE", types)

    result = server.calculate_mttr(1404, "01", "03", equipment="EQ01")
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

    component_result = server.calculate_mttr(1404, "01", "03", equipment="EQ01", component="EQ01.ME01")
    assert component_result["scope"] == "component"
    assert component_result["work_order_count"] == 1
    assert component_result["mttr_hours"] == 0
    assert component_result["by_asset"][0]["serial_number"] == "EQ01.ME01"

    area_result = server.calculate_mttr(1404, "01", "03", area_name="Area A")
    assert area_result["scope"] == "area"
    assert area_result["work_order_count"] == 3


def test_calculate_mttr_requires_exactly_one_scope() -> None:
    with pytest.raises(ValueError, match="exactly one"):
        server.calculate_mttr(1404, "01", "12")
    with pytest.raises(ValueError, match="exactly one"):
        server.calculate_mttr(1404, "01", "12", equipment="EQ01", area_name="Area A")


def test_mttr_tool_is_registered() -> None:
    import asyncio

    tool = asyncio.run(server.mcp.get_tool("calculate_mttr"))
    assert tool is not None
    assert tool.name == "calculate_mttr"
