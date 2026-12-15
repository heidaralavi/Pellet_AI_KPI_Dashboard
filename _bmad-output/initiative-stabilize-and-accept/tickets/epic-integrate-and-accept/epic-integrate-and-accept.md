---
type: epic
title: "یکپارچه‌سازی و پذیرش مسیرهای اصلی"
parent: "initiative-stabilize-and-accept"
covers: ["CAP-1"]
okrs: []
invariants: ["INV-1", "INV-2", "INV-3", "INV-4"]
sources:
  - docs/REQUIREMENTS.md
  - docs/ARCHITECTURE.md
  - docs/PROJECT.md
  - README.md
companions: []
after: []
refined: false
risk: high
---

# یکپارچه‌سازی و پذیرش مسیرهای اصلی

## Description

کاربر جریان‌های اصلی نمای کلی و مصارف را از رابط وب تا دادهٔ دامنه در اجرای مستندشده به‌درستی انجام می‌دهد و نمودارهای مقرر را از خروجی Matplotlib در Web UI می‌بیند.

## Outcome

کاربران محلی بتوانند سناریوهای اصلی محصول را از UI اجرا کنند و نمودارهای کاربردی با Matplotlib تولید و نمایش داده شوند.

## OKRs

| ID | Measure | Baseline | Passable | Good | Excellent | How Measured | Owning Stories |
| --- | --- | --- | --- | --- | --- | --- | --- |

## Requirements

- **E01-REQ-01 — نمای کلی و مصارف:** WHEN کاربر فیلترهای مستند را اعمال می‌کند, THEN Web UI shall خلاصه و گزارش همان بازه و سطح را نمایش دهد.
- **E01-REQ-02 — خطا و دادهٔ خالی:** IF درخواست شکست بخورد یا دادهٔ آن خالی باشد, THEN UI shall پیام وضعیت روشن نشان دهد.
- **E01-REQ-03 — پذیرش:** WHEN جریان اصلی بررسی می‌شود, THEN تیم shall fixture تکرارپذیر و snapshot واقعی را جداگانه بیازماید.
- **E01-REQ-04 — نمودارهای وب:** WHEN UI نمودار نشان می‌دهد, THEN API shall نمودار را با Matplotlib تولید و برای مرورگر ارائه کند.
- **E01-REQ-05 — MCP:** WHEN کلاینت در stdio یا HTTP محلی وصل شود, THEN سرور shall handshake کند و ابزار منتخب را اجرا کند.
- **E01-REQ-06 — فقط‌خواندنی:** WHEN API یا MCP داده می‌خواند, THEN سرویس shall فایل‌های منبع را تغییر ندهد.

## Requirements

- **E01-REQ-01 — نمای کلی و مصارف:** WHEN کاربر فیلترهای مستند را اعمال می‌کند, THEN Web UI shall خلاصه و گزارش همان بازه و سطح را نمایش دهد.
- **E01-REQ-02 — خطا و دادهٔ خالی:** IF درخواست شکست بخورد یا دادهٔ آن خالی باشد, THEN UI shall پیام وضعیت روشن نشان دهد.
- **E01-REQ-03 — پذیرش:** WHEN جریان اصلی بررسی می‌شود, THEN تیم shall fixture تکرارپذیر و snapshot واقعی را جداگانه بیازماید.
- **E01-REQ-04 — نمودارهای وب:** WHEN UI نمودار نشان می‌دهد, THEN API shall نمودار را با Matplotlib تولید و برای مرورگر ارائه کند.
- **E01-REQ-05 — MCP:** WHEN کلاینت در stdio یا HTTP محلی وصل شود, THEN سرور shall handshake کند و ابزار منتخب را اجرا کند.
- **E01-REQ-06 — فقط‌خواندنی:** WHEN API یا MCP داده می‌خواند, THEN سرویس shall فایل‌های منبع را تغییر ندهد.

## Requirements

- **E01-REQ-01 — نمای کلی و مصارف:** WHEN کاربر فیلترهای مستند را اعمال می‌کند, THEN Web UI shall خلاصه و گزارش همان بازه و سطح را نمایش دهد.
- **E01-REQ-02 — خطا و دادهٔ خالی:** IF درخواست شکست بخورد یا دادهٔ آن خالی باشد, THEN UI shall پیام وضعیت روشن نشان دهد.
- **E01-REQ-03 — پذیرش:** WHEN جریان اصلی بررسی می‌شود, THEN تیم shall fixture تکرارپذیر و snapshot واقعی را جداگانه بیازماید.
- **E01-REQ-04 — نمودارهای وب:** WHEN UI نمودار نشان می‌دهد, THEN API shall نمودار را با Matplotlib تولید و برای مرورگر ارائه کند.
- **E01-REQ-05 — MCP:** WHEN کلاینت در stdio یا HTTP محلی وصل شود, THEN سرور shall handshake کند و ابزار منتخب را اجرا کند.
- **E01-REQ-06 — فقط‌خواندنی:** WHEN API یا MCP داده می‌خواند, THEN سرویس shall فایل‌های منبع را تغییر ندهد.

