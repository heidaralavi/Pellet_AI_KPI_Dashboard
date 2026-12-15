import asyncio

from fastapi.testclient import TestClient

import analysis
import api
import server

client = TestClient(api.app)


def test_health_check() -> None:
    assert client.get("/api/health").json() == {"status": "ok"}


def test_overview_api_returns_summary_mttr_and_empty_scope(monkeypatch) -> None:
    monkeypatch.setattr(analysis, "summarize_area_work_orders", lambda area, *args, **kwargs: {"area": area, "work_order_count": 0})
    monkeypatch.setattr(analysis, "calculate_mttr", lambda *args, **kwargs: {"mttr_hours": None, "work_order_count": 0})
    response = client.get("/api/overview", params={"jalali_year": 1405, "start_month": "01", "end_month": "02", "area_name": "Empty Area"})
    assert response.status_code == 200
    assert response.json() == {
        "area_summary": {"area": "Empty Area", "work_order_count": 0},
        "mttr": {"mttr_hours": None, "work_order_count": 0},
        "requires_area": False,
    }


def test_overview_api_translates_service_failure(monkeypatch) -> None:
    def fail(*args, **kwargs):
        raise ValueError("Area reference is ambiguous")

    monkeypatch.setattr(analysis, "summarize_area_work_orders", fail)
    response = client.get("/api/overview", params={"jalali_year": 1405, "start_month": "01", "end_month": "02", "area_name": "Ambiguous"})
    assert response.status_code == 422
    assert response.json()["detail"] == "Area reference is ambiguous"


def test_health_check() -> None:
    assert client.get("/api/health").json() == {"status": "ok"}


def test_areas_returns_read_only_area_list(monkeypatch) -> None:
    monkeypatch.setattr(analysis, "list_factory_areas", lambda _config=None: ["Balling", "Balling"])

    response = client.get("/api/areas")

    assert response.status_code == 200
    assert response.json() == {"areas": ["Balling", "Balling"]}


def test_equipment_options_include_resolved_area(monkeypatch) -> None:
    monkeypatch.setattr(
        analysis,
        "list_equipment",
        lambda _config=None: [{
            "serial_number": "SERIAL-1",
            "tag_number": "TAG-1",
            "name": "فن",
            "area_name": "Induration",
        }],
    )

    response = client.get("/api/equipment")

    assert response.status_code == 200
    assert response.json()["equipment"][0]["area_name"] == "Induration"


def test_api_returns_clear_error_for_missing_required_workbook_column(monkeypatch) -> None:
    def fail_for_schema(_config=None):
        raise ValueError("AI_18_Locations.xlsx is missing required columns: LocationName")

    monkeypatch.setattr(analysis, "list_factory_areas", fail_for_schema)

    response = client.get("/api/areas")

    assert response.status_code == 503
    assert response.json()["detail"] == "AI_18_Locations.xlsx is missing required columns: LocationName"


def test_api_returns_service_unavailable_for_missing_workbook(monkeypatch) -> None:
    def fail_for_missing_file(_config=None):
        raise FileNotFoundError("Locations workbook not found: /tmp/locations.xlsx")

    monkeypatch.setattr(analysis, "list_factory_areas", fail_for_missing_file)

    response = client.get("/api/areas")

    assert response.status_code == 503
    assert "Locations workbook not found" in response.json()["detail"]


