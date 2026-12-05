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


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8001)