## Story Coverage Matrix

| Story | Chunky Vertical Slice | Requirements Covered | Binding Invariants | OKRs Moved |
| --- | --- | --- | --- | --- |
| **S1** | پذیرش UI و چهار سطح مصارف با fixture/snapshot | E01-REQ-01, E01-REQ-02, E01-REQ-03, E01-REQ-06 | INV-1, INV-2, INV-4 | |
| **S2** | تولید و نمایش نمودارهای UI با Matplotlib، شامل MTTR و مصارف | E01-REQ-04 | INV-1, INV-2, INV-3, INV-4 | |
| **S3** | آزمون MCP در stdio و HTTP محلی | E01-REQ-05 | INV-1, INV-2, INV-4 | |

## Invariants

- **INV-1 — معنای تحویل:** سرویس shall مقدار `IssuedQty` را تحویل حواله‌ای بنامد و آن را مصرف یا نصب واقعی تلقی نکند.
- **INV-2 — عدم حدس مرجع:** IF دادهٔ مکان یا قلم نامعتبر یا مبهم باشد, THEN سرویس shall انتساب حدسی انجام ندهد.
- **INV-3 — نمودار Matplotlib:** Web UI shall همهٔ نمودارهای موردنیاز این epic را از خروجی Matplotlib نمایش دهد.
- **INV-4 — منبع فقط‌خواندنی:** API و MCP shall فایل‌های Excel ورودی را تغییر ندهند.

## Done when

- جریان‌های نمای کلی و مصارف با fixture تکرارپذیر و snapshot واقعی جداگانه در مرورگر اجرا شوند.
- نمودارهای Web UI، از جمله روند MTTR و نمودارهای مصارف، با Matplotlib تولید و در مرورگر دیده شوند.
- MCP روی stdio و HTTP محلی smoke-test شود؛ منابع Excel بدون تغییر بمانند.
- Python tests، frontend build/lint و آزمون end-to-end مربوط موفق باشند.

## Done when

- جریان‌های نمای کلی و مصارف با fixture تکرارپذیر و snapshot واقعی جداگانه در مرورگر اجرا شوند.
- نمودارهای Web UI، از جمله روند MTTR و نمودارهای مصارف، با Matplotlib تولید و در مرورگر دیده شوند.
- MCP روی stdio و HTTP محلی smoke-test شود؛ منابع Excel بدون تغییر بمانند.
- Python tests، frontend build/lint و آزمون end-to-end مربوط موفق باشند.

## Boundaries

- Non-goal: افزودن KPI جدید یا تصمیم‌گیری دربارهٔ فرمول KPIهای باز.
- Non-goal: تغییر معنای `IssuedQty` یا انتساب حدسی داده.
- Non-goal: انتشار عمومی، دسترسی شبکه‌ای یا احراز هویت.
- Touch point: `src/analysis.py`, `src/api.py`, `src/server.py` — منطق دامنه و adapterها؛ owner: این epic.
- Touch point: `web/src/` — رابط کاربر و نمایش نمودارها؛ owner: این epic.

## References

- parent — `_bmad-output/initiative-stabilize-and-accept/initiative-stabilize-and-accept.md`, section Capabilities and Invariants
- requirements — `docs/REQUIREMENTS.md`, FR-05, FR-07, FR-08, FR-14 and verification criteria
- architecture — `docs/ARCHITECTURE.md`, API, Web UI and open items
- run instructions — `README.md`, installation, Web UI/API and MCP execution
- project — `docs/PROJECT.md`, scope and current output

## Notes

- Decision: 2026-12-15 — معیار پذیرش fixture ثابت و تکرارپذیر به‌علاوهٔ smoke test مجزا با snapshot واقعی است.
- Decision: 2026-12-15 — Matplotlib برای همهٔ نمودارهای Web UI از جمله روند MTTR الزامی است.
- Decision: 2026-12-15 — پذیرش MCP هر دو transport مستندشدهٔ stdio و HTTP محلی را می‌آزماید.
