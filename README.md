# PelletPulse

داشبورد محلی و ابزارهای MCP فقط‌خواندنی برای تحلیل داده‌های تعمیرات و نگهداری کارخانه از فایل‌های Excel. پروژه شامل API محلی FastAPI و رابط React + TypeScript + Vite فارسی و راست‌چین است.

## نیازمندی‌ها

- Python `>=3.12`
- [`uv`](https://docs.astral.sh/uv/)
- Node.js و npm
- فایل‌های Excel ورودی موردنیاز در `data/`

## نصب و آزمون

```bash
uv sync
uv run pytest -q
cd web && npm ci && npm run build && npm run lint
```

```bash
# Deterministic fixture/API acceptance (does not require production workbooks)
uv run pytest -q tests/test_api.py tests/test_consumption_ui_api.py -m 'not real_snapshot'

# Optional real-workbook smoke acceptance; absent configured workbooks are reported as a skip
uv run pytest -q -m real_snapshot tests
```

For the real-snapshot smoke, configure source paths with the `PELLETPULSE_*_FILE` variables documented in `src/data_config.py`; optionally set `PELLETPULSE_SMOKE_START_DATE` and `PELLETPULSE_SMOKE_END_DATE` (Jalali, inclusive). Missing files or scope identifiers are explicit pytest skips, not fixture successes.


در دو ترمینال محلی اجرا کنید:

```bash
# ترمینال اول؛ API فقط روی localhost:8001
uv run python src/api.py

# ترمینال دوم
cd web && npm ci && npm run dev
```

Vite رابط را روی `http://127.0.0.1:5173` ارائه می‌کند و درخواست‌های `/api` را به API محلی می‌فرستد. API فقط خواندنی است. مستندات OpenAPI در `http://127.0.0.1:8001/docs` در دسترس است.

## اجرای MCP Server

اجرای پیش‌فرض با `stdio`:

```bash
uv run python src/server.py
```

اجرای HTTP محلی:

```bash
PELLETPULSE_MCP_TRANSPORT=http uv run python src/server.py
```

حالت HTTP فقط روی `127.0.0.1:8000` گوش می‌دهد. مقدار انتقال فقط `stdio` یا `http` است.

## ابزارهای MCP

همهٔ ابزارها در `src/server.py` تعریف می‌شوند:

- `list_factory_areas`: نام نواحی را از `AI_18_Locations.xlsx` می‌خواند.
- `summarize_area_work_orders`: دستورکارهای ناحیه را در بازهٔ شمسی، به تفکیک نوع و وضعیت خلاصه می‌کند.
- `count_work_orders_by_component`: دستورکارهای تجهیز را به تفکیک جزء می‌شمارد؛ خروجی پیش‌فرض فقط اجزای دارای دستورکار را شامل می‌شود.
- `calculate_mttr`: MTTR، روند ماهانه و breakdown اصلاحی/اضطراری را برای تجهیز، جزء یا ناحیه محاسبه می‌کند.
- `summarize_work_order_material_plan`: ردیف‌های مواد برنامه‌ریزی‌شدهٔ یک دستورکار را با مقایسهٔ مقدار برنامه و پیش‌بینی استاندارد برمی‌گرداند.
- `top_forecast_materials_by_equipment`: مواد با بالاترین `StandardForecastQty` را برای خانوادهٔ تجهیز و بازهٔ شمسی رتبه‌بندی می‌کند.
- `top_forecast_materials_by_area`: رتبه‌بندی مشابه را برای ناحیهٔ کارخانه انجام می‌دهد.
- `summarize_equipment_work_order_materials`: دستورکارهای تجهیز در بازه را با مقدار برنامه، پیش‌بینی استاندارد و `IssuedQty` تحویل‌شده فهرست می‌کند.
- `compare_area_forecast_and_issued_materials`: بیشترین پیش‌بینی استاندارد را با بیشترین مقدار تحویل واقعی در ناحیه مقایسه می‌کند.
- `top_factory_materials_by_area`: ده قلم با بیشترین مقدار تحویل در کارخانه را به تفکیک ناحیه برمی‌گرداند.
- `summarize_consumption`: گزارش یکپارچهٔ مواد برای چهار سطح کارخانه، ناحیه، تجهیز و دستورکار؛ فقط‌خواندنی و بر مبنای `IssuedQty` برای تحویل.
- `list_work_orders`: فهرست دستورکارهای بازهٔ گزارش، به‌اختیار محدود به خانوادهٔ تجهیز.

قرارداد ورودی/خروجی و متغیرهای مسیر فایل در [راهنمای MCP](docs/MCP.md) آمده است.

## قراردادهای داده

- تاریخ ورودی و خروجی کاربر شمسی است. اگر برای محاسبات تبدیل لازم باشد، از نگاشت فایل `AI_01_Calendar.xlsx` استفاده می‌شود.
- روابط کلیدی ورک‌اوردر با دارایی، جزء، نوع و وضعیت در [نیازمندی‌ها](docs/REQUIREMENTS.md) و [تصمیم‌های داده](docs/DECISIONS.md) ثبت شده‌اند.
- کاتالوگ قطعات `AI_06_Parts.xlsx` کلید اتصال و دو فیلد تعاملی «کد قطعه» و «شرح قطعه» دارد؛ جایگاه و معنای سه ستون نخست در [تصمیم D-020](docs/DECISIONS.md) ثبت شده است. اتصال برنامهٔ مواد `AI_11_WorkOrderMaterialPlan.xlsx` و حوالهٔ تحویل `AI_12_MaterialIssues.xlsx` به دستورکار، دارایی، قطعه و واحد طبق D-020 تا D-023 مستند شده است.
- شناسه‌های واحد در کاتالوگ و برنامهٔ مواد از طریق `AI_07_Units.xlsx` و ستون `UnitID` به `UnitName` تبدیل می‌شوند؛ دو فیلد «واحد شمارش» و `StoreUOMID` در کاتالوگ جداگانه مستند شده‌اند و نباید بدون قاعدهٔ کسب‌وکار معادل فرض شوند (D-021).
- برنامهٔ مواد `AI_11_WorkOrderMaterialPlan.xlsx` با `WorkOrderID` به دستورکار، «کد دستگاه» به دارایی، «کد قطعه» به کلید اول کاتالوگ قطعه و `UnitID` به مرجع واحد متصل می‌شود. فایل `AI_12_MaterialIssues.xlsx` حواله‌های تحویل کالا به دستورکار را ثبت می‌کند؛ مقدار تحویل طبق D-023 همان `IssuedQty` است و مقادیر برگشتی از آن کسر نمی‌شوند. تحویل ثبت‌شده را نباید معادل مصرف یا نصب واقعی دانست.
- API/MCP برای مشاهدهٔ برنامه و حوالهٔ یک دستورکار، لیست مواد دستورکارهای تجهیز در بازه، مقایسهٔ پیش‌بینی و تحویل ناحیه و رتبه‌بندی ده قلم تحویل‌شدهٔ کارخانه با breakdown ناحیه فراهم شده‌اند. برنامه از `AI_11_WorkOrderMaterialPlan` و تحویل از `AI_12_MaterialIssues.IssuedQty` است؛ هر دو از طریق `WorkOrderID` و کلید کاتالوگی قطعه متصل می‌شوند. تحویل معادل مصرف/نصب نیست و برگشتی کسر نمی‌شود؛ واحدهای مختلف جدا می‌مانند. قراردادها در [مستند MCP](docs/MCP.md) و روابط در D-020 تا D-023 آمده است.
- وظایف باز و وضعیت پیاده‌سازی در [TASKS](tasks/TASKS.md) دنبال می‌شوند.

## معماری تحلیل مشترک

FastAPI و FastMCP adapterهای جداگانه‌اند و هر دو منطق دامنه را از `src/analysis.py` می‌گیرند؛ API، سرور MCP را import نمی‌کند. مسیر workbookها در `src/data_config.py` از متغیرهای محیطی مشترک پیکربندی می‌شود. تعریف این مرز و محدودیت cache فرایندی در [تصمیم D-019](docs/DECISIONS.md) آمده است.

## تفسیر شمارش‌ها و محدودیت‌های داده

- شمار دستورکارهای ناحیه و شمارش جزء بر اساس `تاریخ گزارش` و همهٔ وضعیت‌ها هستند؛ شمار MTTR بر اساس `ActualStartDate` است و فقط دستورکارهای اصلاحی/اضطراریِ تکمیل‌شده با هر دو مقدار توقف معتبر را شامل می‌شود. اختلاف این شمارها لزوماً تناقض نیست؛ تعریف کامل در [تصمیم‌های داده](docs/DECISIONS.md) ثبت شده است.
- در snapshot فعلی، نام ناحیهٔ `Induration` وجود دارد اما شناسهٔ «محل استقرار» آن به دارایی وصل نیست؛ رابط چنین ناحیه‌ای را انتخاب‌ناپذیر می‌کند تا دادهٔ گمراه‌کننده یا شمار صفر نسازد. فایل‌های ورودی به‌طور خودکار اصلاح نمی‌شوند.
- نام بعضی ناحیه‌ها در مرجع تکرار می‌شود. UI فعلی نام‌ها را یکتا می‌کند و انتخاب بر اساس نام به API فرستاده می‌شود؛ تفکیک مکان‌های هم‌نام با شناسهٔ پایدار هنوز باز است.
- cache خواندن Excel در سطح هر فرایند است؛ تغییر `mtime` یا اندازه باعث بارگیری دوباره می‌شود. شروع اولیهٔ API با warmup ممکن است زمان‌بر باشد؛ چند worker cache مستقل خواهند داشت.

## وضعیت و محدودیت‌ها

UI نمای کلی فعلی را حفظ می‌کند و یک تب «مصارف» برای فیلتر تاریخ و سطح گزارش کارخانه/ناحیه/تجهیز/دستورکار دارد. مقدارهای تحویل از `IssuedQty` هستند و مصرف/نصب واقعی یا کسر برگشتی را نشان نمی‌دهند. KPIهای دیگر تا تصویب فرمول رسمی نمایش داده نمی‌شوند. سال از تقویم منبع می‌آید. فایل‌های Excel برای هر فرایند API در cache محدود حافظه نگهداری می‌شوند و با تغییر اندازه یا `mtime` دوباره خوانده می‌شوند؛ warmup آغازین ممکن است زمان‌بر باشد. نمودارهای Matplotlib هنوز پیاده‌سازی نشده‌اند.
