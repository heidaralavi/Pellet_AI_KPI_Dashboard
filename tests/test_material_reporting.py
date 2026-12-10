from pathlib import Path

from openpyxl import Workbook
from fastapi.testclient import TestClient

import analysis
import api
import server
from data_config import DataConfig


def _book(path: Path, headers: list[str], rows: list[list[object]]) -> None:
    workbook = Workbook()
    sheet = workbook.active
    sheet.append(headers)
    for row in rows:
        sheet.append(row)
    workbook.save(path)


def _config(root: Path) -> DataConfig:
    assets, orders = root / "assets.xlsx", root / "orders.xlsx"
    parts, units = root / "parts.xlsx", root / "units.xlsx"
    plans, issues, calendar, locations = (root / n for n in ("plans.xlsx", "issues.xlsx", "calendar.xlsx", "locations.xlsx"))
    _book(assets, ["کد دستگاه", "TagNo", "سریال نامبر", "نام دستگاه", "دستگاه والد", "محل استقرار"], [["a1", "EQ1", "EQ1", "تجهیز", None, "loc1"], ["a2", "EQ2", "EQ2", "تجهیز ۲", None, "loc2"]])
    _book(orders, ["WorkOrderID", "WorkOrderNumber", "کد دستگاه", "تاریخ گزارش"], [["w1", "100", "a1", "1405/02/10"], ["w2", "200", "a2", "1405/02/11"]])
    _book(locations, ["محل استقرار", "LocationName"], [["loc1", "Mixing"], ["loc2", "Balling"]])
    _book(parts, ["کد قطعه", "کد قطعه", "شرح قطعه"], [["p1", "P1", "قطعه یک"], ["p2", "P2", "قطعه دو"]])
    _book(units, ["UnitID", "UnitName"], [["u1", "عدد"]])
    _book(plans, ["WorkOrderMaterialPlanID", "WorkOrderID", "کد دستگاه", "کد قطعه", "UnitID", "WorkOrderPartQty", "StandardForecastQty", "تعداد نصبی قطعه"], [["pl1", "w1", "a1", "p1", "u1", 8, 10, None], ["pl2", "w1", "a1", "p2", "u1", 4, 5, None], ["pl3", "w2", "a2", "p1", "u1", 1, 1, None]])
    _book(issues, ["MaterialIssueLineID", "WorkOrderID", "کد قطعه", "UnitID", "IssuedQty", "ItemReturnDate"], [["i1", "w1", "p1", "u1", 3, "1405/02/11"], ["i2", "w1", "p2", "u1", 12, None], ["i3", "w2", "p1", "u1", 4, None]])
    _book(calendar, ["JalaliDate", "GregorianDate"], [["1405/02/01", "2026-04-21"], ["1405/02/10", "2026-04-30"], ["1405/02/11", "2026-05-01"], ["1405/02/31", "2026-05-21"]])
    return DataConfig(assets, orders, root / "components.xlsx", calendar, locations, root / "statuses.xlsx", root / "types.xlsx", parts, units, plans, issues)


def test_factory_rank_api_returns_top_delivered_item_with_area_breakdown(tmp_path: Path, monkeypatch) -> None:
    config = _config(tmp_path)
    monkeypatch.setattr(api, "DEFAULT_DATA_CONFIG", config)
    response = TestClient(api.app).get("/api/materials/top-by-area-breakdown", params={"start_date": "1405/02/01", "end_date": "1405/02/31", "limit": 1})
    assert response.status_code == 200
    item = response.json()["materials"][0]
    assert item["part_code"] == "P2"
    assert item["factory_issued_quantity"] == 12
    assert {x["area"]: x["issued_quantity"] for x in item["areas"]} == {"Mixing": 12}


def test_factory_report_totals_reconcile_to_area_rows_without_double_counting_duplicate_location_rows(tmp_path: Path) -> None:
    config = _config(tmp_path)
    workbook = __import__("openpyxl").load_workbook(config.locations_file)
    workbook.active.append(["loc1", "Mixing"])
    workbook.save(config.locations_file)
    result = analysis.top_materials_by_area_for_factory("1405/02/01", "1405/02/31", limit=10, config=config)
    assert all(item["factory_issued_quantity"] == sum(area["issued_quantity"] for area in item["areas"]) for item in result["materials"])


def test_actual_issue_part_is_matched_by_shared_catalog_key_even_when_workbook_ids_are_textlike(tmp_path: Path) -> None:
    config = _config(tmp_path)
    result = analysis.summarize_work_order_materials_by_equipment("EQ1", "1405/02/01", "1405/02/31", config=config)
    order = result["work_orders"][0]
    assert order["work_order_id"] == "w1"
    assert {item["part_id"]: item["issued_quantity"] for item in order["materials"]} == {"p1": 3, "p2": 12}


def test_material_reporting_mcp_tools_are_registered() -> None:
    import asyncio
    names = ["summarize_equipment_work_order_materials", "compare_area_forecast_and_issued_materials", "top_factory_materials_by_area"]
    assert all(asyncio.run(server.mcp.get_tool(name)) is not None for name in names)
