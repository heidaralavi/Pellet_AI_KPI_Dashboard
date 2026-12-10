# معماری

## نمای کلی

```text
Excelهای data/ → pelletpulse_excel + data_config → سرویس عمومی src/analysis.py
                                                ↗                         ↖
                             FastAPI src/api.py                         FastMCP src/server.py → ابزارها
                                     ↓
                                  React/TS
```

## اجزا و مسئولیت‌ها

- `src/pelletpulse_excel.py`: خواندن Excel با حفظ سرستون تکراری/خالی؛ فایل منبع تغییر نمی‌کند. DataFrameها در cache محدود `lru_cache(maxsize=16)` با کلید مسیر resolveشده، sheet، گزینه‌ها، `mtime_ns` و اندازه نگهداری می‌شوند؛ نسخهٔ deep copy به مصرف‌کننده داده می‌شود.
- `src/analysis.py`: سرویس‌های عمومی دامنه، قواعد تاریخ/اتصال/اعتبارسنجی، catalogهای فیلتر و محاسبهٔ MTTR/شمارش اجزا/خلاصهٔ ناحیه/تحلیل برنامه، پیش‌بینی استاندارد و حوالهٔ تحویل مواد؛ اتصال خطوط حواله به کاتالوگ از کلید اول «کد قطعه» و تجمیع حواله با WorkOrderID/قطعه/واحد انجام می‌شود. مستقل از FastAPI و FastMCP است.
- `src/data_config.py`: پیکربندی immutable مشترک مسیر workbookها از environment، از جمله مرجع قطعه/واحد، برنامهٔ مواد و حواله‌های `AI_12_MaterialIssues.xlsx` با متغیر `PELLETPULSE_MATERIAL_ISSUES_FILE`؛ هر دو adapter همان config را به سرویس می‌دهند.
- `src/server.py`: فقط ثبت FastMCP، wrapperهای نازک ابزارها و انتخاب transport؛ هیچ فرمول دامنه‌ای در adapter تکرار نمی‌شود و این تنها فایل تعریف ابزار/سرور MCP است.
- `src/api.py`: endpointهای HTTP فقط‌خواندنی، اعتبارسنجی ورودی HTTP و تبدیل خطاهای سرویس به پاسخ HTTP؛ منطق دامنه را از `analysis.py` مصرف می‌کند و `server.py` را import نمی‌کند.
- `web/`: رابط React + TypeScript + Vite، با زبان فارسی و راست‌چین؛ هیچ فایل منبعی مستقیماً در مرورگر باز نمی‌شود.

## API

- `GET /api/health`: وضعیت فرایند API.
- `GET /api/areas`: فهرست نام‌ها با تکرارهای منبع؛ UI فعلی نام‌های یکتا می‌سازد و نام ناحیهٔ فاقد تجهیز متصل را غیرفعال نشان می‌دهد.
- `GET /api/equipment`: شناسه‌های سریال و Tag، نام تجهیز و نام ناحیهٔ متناظر.
- `GET /api/years`: سال‌های شمسی موجود در جدول تقویم؛ فیلتر سال UI از همین فهرست ساخته می‌شود.
- `GET /api/overview?jalali_year=&start_month=&end_month=&area_name=`: خلاصهٔ ناحیه و MTTR در صورت انتخاب ناحیه. نام ناحیه به شناسه‌های «محل استقرار» متصل می‌شود؛ ناحیهٔ بدون دارایی پاسخ خطا دارد. بدون `area_name` خروجی `area_summary` و `mttr` برابر `null` است.
- `GET /api/equipment/{serial_number}/analysis?jalali_year=&start_month=&end_month=`: MTTR و روند ماهانه با تاریخ `ActualStartDate`، breakdown اصلاحی/اضطراری، به‌علاوهٔ شمارش دستورکارهای خانواده/اجزا بر اساس تاریخ گزارش. این دو شمارش عمدی دامنه و مبنای زمانی متفاوت دارند؛ تعداد کل، جمع breakdown و ارجاع‌های جزء نامنطبق را جداگانه تفسیر کنید.
- `GET /api/work-orders/{work_order}/material-plan`: برنامهٔ مواد دستورکار با شمارهٔ دقیق یا `WorkOrderID`؛ کد/شرح قطعه، واحد، مقدار برنامه، پیش‌بینی استاندارد، مقدار نصب ثبت‌شده و اختلاف برنامه منهای پیش‌بینی را می‌دهد. مقدارهای خالی از صفر تفکیک می‌شوند.
- `GET /api/equipment/{serial_number}/work-order-materials?start_date=YYYY/MM/DD&end_date=YYYY/MM/DD`: دستورکارهای خانوادهٔ تجهیز در بازهٔ inclusive تاریخ گزارش، با مقدار برنامه/پیش‌بینی استاندارد و حوالهٔ `IssuedQty` به تفکیک قطعه/واحد.
- `GET /api/equipment/{serial_number}/top-forecast-materials?start_date=YYYY/MM/DD&end_date=YYYY/MM/DD&limit=10`: ده پیش‌فرض قطعه با بیشترین `StandardForecastQty` در خانوادهٔ تجهیز برای دستورکارهای دارای `تاریخ گزارش` در بازهٔ شمسی inclusive؛ جمع‌بندی به تفکیک قطعه و `UnitID` است تا واحدهای متفاوت با هم جمع نشوند. این forecast برنامه است، نه تحویل/مصرف واقعی.
- `GET /api/areas/{area_name}/top-forecast-materials?start_date=YYYY/MM/DD&end_date=YYYY/MM/DD&limit=5`: رتبه‌بندی forecast مواد برای دستورکارهای ناحیه با اتصال مکان از طریق شناسهٔ «محل استقرار»، شامل فرزندان تجهیزات؛ مبنای زمان `تاریخ گزارش` و بازه inclusive است.
- `GET /api/areas/{area_name}/material-comparison`: فهرست‌های برتر مجزای پیش‌بینی استاندارد و `IssuedQty` تحویل‌شده در یک ناحیه.
- `GET /api/areas/{area_name}/top-issued-materials`: رتبه‌بندی مقدار تحویل حواله‌ای در ناحیه.
- `GET /api/materials/top-by-area-breakdown`: رتبه‌بندی کارخانه‌ای تحویل‌ها و breakdown هر قلم به تفکیک ناحیه.

