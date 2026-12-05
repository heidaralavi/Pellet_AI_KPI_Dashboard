"""Local, read-only HTTP API for the PelletPulse web interface."""

from __future__ import annotations

import re
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

import server as data_server

@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Warm Excel cache once so first analysis is responsive."""
    for path in (
        data_server.CALENDAR_FILE,
        data_server.ASSETS_FILE,
        data_server.ASSET_COMPONENTS_FILE,
        data_server.LOCATIONS_FILE,
        data_server.WORK_ORDER_STATUSES_FILE,
        data_server.WORK_ORDER_TYPES_FILE,
        data_server.WORK_ORDERS_FILE,
    ):
        data_server.read_excel(path)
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
        return {"areas": data_server.list_factory_areas()}
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.get("/api/years")
def available_years() -> dict[str, list[int]]:
    try:
        calendar = data_server.read_excel(data_server.CALENDAR_FILE)
        data_server._require_columns(calendar, {"JalaliDate"}, data_server.CALENDAR_FILE)
        years = sorted(
            {
                int(match.group(1))
                for value in calendar["JalaliDate"]
                if (match := re.match(r"^(\d{4})/", data_server._jalali_date(value)))
            }
        )
        if not years:
            raise ValueError("Calendar workbook has no valid Jalali dates")
        return {"years": years}
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.get("/api/equipment")
def equipment_list() -> dict[str, list[dict[str, str]]]:
    try:
        assets = data_server.read_excel(data_server.ASSETS_FILE)
        data_server._require_columns(
            assets,
            {"کد دستگاه", "TagNo", "سریال نامبر", "نام دستگاه"},
            data_server.ASSETS_FILE,
        )
        locations = data_server.read_excel(data_server.LOCATIONS_FILE)
        data_server._require_columns(locations, {"محل استقرار", "LocationName"}, data_server.LOCATIONS_FILE)
        location_names = {
            data_server._clean(row["محل استقرار"]): data_server._clean(row["LocationName"])
            for _, row in locations.iterrows()
        }
        records: list[dict[str, str]] = []
        for _, row in assets.iterrows():
            serial = data_server._clean(row["سریال نامبر"])
            if not serial:
                continue
            records.append(
                {
                    "serial_number": serial,
                    "tag_number": data_server._clean(row["TagNo"]),
                    "name": data_server._clean(row["نام دستگاه"]),
                    "area_name": location_names.get(data_server._clean(row["محل استقرار"]), "نامشخص"),
                }
            )
        return {"equipment": records}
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
            summary = data_server._work_order_area_type_summary(
                area_name, jalali_year, start_month, end_month
            )
            mttr = data_server._mttr_report(
                jalali_year, start_month, end_month, area_name=area_name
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
        mttr = data_server._mttr_report(
            jalali_year, start_month, end_month, equipment=serial_number
        )
        components = data_server._work_order_component_counts(
            serial_number, jalali_year, start_month, end_month
        )
        return {"mttr": mttr, "components": components}
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8001)
