---
tracker_id: ""
id: 2
type: story
title: 'نمودارهای مصارف و MTTR با Matplotlib'
parent: "epic-integrate-and-accept"
covers: ["E01-REQ-04"]
okrs: []
invariants: ["INV-1", "INV-2", "INV-3", "INV-4"]
context: ["docs/REQUIREMENTS.md", "docs/ARCHITECTURE.md", "src/api.py", "src/analysis.py", "web/src/App.tsx", "web/package.json", "pyproject.toml", "tests/test_api.py", "tests/test_consumption_ui_api.py"]
after: [1]
refined: false
hitl: false
risk: high
---

# نمودارهای مصارف و MTTR با Matplotlib

## Description

کاربر نمودارهای جاری نمای کلی و مصارف را در مرورگر به‌صورت PNG با خروجی Matplotlib متناسب با فیلتر فعال می‌بیند؛ خروجی دانلود جداگانه و تغییر فرمول‌های دامنه‌ای خارج از Story است.

## Requirements

- **E01-REQ-04 — تولید Matplotlib:** WHEN رابط وب نمودار پشتیبانی‌شده را درخواست می‌کند, THEN API shall تصویر همان دادهٔ دامنه را با Matplotlib تولید کند.
- **E01-REQ-04 — پاسخ PNG:** WHEN تولید نمودار موفق است, THEN API shall تصویر PNG با `image/png` برای نمایش مستقیم مرورگر برگرداند.
- **E01-REQ-04 — نمودارهای جاری:** WHEN UI نمودار می‌خواهد, THEN UI shall PNG همان فیلتر را نشان دهد.
- **E01-REQ-04 — نتیجهٔ خالی:** IF بازهٔ معتبر داده ندارد, THEN API shall پاسخ خالی بدهد.
- **E01-REQ-04 — پیام خالی:** IF API پاسخ خالی می‌دهد, THEN UI shall پیام خالی روشن نشان دهد.
- **E01-REQ-04 — خطای تولید:** IF تاریخ نامعتبر یا render ناموفق است, THEN API shall خطای کنترل‌شده بدهد.
- **E01-REQ-04 — ورودی نامعتبر:** IF پارامتر پشتیبانی‌نشده است, THEN API shall درخواست را رد کند و ورودی را مسیر فایل تفسیر نکند.

## Invariants & Boundaries

- Binding invariants: `INV-1 — معنای تحویل حواله‌ای، نه مصرف/نصب واقعی`; `INV-2 — عدم حدس مرجع مبهم یا نامنطبق`; `INV-3 — تولید همهٔ نمودارهای Web UI با Matplotlib`; `INV-4 — عدم تغییر فایل‌های Excel`.
- Must not change: فرمول KPI موجود، نگاشت تقویم شمسی، شمول دو سر بازه، گروه‌بندی مقدارها بر حسب واحد و رابط فارسی/RTL.
- Non-goal: دانلود نمودار، دستکاری تعاملی plot، تعریف KPI جدید و افزودن ابزار نمودار به MCP.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E01-REQ-04 | درخواست نمودار MTTR یا مصارف با fixture ثابت | PNG غیرخالی از Matplotlib و payload دامنهٔ همان فیلتر تولید شود | آزمون سرویس، امضای PNG و منشأ رسم Matplotlib |
| E01-REQ-04 | پاسخ موفق نمودار API | HTTP 200 با `image/png` و مرورگر تصویر همان فیلتر را نمایش دهد | آزمون قرارداد API و آزمون مرورگر |
| E01-REQ-04 | نمودار MTTR و رتبه‌بندی کارخانه/ناحیه | همهٔ نمودارهای جاری از PNG API باشند و عنوان، واحد و بازهٔ شمسی روشن بماند | آزمون UI/مرورگر برای هر نوع نمودار |
| E01-REQ-04 | بازهٔ معتبر بدون ردیف | پیام خالی دیده شود؛ تصویر شکسته یا نمودار قبلی نمایش داده نشود | آزمون API و حالت خالی UI |
| E01-REQ-04 | تاریخ/پارامتر نامعتبر یا خطای render | خطای کنترل‌شده و قابل‌فهم باشد و تصویر قبلی پاک شود | آزمون منفی API و مرورگر |
| E01-REQ-04 | دامنهٔ مسیرمانند یا markup در پارامتر | درخواست نامعتبر رد شود؛ دسترسی فایل یا اجرای markup رخ ندهد | آزمون اعتبارسنجی ورودی |
| INV-1, INV-2, INV-4 | تولید نمودار با fixture فقط‌خواندنی | مقدار حواله‌ای درست برچسب بخورد، نگاشت حدسی نشود و hash منبع ثابت بماند | assertion قرارداد و hash قبل/بعد |

