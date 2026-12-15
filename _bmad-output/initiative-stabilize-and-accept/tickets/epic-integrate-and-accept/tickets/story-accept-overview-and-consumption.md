---
tracker_id: ""
id: 1
type: story
title: "پذیرش جریان نمای کلی و مصارف در مرورگر"
parent: "epic-integrate-and-accept"
covers: ["E01-REQ-01", "E01-REQ-02", "E01-REQ-03", "E01-REQ-04", "E01-REQ-06"]
okrs: []
invariants: ["INV-1", "INV-2", "INV-3", "INV-4"]
context: ["README.md", "docs/REQUIREMENTS.md", "docs/ARCHITECTURE.md", "web/src/App.tsx", "src/api.py", "src/analysis.py"]
after: []
refined: false
hitl: false
risk: high
---

# پذیرش جریان نمای کلی و مصارف در مرورگر

## Description

کاربر جریان‌های اصلی نمای کلی و مصارف را با fixture تکرارپذیر و snapshot واقعی تا نمایش نتیجه در مرورگر انجام می‌دهد؛ آزمون پذیرش خطاهای مسیر و نمودارهای Matplotlib را می‌سنجد.

## Requirements

- **E01-REQ-01 — نمای کلی و مصارف:** WHEN کاربر فیلترهای مستند را اعمال می‌کند, THEN Web UI shall خلاصه و گزارش همان بازه و سطح را نمایش دهد.
- **E01-REQ-02 — خطای قابل‌فهم:** IF درخواست شکست بخورد یا دادهٔ آن خالی باشد, THEN Web UI shall وضعیت خطا یا خالی را آشکار کند.
- **E01-REQ-03 — پذیرش تکرارپذیر و واقعی:** WHEN مسیر پذیرش اجرا می‌شود, THEN تیم shall fixture ثابت و snapshot واقعی را جداگانه ارزیابی کند.
- **E01-REQ-04 — Matplotlib در وب:** WHEN Web UI نمودار نشان می‌دهد, THEN API shall نمودارهای ارائه‌شده را با Matplotlib تولید کند.
- **E01-REQ-06 — فقط‌خواندنی:** WHEN API یا MCP گزارش می‌دهد, THEN سرویس shall فایل‌های Excel منبع را بدون تغییر نگه دارد.

## Invariants & Boundaries

- Binding invariants: `INV-1` (معنای تحویل), `INV-2` (عدم حدس مرجع), `INV-3` (نمودار Matplotlib), `INV-4` (منبع فقط‌خواندنی)
- Must not change: معنای `IssuedQty`، قرارداد تاریخ شمسی، فرمول‌های مصوب موجود و فایل‌های دادهٔ منبع.
- Must not change: خروجی‌های API/MCP فعلی جز تغییراتی که برای نمودار Matplotlib پذیرفته‌شده لازم‌اند.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E01-REQ-01 | اجرای API/UI طبق README با fixture و فیلتر معتبر | نمای کلی و گزارش سطح انتخابی در مرورگر با دادهٔ همان فیلتر دیده شود | آزمون مرورگری تکرارپذیر با بررسی درخواست/پاسخ |
| E01-REQ-01 | انتخاب بازهٔ شمسی معتبر و هر چهار سطح مصارف | نمودار کارخانه/ناحیه یا جدول تجهیز/دستورکار با خروجی متناظر دیده شود | تست مرورگر و assertion برای هر سطح |
| E01-REQ-02 | پاسخ خالی و پاسخ خطای کنترل‌شده | رابط پیام خالی/خطا نشان دهد و دادهٔ قبلی را نتیجهٔ جدید معرفی نکند | تست حالت خالی و مسیر منفی |
| E01-REQ-03 | fixture ثابت و snapshot واقعی مجزا | هر دو آزمون اجرا و نتیجهٔ هرکدام قابل‌ردیابی باشد | اجرای test suite و smoke test مستقل |
| E01-REQ-04 | نمودار روند MTTR و نمودارهای مصارف | نمودارهای آزموده‌شده از Matplotlib آمده و در UI قابل مشاهده باشند | بررسی پاسخ API، نوع محتوا، منبع تولید و assertion مرورگر |
| E01-REQ-06 | اجرای API/MCP روی ورودی‌ها | فایل‌های Excel منبع بدون تغییر باشند | hash قبل/بعد |
| INV-1, INV-2 | دادهٔ نامنطبق در گزارش مواد/مکان | معنای تحویل حفظ و انتساب حدسی رخ ندهد | آزمون قرارداد و fixture نامنطبق |

Verify: از checkout تمیز فرمان‌های README اجرا شوند؛ آزمون fixture و smoke test جداگانهٔ snapshot واقعی نمای کلی و هر چهار سطح مصارف را در مرورگر بررسی کنند و منشأ Matplotlib نمودارهای مصرف و روند MTTR را اثبات کنند.

## References

- parent — `_bmad-output/initiative-stabilize-and-accept/tickets/epic-integrate-and-accept/epic-integrate-and-accept.md`, Requirements and Invariants
- requirements — `docs/REQUIREMENTS.md`, FR-05, FR-07, FR-14 and verification criteria
- architecture — `docs/ARCHITECTURE.md`, API and Web UI
- run instructions — `README.md`, Web UI/API

## Notes

- Decision: 2026-12-15 — پذیرش از fixture تکرارپذیر به‌علاوهٔ smoke test مجزا بر snapshot واقعی استفاده می‌کند.
- Decision: 2026-12-15 — Matplotlib برای همهٔ نمودارهای Web UI از جمله روند MTTR الزامی است.
- Decision: 2026-12-15 — پذیرش MCP هر دو transport مستندشدهٔ stdio و HTTP محلی را پوشش می‌دهد.
