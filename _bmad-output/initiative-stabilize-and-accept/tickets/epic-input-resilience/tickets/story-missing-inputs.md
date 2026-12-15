---
tracker_id: ""
id: 1
type: story
title: "مدیریت خطاهای فایل گمشده و مسیر نامعتبر"
parent: "epic-input-resilience"
covers: []
okrs: []
invariants: ["INV-2", "INV-4"]
context: ["src/pelletpulse_excel.py", "src/data_config.py", "src/analysis.py", "src/api.py", "src/server.py", "docs/ARCHITECTURE.md"]
after: []
refined: false
hitl: false
risk: high
---

# مدیریت خطاهای فایل گمشده و مسیر نامعتبر

## Description

API و MCP برای فایل ضروری گمشده یا مسیر نامعتبر پاسخ کنترل‌شده می‌دهند. کاربر می‌تواند منبع معیوب را از پیام تشخیص دهد، بدون crash خام یا استفاده از دادهٔ ناقص.

## Requirements

- **E02-REQ-01 — خطای فایل:** IF فایل workbook ضروری وجود نداشته باشد, THEN سرویس shall خطای دامنه‌ای قابل‌فهم با نام فایل برگرداند.
- **E02-REQ-02 — مسیر نامعتبر:** IF مسیر ورودی خارج از محدودهٔ مجاز یا نامعتبر باشد, THEN loader shall از خواندن ناخواسته جلوگیری کند.
- **E02-REQ-03 — adapterها:** WHEN خطای loader رخ دهد, THEN API و MCP shall آن را مطابق قرارداد adapter خود بازنمایی کنند.
- **E02-REQ-04 — عدم تغییر:** WHEN مسیر خطا طی می‌شود, THEN هیچ فایل منبع shall تغییر نکند.

## Invariants & Boundaries

- Binding invariants: `INV-2`, `INV-4`
- Must not change: پاسخ‌های موفق ورودی معتبر و مسیرهای فایل پیکربندی‌شدهٔ فعلی.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E02-REQ-01 | حذف/مسیر fixture ضروری | خطای قابل‌فهم شامل منبع گمشده | unit/domain/API tests |
| E02-REQ-02 | مسیر نامعتبر یا خارج از محدوده | رد امن، بدون خواندن فایل دلخواه | tests با tmp path و assertion |
| E02-REQ-03 | همان خطا از API و MCP | HTTP status/body و MCP error مطابق قرارداد، بدون traceback خام | adapter tests/smoke tests |
| E02-REQ-04 | hash منابع قبل/بعد | hash برابر باقی بماند | ثبت hash در test harness |

Verify: اجرای pytest برای سناریوهای منفی فایل و بررسی پیام کنترل‌شده در API/MCP بدون تغییر ورودی.

## References

- parent — `_bmad-output/initiative-stabilize-and-accept/tickets/epic-input-resilience/epic-input-resilience.md`, Requirements
- loader — `src/pelletpulse_excel.py`, `src/data_config.py`
- adapters — `src/api.py`, `src/server.py`
- architecture — `docs/ARCHITECTURE.md`, workbook loading