def test_api_and_mcp_adapters_use_same_service_contract(monkeypatch) -> None:
    assert api.data_service is server.analysis
    expected_mttr = {"mttr_hours": 2.5, "work_order_count": 2}
    expected_components = {"work_order_count": 3, "components": [{"component_id": "c1", "work_order_count": 3}]}
    expected_summary = {"area": "Area A", "work_order_count": 7}
    calls = []

    def fake_mttr(*args, **kwargs):
        calls.append(("mttr", args, kwargs))
        return expected_mttr

    def fake_components(*args, **kwargs):
        calls.append(("components", args, kwargs))
        return expected_components

    def fake_summary(*args, **kwargs):
        calls.append(("summary", args, kwargs))
        return expected_summary

    monkeypatch.setattr(analysis, "calculate_mttr", fake_mttr)
    monkeypatch.setattr(analysis, "count_work_orders_by_component", fake_components)
    monkeypatch.setattr(analysis, "summarize_area_work_orders", fake_summary)

    api_equipment = client.get(
        "/api/equipment/EQ01/analysis",
        params={"jalali_year": 1404, "start_month": "01", "end_month": "02"},
    )
    mcp_mttr = server.calculate_mttr(1404, "01", "02", equipment="EQ01")
    mcp_components = server.count_work_orders_by_component("EQ01", 1404, "01", "02")

    api_area = client.get(
        "/api/overview",
        params={"jalali_year": 1404, "start_month": "01", "end_month": "02", "area_name": "Area A"},
    )
    mcp_summary = server.summarize_area_work_orders("Area A", 1404, "01", "02")
    mcp_area_mttr = server.calculate_mttr(1404, "01", "02", area_name="Area A")

    assert api_equipment.status_code == api_area.status_code == 200
    assert api_equipment.json() == {"mttr": mcp_mttr, "components": mcp_components}
    assert api_equipment.json()["mttr"] == expected_mttr
    assert api_equipment.json()["components"] == expected_components
    assert api_area.json()["area_summary"] == mcp_summary == expected_summary
    assert api_area.json()["mttr"] == mcp_area_mttr == expected_mttr
    assert {kind for kind, _args, _kwargs in calls} == {"mttr", "components", "summary"}
    assert all(kwargs["config"] is api.DEFAULT_DATA_CONFIG for _kind, _args, kwargs in calls)


def test_api_reports_real_orders_for_seeded_area_and_equipment() -> None:
    overview = client.get(
        "/api/overview",
        params={
            "jalali_year": 1404,
            "start_month": "01",
            "end_month": "12",
            "area_name": "Drying & Preheating",
        },
    )
    assert overview.status_code == 200
    assert overview.json()["area_summary"]["work_order_count"] == 1172
    assert overview.json()["mttr"]["work_order_count"] == 686

    analysis_response = client.get(
        "/api/equipment/0710FN02/analysis",
        params={"jalali_year": 1404, "start_month": "01", "end_month": "12"},
    )
    assert analysis_response.status_code == 200
    assert analysis_response.json()["mttr"]["work_order_count"] == 39
    assert analysis_response.json()["components"]["work_order_count"] == 67
    assert analysis_response.json()["components"]["components"]


def test_api_reports_real_orders_for_blending_and_0510ga09() -> None:
    overview = client.get(
        "/api/overview",
        params={"jalali_year": 1404, "start_month": "01", "end_month": "12", "area_name": "Blending"},
    )
    assert overview.status_code == 200
    assert overview.json()["area_summary"]["work_order_count"] == 289
    assert overview.json()["mttr"]["work_order_count"] > 0

    analysis_response = client.get(
        "/api/equipment/0510GA09/analysis",
        params={"jalali_year": 1404, "start_month": "01", "end_month": "12"},
    )
    assert analysis_response.status_code == 200
    assert analysis_response.json()["mttr"]["work_order_count"] == 0
    assert analysis_response.json()["components"]["work_order_count"] == 0


def test_mttr_and_component_count_follow_different_documented_scopes() -> None:
    response = client.get(
        "/api/equipment/C470OB01.SU08/analysis",
        params={"jalali_year": 1405, "start_month": "01", "end_month": "12"},
    )

    assert response.status_code == 200
    result = response.json()
    assert result["mttr"]["work_order_count"] == 1
    assert result["components"]["work_order_count"] == 2
    assert result["components"]["component_breakdown_work_order_total"] == 2
    assert result["components"]["unmatched_component_reference_count"] == 0


