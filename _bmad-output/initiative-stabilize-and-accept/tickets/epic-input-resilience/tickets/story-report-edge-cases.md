---
tracker_id: ""
id: 3
type: story
title: "آزمون رفرنس‌های نامعتبر و ورودی‌های مرزی گزارش‌ها"
parent: "epic-input-resilience"
covers: []
okrs: []
invariants: ["INV-1", "INV-2", "INV-4"]
context: ["src/analysis.py", "src/api.py", "src/server.py", "docs/DECISIONS.md", "docs/MCP.md"]
after: [2]
refined: false
hitl: false
risk: medium
---

# آزمون رفرنس‌های نامعتبر و ورودی‌های مرزی گزارش‌ها

## Description

تاریخ خارج از تقویم، شناسهٔ ناشناخته/مبهم و رفرنس نامنطبق در گزارش‌های اصلی با پاسخ قابل‌فهم مدیریت می‌شود. مقدار تهی از صفر واقعی قابل‌تمایز می‌ماند.

## Requirements

- **E02-REQ-01 — تاریخ نامعتبر:** IF تاریخ درخواست در تقویم پروژه وجود نداشته باشد, THEN سرویس shall خطای اعتبارسنجی مشخص برگرداند.
- **E02-REQ-02 — رفرنس نامنطبق:** IF شناسهٔ مرجع ناموجود، مبهم یا متعلق به خانوادهٔ دیگر باشد, THEN سرویس shall آن را بی‌صدا معتبر تلقی نکند.
- **E02-REQ-03 — null/zero:** WHEN مقدار عددی خالی یا صفر باشد, THEN گزارش shall null و صفر را جداگانه حفظ کند.
- **E02-REQ-04 — واحد مواد:** WHEN مقدارهای مواد واحد متفاوت دارند, THEN رتبه‌بندی shall آن‌ها را با هم جمع نکند.

## Invariants & Boundaries

- Binding invariants: `INV-1`, `INV-2`, `INV-4`
- Must not change: قراردادهای تاریخ inclusive و تاریخ شمسی، قواعد اتصال D-016 و D-020 تا D-026.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E02-REQ-01 | تاریخ خارج از مرجع تقویم | خطای اعتبارسنجی قابل‌فهم در API/domain | unit/API test |
| E02-REQ-02 | شناسهٔ ناموجود/مبهم/خانوادهٔ دیگر | error یا unresolved-reference field طبق قرارداد موجود | domain/API/MCP tests |
| E02-REQ-03 | null در برابر 0 | JSON مقدار null و صفر را متفاوت بازنمایی کند | serialization tests |
| E02-REQ-04 | دو واحد برای یک قطعه | دو ردیف مستقل در رتبه‌بندی | material-report test |

Verify: pytest برای مرزهای تاریخ/رفرنس/مقدار اجرا شود و قرارداد API و MCP با سرویس دامنهٔ مشترک سازگار بماند.

## References

- parent — `_bmad-output/initiative-stabilize-and-accept/tickets/epic-input-resilience/epic-input-resilience.md`, Requirements
- rules — `docs/DECISIONS.md`, D-016, D-020–D-026
- contracts — `docs/REQUIREMENTS.md`, data rules; `docs/MCP.md`, date/material rules
- implementation — `src/analysis.py`, `src/api.py`, `src/server.py`
