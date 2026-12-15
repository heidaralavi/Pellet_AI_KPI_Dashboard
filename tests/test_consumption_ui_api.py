from pathlib import Path
import hashlib

import pytest

from fastapi.testclient import TestClient
from openpyxl import Workbook

import api
from data_config import DataConfig


def book(path: Path, headers: list[str], rows: list[list[object]]) -> None:
    wb = Workbook()
    ws = wb.active
    ws.append(headers)
    for row in rows:
        ws.append(row)
    wb.save(path)


def config(tmp: Path) -> DataConfig:
    assets, orders = tmp / "assets.xlsx", tmp / "orders.xlsx"
    parts, units = tmp / "parts.xlsx", tmp / "units.xlsx"
    plans, issues, cal, locations = (tmp / n for n in ("plans.xlsx", "issues.xlsx", "cal.xlsx", "locations.xlsx"))
    book(assets, ["کد دستگاه", "TagNo", "سریال نامبر", "نام دستگاه", "دستگاه والد", "محل استقرار"], [["a1", "TAG1", "EQ1", "تجهیز", None, "loc1"]])
    book(orders, ["WorkOrderID", "WorkOrderNumber", "کد دستگاه", "تاریخ گزارش"], [["w1", "WO-1", "a1", "1405/02/10"], ["w2", "WO-2", "a1", "1405/03/10"]])
    book(parts, ["کد قطعه", "کد قطعه", "شرح قطعه"], [["p1", "P1", "قطعه یک"]])
    book(units, ["UnitID", "UnitName"], [["u1", "عدد"]])
    book(plans, ["WorkOrderMaterialPlanID", "WorkOrderID", "کد دستگاه", "کد قطعه", "UnitID", "WorkOrderPartQty", "StandardForecastQty", "تعداد نصبی قطعه"], [["pl1", "w1", "a1", "p1", "u1", 8, 10, None], ["pl2", "w2", "a1", "p1", "u1", 2, 3, None]])
    book(issues, ["MaterialIssueLineID", "WorkOrderID", "کد قطعه", "UnitID", "IssuedQty"], [["i1", "w1", "p1", "u1", 6], ["i2", "w2", "p1", "u1", 1]])
    book(cal, ["JalaliDate", "GregorianDate"], [["1405/01/01", "2026-03-21"], ["1405/02/10", "2026-04-30"], ["1405/02/31", "2026-05-21"], ["1405/03/10", "2026-06-01"]])
    book(locations, ["محل استقرار", "LocationName"], [["loc1", "Mixing"]])
    return DataConfig(assets, orders, tmp / "components.xlsx", cal, locations, tmp / "statuses.xlsx", tmp / "types.xlsx", parts, units, plans, issues)


@pytest.mark.parametrize(
    ("scope", "params", "expected_field"),
    [
        ("factory", {}, "quantity"),
        ("area", {"area_name": "Mixing"}, "quantity"),
        ("equipment", {"equipment": "EQ1"}, "planned_quantity"),
        ("work_order", {"work_order": "WO-1", "equipment": "EQ1"}, "planned_quantity"),
    ],
)
def test_consumption_scopes_are_inclusive_and_leave_sources_unchanged(
    tmp_path: Path, monkeypatch, scope: str, params: dict[str, str], expected_field: str
) -> None:
    setup = config(tmp_path)
    sources = [
        setup.assets_file, setup.work_orders_file, setup.parts_file, setup.units_file,
        setup.work_order_material_plan_file, setup.material_issues_file, setup.calendar_file,
        setup.locations_file,
    ]
    before = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in sources}
    monkeypatch.setattr(api, "DEFAULT_DATA_CONFIG", setup)
    response = TestClient(api.app).get(
        "/api/consumption",
        params={"scope": scope, "start_date": "1405/02/10", "end_date": "1405/02/10", **params},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["scope"] == scope
    assert len(payload["materials"]) == 1
    assert payload["materials"][0][expected_field] > 0
    assert {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in sources} == before


@pytest.mark.real_snapshot
def test_real_snapshot_overview_and_all_consumption_scopes() -> None:
    import os

    from data_config import DEFAULT_DATA_CONFIG

    configured = [
        DEFAULT_DATA_CONFIG.assets_file, DEFAULT_DATA_CONFIG.work_orders_file,
        DEFAULT_DATA_CONFIG.calendar_file, DEFAULT_DATA_CONFIG.locations_file,
        DEFAULT_DATA_CONFIG.parts_file, DEFAULT_DATA_CONFIG.units_file,
        DEFAULT_DATA_CONFIG.work_order_material_plan_file, DEFAULT_DATA_CONFIG.material_issues_file,
    ]
    missing = [str(path) for path in configured if not path.is_file()]
    if missing:
        pytest.skip("real snapshot prerequisite missing: " + ", ".join(missing))

    start = os.getenv("PELLETPULSE_SMOKE_START_DATE", "1405/01/01")
    end = os.getenv("PELLETPULSE_SMOKE_END_DATE", "1405/12/29")
    hashes_before = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in configured}
    client = TestClient(api.app)
    years = client.get("/api/years")
    assert years.status_code == 200, years.text
    year = years.json()["years"][-1]
    overview = client.get("/api/overview", params={"jalali_year": year, "start_month": "01", "end_month": "12"})
    assert overview.status_code == 200, overview.text

    work_orders = client.get("/api/work-orders", params={"start_date": start, "end_date": end})
    assert work_orders.status_code == 200, work_orders.text
    equipment_options = client.get("/api/equipment")
    assert equipment_options.status_code == 200, equipment_options.text
    equipment = equipment_options.json()["equipment"]
    areas = client.get("/api/areas")
    assert areas.status_code == 200, areas.text
    params_by_scope = {
        "factory": {},
        "area": {"area_name": next((name for name in areas.json()["areas"] if any(item["area_name"] == name for item in equipment)), "")},
        "equipment": {"equipment": equipment[0]["serial_number"] if equipment else ""},
        "work_order": {
            "work_order": "",
            "equipment": "",
        },
    }
    for candidate in equipment:
        scoped_orders = client.get("/api/work-orders", params={"start_date": start, "end_date": end, "equipment": candidate["serial_number"]})
        assert scoped_orders.status_code == 200, scoped_orders.text
        if scoped_orders.json()["work_orders"]:
            params_by_scope["work_order"] = {
                "work_order": scoped_orders.json()["work_orders"][0]["work_order_number"],
                "equipment": candidate["serial_number"],
            }
            break
    for scope, identifiers in params_by_scope.items():
        if scope != "factory" and not all(identifiers.values()):
            pytest.skip(f"real snapshot prerequisite missing: no selectable identifier for {scope}")
        response = client.get("/api/consumption", params={"scope": scope, "start_date": start, "end_date": end, **identifiers})
        assert response.status_code == 200, f"{scope}: {response.text}"
        assert response.json()["scope"] == scope
    assert {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in configured} == hashes_before