def test_years_returns_distinct_jalali_calendar_years(monkeypatch) -> None:
    monkeypatch.setattr(analysis, "list_jalali_years", lambda _config=None: [1404, 1405])

    response = client.get("/api/years")

    assert response.status_code == 200
    assert response.json() == {"years": [1404, 1405]}


def test_equipment_analysis_returns_mttr_and_component_counts(monkeypatch) -> None:
    monkeypatch.setattr(analysis, "calculate_mttr", lambda *args, **kwargs: {"mttr_hours": 2.5})
    monkeypatch.setattr(
        analysis,
        "count_work_orders_by_component",
        lambda *args, **kwargs: {"work_order_count": 4, "components": []},
    )

    response = client.get(
        "/api/equipment/0610BC02/analysis",
        params={"jalali_year": 1404, "start_month": "01", "end_month": "12"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "mttr": {"mttr_hours": 2.5},
        "components": {"work_order_count": 4, "components": []},
    }


def test_equipment_analysis_rejects_invalid_month_range() -> None:
    response = client.get(
        "/api/equipment/0610BC02/analysis",
        params={"jalali_year": 1404, "start_month": "10", "end_month": "01"},
    )

    assert response.status_code == 422


def test_equipment_analysis_rejects_path_like_identifier() -> None:
    response = client.get(
        "/api/equipment/../analysis",
        params={"jalali_year": 1404, "start_month": "01", "end_month": "12"},
    )

    assert response.status_code in {404, 422}


def test_material_plan_api_routes_delegate_to_domain_services(monkeypatch) -> None:
    monkeypatch.setattr(analysis, "summarize_work_order_material_plan", lambda work_order, **kwargs: {"work_order": work_order})
    monkeypatch.setattr(analysis, "top_forecast_materials_by_equipment", lambda *args, **kwargs: {"args": args})

    detail = client.get("/api/work-orders/12345/material-plan")
    top = client.get(
        "/api/equipment/EQ01/top-forecast-materials",
        params={"start_date": "1404/11/01", "end_date": "1405/05/25"},
    )

    assert detail.status_code == 200
    assert detail.json() == {"work_order": "12345"}
    assert api.data_service is server.analysis
    assert top.status_code == 200
    assert top.json()["args"] == ["EQ01", "1404/11/01", "1405/05/25", 10]


def test_area_forecast_api_delegates_to_domain_service(monkeypatch) -> None:
    monkeypatch.setattr(analysis, "top_forecast_materials_by_area", lambda *args, **kwargs: {"args": args})

    response = client.get(
        "/api/areas/Mixing/top-forecast-materials",
        params={"start_date": "1404/06/01", "end_date": "1404/06/30"},
    )

    assert response.status_code == 200
    assert response.json()["args"] == ["Mixing", "1404/06/01", "1404/06/30", 5]
    assert api.data_service is server.analysis


def test_consumption_api_delegates_selected_scope_and_filters(monkeypatch) -> None:
    monkeypatch.setattr(analysis, "summarize_consumption_scope", lambda scope, start, end, **kwargs: {"scope": scope, "start": start, "end": end, "kwargs": kwargs})
    response = client.get("/api/consumption", params={"scope": "equipment", "start_date": "1405/01/01", "end_date": "1405/02/31", "equipment": "EQ01"})
    assert response.status_code == 200
    payload = response.json()
    assert payload["scope"] == "equipment"
    assert payload["start"] == "1405/01/01"
    assert payload["kwargs"]["equipment"] == "EQ01"


def test_work_order_picker_can_be_limited_to_report_date_range(monkeypatch) -> None:
    monkeypatch.setattr(analysis, "list_work_orders", lambda _config, start, end: [{"work_order_number": "WO-1", "work_order_id": "id-1", "range": f"{start}-{end}"}])
    response = client.get("/api/work-orders", params={"start_date": "1405/01/01", "end_date": "1405/02/31"})
    assert response.status_code == 200
    assert response.json()["work_orders"][0]["range"] == "1405/01/01-1405/02/31"
