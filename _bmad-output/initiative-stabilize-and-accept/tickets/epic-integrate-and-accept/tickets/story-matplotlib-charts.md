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
refined: true
hitl: false
risk: high
---

# نمودارهای مصارف و MTTR با Matplotlib

## Description

کاربر نمودارهای جاری نمای کلی و مصارف را در مرورگر به‌صورت PNG تولیدشده با Matplotlib و متناسب با فیلتر فعال می‌بیند. دانلود جداگانه و تغییر فرمول‌های دامنه‌ای خارج از این Story است.

## Requirements

- **E01-REQ-04 — تولید Matplotlib:** WHEN رابط وب نمودار پشتیبانی‌شده‌ای درخواست می‌کند, THEN API shall آن را از دادهٔ همان فیلتر با Matplotlib render کند.
- **E01-REQ-04 — پاسخ PNG:** WHEN تولید نمودار موفق است, THEN API shall پاسخ PNG با content type برابر `image/png` برگرداند.
- **E01-REQ-04 — نمایش نمودار:** WHEN UI پاسخ PNG می‌گیرد, THEN UI shall تصویر را برای فیلتر فعال و نوع نمودار متناظر نشان دهد.
- **E01-REQ-04 — پوشش جاری:** WHEN UI روند MTTR یا رتبه‌بندی تحویل کارخانه/ناحیه را نمایش می‌دهد, THEN تصویر shall از endpoint نمودار Matplotlib متناظر بیاید.
- **E01-REQ-04 — بازهٔ خالی:** IF بازهٔ معتبر نتیجه‌ای برای نمودار ندارد, THEN API shall پاسخ خالی مستند بدهد.
- **E01-REQ-04 — حالت خالی UI:** IF API دادهٔ نمودار برنمی‌گرداند, THEN UI shall پیام خالی روشن نشان دهد و تصویر شکسته نسازد.
- **E01-REQ-04 — خطای ورودی/تولید:** IF تاریخ نامعتبر است یا render شکست می‌خورد, THEN API shall خطای کنترل‌شده برگرداند.
- **E01-REQ-04 — خطای UI:** IF درخواست نمودار ناموفق است, THEN UI shall پیام خطا نشان دهد و تصویر قبلی را به‌عنوان پاسخ جاری نگه ندارد.
- **E01-REQ-04 — ورودی محدود:** IF پارامتر نمودار پشتیبانی‌نشده است, THEN API shall درخواست را رد کند و ورودی را مسیر فایل تفسیر نکند.

## Invariants & Boundaries

- Binding invariants: `INV-1 — مقدار حواله‌ای تحویل است نه مصرف/نصب واقعی`; `INV-2 — مرجع مبهم یا نامنطبق حدس زده نمی‌شود`; `INV-3 — همهٔ نمودارهای Web UI با Matplotlib تولید می‌شوند`; `INV-4 — فایل‌های Excel تغییر نمی‌کنند`.
- Must not change: فرمول KPI موجود، نگاشت تقویم شمسی، شمول دو سر بازه، گروه‌بندی مقدار بر حسب واحد و رابط فارسی/RTL.
- Non-goal: دانلود نمودار، دستکاری تعاملی plot، تعریف KPI جدید و افزودن ابزار نمودار MCP.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E01-REQ-04 | دادهٔ fixture برای MTTR یا رتبه‌بندی مصرف | PNG غیرخالی از مسیر Matplotlib و مطابق payload فیلترشده باشد | آزمون سرویس و بررسی امضای PNG |
| E01-REQ-04 | درخواست API موفق | HTTP 200 و content type برابر `image/png` باشد | آزمون قراردادی API |
| E01-REQ-04 | نمای کلی و نمودار کارخانه/ناحیه | تصویر متناظر با فیلتر به UI متصل باشد؛ عنوان، واحد و بازهٔ شمسی حفظ شوند | assertion رندر فرانت‌اند روی URL تصویر و آزمون پاسخ API |
| E01-REQ-04 | بازهٔ معتبر بدون داده | پاسخ خالی مستند و حالت خالی UI دیده شود؛ تصویر شکسته/قدیمی وجود نداشته باشد | آزمون API و UI با fixture خالی |
| E01-REQ-04 | تاریخ نامعتبر یا خطای Matplotlib | خطای کنترل‌شده و پیام قابل‌فهم بدون تصویر قبلی دیده شود | آزمون منفی API و assertion حالت UI |
| E01-REQ-04 | پارامتر نامعتبر/path-like | درخواست رد شود و ورودی به مسیر فایل تبدیل نشود | آزمون اعتبارسنجی API |
| INV-1, INV-2, INV-4 | نمودار مصرف با fixture و snapshot | معنا و واحد داده حفظ شود، نگاشت حدسی رخ ندهد و hash منابع ثابت بماند | assertion قرارداد و hash قبل/بعد |

Verify: API و Vite را محلی اجرا کنید؛ روند MTTR و نمودارهای کارخانه/ناحیه را ببینید و بررسی کنید هر تصویر از پاسخ PNG همان فیلتر بارگیری شده است.

## References

- parent — `_bmad-output/initiative-stabilize-and-accept/tickets/epic-integrate-and-accept/epic-integrate-and-accept.md`, E01-REQ-04 and INV-3
- requirements — `docs/REQUIREMENTS.md`, FR-05, FR-07, FR-14
- architecture — `docs/ARCHITECTURE.md`, API and Web UI
- data contract — `docs/DECISIONS.md`, D-014, D-016, D-020–D-026
- implementation context — `src/api.py`, `src/analysis.py`, `web/src/App.tsx`

## Notes

- Decision: 2026-12-15 — خروجی PNG مستقیماً در UI نمایش داده می‌شود؛ دانلود جداگانه در دامنه نیست.
- Decision: 2026-12-15 — همهٔ نمودارهای Web UI شامل روند MTTR و نمودارهای رتبه‌بندی کارخانه/ناحیه هستند.
- Decision: 2026-12-15 — فایل‌های Excel موجود در `data/` برای smoke acceptance فقط خوانده می‌شوند؛ hash قبل/بعد باید ثابت بماند.
- Decision: 2026-12-15 — harness مستقل مرورگر اضافه نمی‌شود؛ assertion اتصال تصویر/API و آزمون‌های API/image کافی است.
- Risk: High — نمودار نادرست می‌تواند شاخص‌های کاربر را گمراه کند؛ آزمون snapshot و پوشش انواع نمودار فراتر از unit tests لازم است.