Verify: API و Web UI را محلی اجرا کنید؛ روند MTTR و نمودارهای مصارف کارخانه/ناحیه را ببینید و در پاسخ شبکه برای هرکدام PNG متناظر با فیلتر جاری و نوع محتوای `image/png` را تأیید کنید.

- `src/api.py` — FastAPI exposes overview, analysis and consumption routes; add chart response adapters here without duplicating domain calculations.
- `src/analysis.py` — shared read-only services calculate MTTR and factory/area material rankings; chart series must preserve those outputs, date scope and unit grouping.
- `web/src/App.tsx` — existing MTTR trend and factory/area consumption rankings use browser-rendered CSS bars; replace these chart surfaces with the matching API PNG while retaining labels and loading/empty/error states.
- `web/package.json` — `build` and `lint` are the frontend verification scripts.
- `pyproject.toml` — add Matplotlib as a runtime dependency; use a headless backend for server-side rendering/tests.
- `tests/test_api.py`, `tests/test_consumption_ui_api.py` — extend API fixtures for chart bytes, MIME type, validation, empty/error behavior and unchanged source hashes; check available browser-test infrastructure before adding dependencies.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E01-REQ-04 | درخواست نمودار MTTR یا مصارف با fixture ثابت | PNG غیرخالی از Matplotlib و payload دامنهٔ همان فیلتر تولید شود | آزمون سرویس، امضای PNG و منشأ رسم Matplotlib |
| E01-REQ-04 | پاسخ موفق نمودار API | HTTP 200 با `image/png` و مرورگر تصویر همان فیلتر را نمایش دهد | آزمون قرارداد API و آزمون مرورگر |
| E01-REQ-04 | نمودار MTTR و رتبه‌بندی کارخانه/ناحیه | همهٔ نمودارهای جاری از PNG API باشند و عنوان، واحد و بازهٔ شمسی روشن بماند | آزمون UI/مرورگر برای هر نوع نمودار |
| E01-REQ-04 | بازهٔ معتبر بدون ردیف | پیام خالی دیده شود؛ تصویر شکسته یا نمودار قبلی نمایش داده نشود | آزمون API و حالت خالی UI |
| E01-REQ-04 | تاریخ/پارامتر نامعتبر یا خطای render | خطای کنترل‌شده و قابل‌فهم باشد و تصویر قبلی پاک شود | آزمون منفی API و مرورگر |
| E01-REQ-04 | دامنهٔ مسیرمانند یا markup در پارامتر | درخواست نامعتبر رد شود؛ دسترسی فایل یا اجرای markup رخ ندهد | آزمون اعتبارسنجی ورودی |
| INV-1, INV-2, INV-4 | تولید نمودار با fixture فقط‌خواندنی | مقدار حواله‌ای درست برچسب بخورد، نگاشت حدسی نشود و hash منبع ثابت بماند | assertion قرارداد و hash قبل/بعد |

Verify: API و Web UI را محلی اجرا کنید؛ روند MTTR و نمودارهای مصارف کارخانه/ناحیه را ببینید و در پاسخ شبکه برای هرکدام PNG متناظر با فیلتر جاری و نوع محتوای `image/png` را تأیید کنید.

## References

- parent — `_bmad-output/initiative-stabilize-and-accept/tickets/epic-integrate-and-accept/epic-integrate-and-accept.md`, Requirements and INV-3
- requirements — `docs/REQUIREMENTS.md`, FR-05, FR-07, FR-14
- architecture — `docs/ARCHITECTURE.md`, API and Web UI
- API contract — `docs/MCP.md`, consumption reports and read-only constraints
- UI — `web/src/App.tsx`

## Notes

- Open question: قالب خروجی وب (برای نمونه PNG با پاسخ مستقیم، یا قالب مناسب دیگر) و نیاز به دانلود/تعامل با نمودار باید با قیود کاربر/محیط نهایی شود.
- Open question: آیا دامنهٔ الزام Matplotlib فقط نمودارهای گزارش مصارف کارخانه/ناحیه است یا نمودار روند MTTR موجود را نیز شامل می‌شود؟ FR-07 دامنه را کلی نوشته است؛ تایید محصول لازم است.