def test_consumption_api_returns_selected_equipment_material_table(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(api, "DEFAULT_DATA_CONFIG", config(tmp_path))
    response = TestClient(api.app).get("/api/consumption", params={"scope": "equipment", "equipment": "EQ1", "start_date": "1405/01/01", "end_date": "1405/02/31"})
    assert response.status_code == 200
    row = response.json()["materials"][0]
    assert (row["planned_quantity"], row["standard_forecast_quantity"], row["issued_quantity"]) == (8, 10, 6)


def test_report_date_filtered_work_order_picker_api(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(api, "DEFAULT_DATA_CONFIG", config(tmp_path))
    response = TestClient(api.app).get("/api/work-orders", params={"start_date": "1405/01/01", "end_date": "1405/02/31"})
    assert response.status_code == 200
    assert [row["work_order_number"] for row in response.json()["work_orders"]] == ["WO-1"]


def test_equipment_work_order_picker_limits_to_selected_family(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(api, "DEFAULT_DATA_CONFIG", config(tmp_path))
    response = TestClient(api.app).get("/api/work-orders", params={"start_date": "1405/01/01", "end_date": "1405/02/31", "equipment": "EQ1"})
    assert response.status_code == 200
    assert [row["work_order_number"] for row in response.json()["work_orders"]] == ["WO-1"]


def test_consumption_requires_scope_specific_identifier(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(api, "DEFAULT_DATA_CONFIG", config(tmp_path))
    response = TestClient(api.app).get("/api/consumption", params={"scope": "equipment", "start_date": "1405/01/01", "end_date": "1405/02/31"})
    assert response.status_code == 422


def test_factory_consumption_handles_issue_only_parts_not_in_plan(tmp_path: Path, monkeypatch) -> None:
    setup = config(tmp_path)
    wb = Workbook()
    ws = wb.active
    ws.append(["MaterialIssueLineID", "WorkOrderID", "کد قطعه", "UnitID", "IssuedQty"])
    ws.append(["i1", "w1", "p1", "u1", 6])
    ws.append(["i2", "w1", "p2", "u1", 100])
    wb.save(setup.material_issues_file)
    parts_wb = __import__("openpyxl").load_workbook(setup.parts_file)
    parts_wb.active.append(["p2", "P2", "قطعه خارج از برنامه"])
    parts_wb.save(setup.parts_file)
    monkeypatch.setattr(api, "DEFAULT_DATA_CONFIG", setup)
    response = TestClient(api.app).get("/api/consumption", params={"scope": "factory", "start_date": "1405/01/01", "end_date": "1405/02/31"})
    assert response.status_code == 200
    assert response.json()["materials"][0]["part_code"] == "P2"


def test_work_order_scope_rejects_work_order_outside_selected_range(tmp_path: Path) -> None:
    from analysis import summarize_consumption_scope
    result_config = config(tmp_path)
    import pytest
    with pytest.raises(ValueError, match="outside the selected"):
        summarize_consumption_scope("work_order", "1405/01/01", "1405/02/31", work_order="WO-2", equipment="EQ1", config=result_config)
