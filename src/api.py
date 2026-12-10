"""Local, read-only HTTP API for the PelletPulse web interface."""

from __future__ import annotations

import re
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

import analysis as data_service
from data_config import DEFAULT_DATA_CONFIG

@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Warm Excel cache once so first analysis is responsive."""
    for path in (
        DEFAULT_DATA_CONFIG.calendar_file,
        DEFAULT_DATA_CONFIG.assets_file,
        DEFAULT_DATA_CONFIG.asset_components_file,
        DEFAULT_DATA_CONFIG.locations_file,
        DEFAULT_DATA_CONFIG.work_order_statuses_file,
        DEFAULT_DATA_CONFIG.work_order_types_file,
        DEFAULT_DATA_CONFIG.work_orders_file,
    ):
        data_service.read_excel(path)
    yield


app = FastAPI(title="PelletPulse API", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["GET"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/areas")
def areas() -> dict[str, list[str]]:
    try:
        return {"areas": data_service.list_factory_areas(DEFAULT_DATA_CONFIG)}
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.get("/api/years")
def available_years() -> dict[str, list[int]]:
    try:
        return {"years": data_service.list_jalali_years(DEFAULT_DATA_CONFIG)}
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.get("/api/equipment")
def equipment_list() -> dict[str, list[dict[str, str]]]:
    try:
        return {"equipment": data_service.list_equipment(DEFAULT_DATA_CONFIG)}
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.get("/api/overview")
def overview(
    jalali_year: int = Query(ge=1, le=9999),
    start_month: str = Query(pattern=r"^(0?[1-9]|1[0-2])$"),
    end_month: str = Query(pattern=r"^(0?[1-9]|1[0-2])$"),
    area_name: str | None = None,
) -> dict[str, object]:
    if (start := int(start_month)) > int(end_month):
        raise HTTPException(status_code=422, detail="ماه شروع باید کوچک‌تر یا مساوی ماه پایان باشد")
    try:
        if area_name:
            summary = data_service.summarize_area_work_orders(
                area_name, jalali_year, start_month, end_month, config=DEFAULT_DATA_CONFIG
            )
            mttr = data_service.calculate_mttr(
                jalali_year, start_month, end_month, area_name=area_name, config=DEFAULT_DATA_CONFIG
            )
        else:
            summary = None
            mttr = None
        return {"area_summary": summary, "mttr": mttr, "requires_area": area_name is None}
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/api/equipment/{serial_number}/analysis")
def equipment_analysis(
    serial_number: str,
    jalali_year: int = Query(ge=1, le=9999),
    start_month: str = Query(pattern=r"^(0?[1-9]|1[0-2])$"),
    end_month: str = Query(pattern=r"^(0?[1-9]|1[0-2])$"),
) -> dict[str, object]:
    if not re.fullmatch(r"[\w.\-]+", serial_number, flags=re.UNICODE):
        raise HTTPException(status_code=422, detail="شناسهٔ تجهیز معتبر نیست")
    if int(start_month) > int(end_month):
        raise HTTPException(status_code=422, detail="ماه شروع باید کوچک‌تر یا مساوی ماه پایان باشد")
    try:
        mttr = data_service.calculate_mttr(
            jalali_year, start_month, end_month, equipment=serial_number, config=DEFAULT_DATA_CONFIG
        )
        components = data_service.count_work_orders_by_component(
            serial_number, jalali_year, start_month, end_month, config=DEFAULT_DATA_CONFIG
        )
        return {"mttr": mttr, "components": components}
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/api/work-orders/{work_order}/material-plan")
def work_order_material_plan(work_order: str) -> dict[str, object]:
    """Return planned material rows and standard-forecast comparison for one work order."""
    try:
        return data_service.summarize_work_order_material_plan(work_order, config=DEFAULT_DATA_CONFIG)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/api/equipment/{serial_number}/work-order-materials")
def equipment_work_order_materials(
    serial_number: str,
    start_date: str = Query(pattern=r"^\d{4}/\d{2}/\d{2}$"),
    end_date: str = Query(pattern=r"^\d{4}/\d{2}/\d{2}$"),
) -> dict[str, object]:
    try:
        return data_service.summarize_work_order_materials_by_equipment(serial_number, start_date, end_date, config=DEFAULT_DATA_CONFIG)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/api/equipment/{serial_number}/top-forecast-materials")
def top_forecast_materials(
    serial_number: str,
    start_date: str = Query(pattern=r"^\d{4}/\d{2}/\d{2}$"),
    end_date: str = Query(pattern=r"^\d{4}/\d{2}/\d{2}$"),
    limit: int = Query(default=10, ge=1, le=100),
) -> dict[str, object]:
    """Rank planned forecast quantities by material for inclusive Jalali dates."""
    if not re.fullmatch(r"[\w.\-]+", serial_number, flags=re.UNICODE):
        raise HTTPException(status_code=422, detail="شناسهٔ تجهیز معتبر نیست")
    try:
        return data_service.top_forecast_materials_by_equipment(
            serial_number, start_date, end_date, limit, config=DEFAULT_DATA_CONFIG
        )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/api/areas/{area_name}/top-forecast-materials")
def top_forecast_materials_area(
    area_name: str,
    start_date: str = Query(pattern=r"^\d{4}/\d{2}/\d{2}$"),
    end_date: str = Query(pattern=r"^\d{4}/\d{2}/\d{2}$"),
    limit: int = Query(default=5, ge=1, le=100),
) -> dict[str, object]:
    """Rank planned forecast quantities for work orders in a factory area."""
    try:
        return data_service.top_forecast_materials_by_area(
            area_name, start_date, end_date, limit, config=DEFAULT_DATA_CONFIG
        )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/api/areas/{area_name}/top-issued-materials")
def top_issued_materials_area(
    area_name: str,
    start_date: str = Query(pattern=r"^\d{4}/\d{2}/\d{2}$"),
    end_date: str = Query(pattern=r"^\d{4}/\d{2}/\d{2}$"),
    limit: int = Query(default=5, ge=1, le=100),
) -> dict[str, object]:
    try:
        return data_service.top_issued_materials_by_area(area_name, start_date, end_date, limit, config=DEFAULT_DATA_CONFIG)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/api/materials/top-by-area")
def top_factory_materials_by_area(
    start_date: str = Query(pattern=r"^\d{4}/\d{2}/\d{2}$"),
    end_date: str = Query(pattern=r"^\d{4}/\d{2}/\d{2}$"),
    limit: int = Query(default=10, ge=1, le=100),
) -> dict[str, object]:
    try:
        return data_service.top_materials_by_area_for_factory(start_date, end_date, limit, config=DEFAULT_DATA_CONFIG)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/api/areas/{area_name}/material-comparison")
def area_material_comparison(
    area_name: str,
    start_date: str = Query(pattern=r"^\d{4}/\d{2}/\d{2}$"),
    end_date: str = Query(pattern=r"^\d{4}/\d{2}/\d{2}$"),
    limit: int = Query(default=5, ge=1, le=100),
) -> dict[str, object]:
    try:
        return data_service.compare_forecast_and_issued_materials_by_area(area_name, start_date, end_date, limit, config=DEFAULT_DATA_CONFIG)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/api/materials/top-by-area-breakdown")
def factory_material_area_breakdown(
    start_date: str = Query(pattern=r"^\d{4}/\d{2}/\d{2}$"),
    end_date: str = Query(pattern=r"^\d{4}/\d{2}/\d{2}$"),
    limit: int = Query(default=10, ge=1, le=100),
) -> dict[str, object]:
    try:
        return data_service.top_materials_by_area_for_factory(start_date, end_date, limit, config=DEFAULT_DATA_CONFIG)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/api/work-orders/{work_order}/consumption")
def work_order_consumption(work_order: str) -> dict[str, object]:
    """Return planned, standard-forecast and issued quantities for one work order."""
    try:
        return data_service.summarize_work_order_material_plan(work_order, config=DEFAULT_DATA_CONFIG)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/api/work-orders")
def work_order_list(
    start_date: str | None = Query(default=None, pattern=r"^\d{4}/\d{2}/\d{2}$"),
    end_date: str | None = Query(default=None, pattern=r"^\d{4}/\d{2}/\d{2}$"),
    equipment: str | None = None,
) -> dict[str, list[dict[str, str]]]:
    try:
        if (start_date is None) != (end_date is None):
            raise HTTPException(status_code=422, detail="start_date و end_date باید با هم ارسال شوند")
        if equipment and (start_date is None or end_date is None):
            raise HTTPException(status_code=422, detail="برای فیلتر تجهیز باید بازهٔ تاریخ نیز ارسال شود")
        if equipment and start_date and end_date:
            orders = data_service.list_work_orders_for_equipment(equipment, start_date, end_date, config=DEFAULT_DATA_CONFIG)
        else:
            orders = data_service.list_work_orders(DEFAULT_DATA_CONFIG, start_date, end_date)
        return {"work_orders": orders}
    except HTTPException:
        raise
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.get("/api/consumption")
def consumption_report(
    scope: str = Query(pattern=r"^(factory|area|equipment|work_order)$"),
    start_date: str = Query(pattern=r"^\d{4}/\d{2}/\d{2}$"),
    end_date: str = Query(pattern=r"^\d{4}/\d{2}/\d{2}$"),
    area_name: str | None = None,
    equipment: str | None = None,
    work_order: str | None = None,
    limit: int = Query(default=10, ge=1, le=100),
) -> dict[str, object]:
    try:
        return data_service.summarize_consumption_scope(
            scope,
            start_date,
            end_date,
            area_name=area_name,
            equipment=equipment,
            work_order=work_order,
            limit=limit,
            config=DEFAULT_DATA_CONFIG,
        )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/api/work-orders/{work_order}/consumption")
def work_order_consumption_report(work_order: str) -> dict[str, object]:
    try:
        return data_service.summarize_work_order_material_plan(work_order, config=DEFAULT_DATA_CONFIG)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8001)
