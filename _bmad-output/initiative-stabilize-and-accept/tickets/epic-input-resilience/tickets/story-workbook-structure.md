---
tracker_id: ""
id: 2
type: story
title: "کنترل workbook خراب و ساختار ناسازگار"
parent: "epic-input-resilience"
covers: []
okrs: []
invariants: ["INV-2", "INV-4"]
context: ["src/pelletpulse_excel.py", "tests/test_pelletpulse_excel.py", "docs/REQUIREMENTS.md", "docs/ARCHITECTURE.md"]
after: [1]
refined: false
hitl: false
risk: high
---

# کنترل workbook خراب و ساختار ناسازگار

## Description

Workbook خراب، شیت یا ستون ضروری مفقود و سرستون تکراری/خالی در ورودی‌ها به‌صورت صریح تشخیص داده می‌شود. مصرف‌کننده پاسخ کنترل‌شده می‌گیرد و فایل منبع تغییر نمی‌کند.

## Requirements

- **E02-REQ-01 — workbook خراب:** IF workbook قابل‌خواندن نباشد, THEN loader shall خطای قابل‌فهم تولید کند.
- **E02-REQ-02 — ساختار ضروری مفقود:** IF شیت یا ستون ضروری موجود نباشد, THEN سرویس shall نام بخش مفقود را در خطا مشخص کند.
- **E02-REQ-03 — سرستون تکراری/خالی:** WHEN ورودی دارای سرستون تکراری یا خالی است, THEN reader shall آن‌ها را طبق قرارداد نام‌گذاری پایدار و بدون حذف ستون بخواند.
- **E02-REQ-04 — منبع دست‌نخورده:** WHEN ورودی ناسازگار پردازش می‌شود, THEN reader shall فایل منبع را تغییر ندهد.

## Invariants & Boundaries

- Binding invariants: `INV-2`, `INV-4`
- Must not change: ترتیب ستون‌ها و داده‌ها و قرارداد حفظ سرستون اصلی ثبت‌شده در `DataFrame.attrs`.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E02-REQ-01 | بایت‌های فایل غیر workbook یا workbook خراب | exception/domain error شناخته‌شده، بدون crash غیرقابل‌تفسیر | unit tests |
| E02-REQ-02 | fixture با sheet/header لازم حذف‌شده | خطا شامل نام sheet/header | analysis/API tests |
| E02-REQ-03 | duplicate و empty headers | نام‌های یکتا و پایدار؛ تمام داده/ستون‌ها حفظ شوند | `tests/test_pelletpulse_excel.py` |
| E02-REQ-04 | hash ورودی قبل/بعد | مقدار برابر | fixture hash assertion |

Verify: اجرای تست‌های reader و endpointهای منتخب روی fixtureهای سالم و خراب؛ همهٔ خطاها مستند و ورودی‌ها ثابت بمانند.

## References

- parent — `_bmad-output/initiative-stabilize-and-accept/tickets/epic-input-resilience/epic-input-resilience.md`, Requirements
- requirement — `docs/REQUIREMENTS.md`, FR-11
- implementation/tests — `src/pelletpulse_excel.py`, `tests/test_pelletpulse_excel.py`
- architecture — `docs/ARCHITECTURE.md`, workbook cache and reader