تمام endpointهای مواد، تاریخ شمسی معتبر در تقویم پروژه را به‌صورت inclusive می‌پذیرند؛ تحویل از `AI_12_MaterialIssues.IssuedQty` می‌آید، برگشت کسر نمی‌شود و مقدارها بر حسب part و واحد نگه داشته می‌شوند. API در `GET /api/materials/top-by-area` نیز endpoint رتبه‌بندی هم‌ارز بدون breakdown ناحیه دارد.

محدودهٔ سرویس به `127.0.0.1` محدود است. رابط توسعه روی `127.0.0.1:5173` و Vite proxy به API روی `127.0.0.1:8001` متصل است.

## قیود و موارد باز

- هر دو adapter به همان توابع عمومی دامنهٔ `analysis.py` وابسته‌اند، نه به یکدیگر؛ `analysis.py` نباید FastAPI، FastMCP یا `server.py` را import کند. آزمون‌های دامنه روی سرویس اجرا می‌شوند و آزمون‌های قرارداد adapterها wrapper/route را در برابر همان سرویس می‌سنجند.
- workbookها برای هر فرایند در cache محدود ۱۶ ورودی نگهداری می‌شوند و با تغییر اندازه یا mtime فایل منبع دوباره بارگیری می‌شوند؛ `read_excel` به فراخواننده یک کپی مستقل می‌دهد. API هنگام startup فایل‌های موردنیاز را برای گرم‌کردن cache می‌خواند؛ بار نخست startup ممکن است طولانی باشد. در چند worker، هر worker cache جداگانه دارد.
- بر اساس داده‌های فعلی، «Induration» در جدول مکان‌ها موجود است اما شناسهٔ محل استقرار `201326b5-ace5-42ba-9604-dc1485d0b079` به هیچ ردیف دارایی وصل نیست؛ API برای آن خطای «No assets are linked…» می‌دهد. UI این گزینه را وقتی صفر تجهیز تخصیص‌یافته دارد غیرفعال و با برچسب «بدون تجهیز متصل» نشان می‌دهد. کلید اتصال منبع باید بررسی/اصلاح شود؛ این مورد را نباید با انتساب حدسی دارایی‌ها حل کرد. همچنین ابزار فهرست ناحیه‌ها تکرار نام را طبق قرارداد حفظ می‌کند، اما UI نام‌ها را یکتا نشان می‌دهد و فعلاً شناسهٔ location را در فیلتر نمی‌فرستد؛ تمایز دقیق ناحیه‌های همنام در API/UI کار آینده است.
- پیش از انتشار پایدار، شناسهٔ یکتای مکان برای نواحی هم‌نام و مدیریت خطاهای ساختاری workbook دقیق‌تر شود.
- API ثابت/تجاری هنوز نیست؛ طرح endpointها نسخهٔ اولیه و قابل تغییر است.
