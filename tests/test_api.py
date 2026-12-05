from fastapi.testclient import TestClient

import api

client = TestClient(api.app)


def test_health_check() -> None:
    assert client.get("/api/health").json() == {"status": "ok"}


def test_areas_returns_read_only_area_list(monkeypatch) -> None:
    monkeypatch.setattr(api.data_server, "list_factory_areas", lambda: ["Balling", "Balling"])

    response = client.get("/api/areas")

    assert response.status_code == 200
    assert response.json() == {"areas": ["Balling", "Balling"]}


def test_equipment_options_include_resolved_area(monkeypatch) -> None:
    import pandas as pd

    def read_workbook(path):
        if str(path).endswith("AI_02_Assets.xlsx"):
            return pd.DataFrame({
                "کد دستگاه": ["asset-1"],
                "TagNo": ["TAG-1"],
                "سریال نامبر": ["SERIAL-1"],
                "نام دستگاه": ["فن"],
                "محل استقرار": ["loc-1"],
            })
        return pd.DataFrame({"محل استقرار": ["loc-1"], "LocationName": ["Induration"]})

    monkeypatch.setattr(api.data_server, "read_excel", read_workbook)

    response = client.get("/api/equipment")

    assert response.status_code == 200
    assert response.json()["equipment"][0]["area_name"] == "Induration"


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

    analysis = client.get(
        "/api/equipment/0710FN02/analysis",
        params={"jalali_year": 1404, "start_month": "01", "end_month": "12"},
    )
    assert analysis.status_code == 200
    assert analysis.json()["mttr"]["work_order_count"] == 39
    assert analysis.json()["components"]["work_order_count"] == 67
    assert analysis.json()["components"]["components"]


def test_api_reports_real_orders_for_blending_and_0510ga09() -> None:
    overview = client.get(
        "/api/overview",
        params={"jalali_year": 1404, "start_month": "01", "end_month": "12", "area_name": "Blending"},
    )
    assert overview.status_code == 200
    assert overview.json()["area_summary"]["work_order_count"] == 289
    assert overview.json()["mttr"]["work_order_count"] > 0

    analysis = client.get(
        "/api/equipment/0510GA09/analysis",
        params={"jalali_year": 1404, "start_month": "01", "end_month": "12"},
    )
    assert analysis.status_code == 200
    assert analysis.json()["mttr"]["work_order_count"] == 0
    assert analysis.json()["components"]["work_order_count"] == 0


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
    import pandas as pd

    monkeypatch.setattr(
        api.data_server,
        "read_excel",
        lambda _path: pd.DataFrame({"JalaliDate": ["1404/12/29", "1405/01/01", "bad"]}),
    )

    response = client.get("/api/years")

    assert response.status_code == 200
    assert response.json() == {"years": [1404, 1405]}


def test_equipment_analysis_returns_mttr_and_component_counts(monkeypatch) -> None:
    monkeypatch.setattr(api.data_server, "_mttr_report", lambda *args, **kwargs: {"mttr_hours": 2.5})
    monkeypatch.setattr(
        api.data_server,
        "_work_order_component_counts",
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
