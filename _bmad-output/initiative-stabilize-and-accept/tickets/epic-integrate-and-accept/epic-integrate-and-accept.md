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
refined: true
risk: high
---

# یکپارچه‌سازی و پذیرش مسیرهای اصلی

## Description

کاربران محلی جریان‌های اصلی نمای کلی و مصارف را در اجرای مستندشده به‌درستی انجام می‌دهند؛ نمودارهای Web UI با Matplotlib تولید و در مرورگر نمایش داده می‌شوند.

## Outcome

نسخهٔ جاری از مسیر UI، API و MCP به‌شکل قابل‌تکرار پذیرفته می‌شود و نمودارهای مصوب وب با Matplotlib تولید می‌شوند.

## OKRs

| ID | Measure | Baseline | Passable | Good | Excellent | How Measured | Owning Stories |
| --- | --- | --- | --- | --- | --- | --- | --- |

## Requirements

- **E01-REQ-01 — نمای کلی و مصارف:** WHEN کاربر فیلترهای مستند را اعمال می‌کند, THEN Web UI shall خلاصه و گزارش همان بازه و سطح را نمایش دهد.
- **E01-REQ-02 — حالت ناموفق:** IF درخواست شکست بخورد یا دادهٔ آن خالی باشد, THEN UI shall وضعیت خطا یا خالی را آشکار کند.
- **E01-REQ-03 — پذیرش دوگانه:** WHEN جریان اصلی بررسی می‌شود, THEN تیم shall fixture تکرارپذیر و snapshot واقعی را جداگانه بیازماید.
- **E01-REQ-04 — نمودارهای وب:** WHEN UI نمودار نشان می‌دهد, THEN API shall نمودار را با Matplotlib تولید و برای مرورگر ارائه کند.
- **E01-REQ-05 — MCP:** WHEN کلاینت در stdio یا HTTP محلی وصل می‌شود, THEN MCP server shall handshake کرده و ابزار منتخب را اجرا کند.
- **E01-REQ-06 — فقط‌خواندنی:** WHEN API یا MCP گزارش تولید می‌کند, THEN سرویس shall فایل‌های Excel منبع را تغییر ندهد.

## Invariants

## Story Coverage Matrix

| Story | Chunky Vertical Slice | Requirements Covered | Binding Invariants | OKRs Moved |
| --- | --- | --- | --- | --- |
| **S1** | پذیرش نمای کلی و چهار سطح مصارف، شامل حالت خالی/خطا، fixture و snapshot واقعی | E01-REQ-01, E01-REQ-02, E01-REQ-03, E01-REQ-06 | INV-1, INV-2, INV-4 | |
| **S2** | تولید و نمایش همهٔ نمودارهای Web UI با Matplotlib، شامل MTTR و مصارف | E01-REQ-04 | INV-1, INV-2, INV-3, INV-4 | |
| **S3** | پذیرش اتصال MCP و ابزار منتخب در stdio و HTTP محلی | E01-REQ-05 | INV-1, INV-2, INV-4 | |

## Invariants
## Invariants

- **INV-1 — معنای تحویل:** سرویس shall مقدار `IssuedQty` را تحویل حواله‌ای بنامد، نه مصرف یا نصب واقعی.
- **INV-2 — عدم حدس مرجع:** IF مرجع مکانی یا قلم نامعتبر/مبهم باشد, THEN سرویس shall انتساب حدسی انجام ندهد.
- **INV-3 — نمودار Matplotlib:** WHEN Web UI نمودار نشان می‌دهد, THEN API shall آن را با Matplotlib تولید کند.
- **INV-4 — ورودی فقط‌خواندنی:** API و MCP shall فایل‌های Excel ورودی را تغییر ندهند.

## Done when

- جریان نمای کلی و چهار سطح مصارف با fixture تکرارپذیر و snapshot واقعی جداگانه در مرورگر پذیرفته شود.
- همهٔ نمودارهای Web UI از جمله روند MTTR با Matplotlib تولید و در مرورگر دیده شوند.
- MCP در stdio و HTTP محلی handshake و ابزار منتخب را smoke-test کند؛ فایل‌های منبع ثابت بمانند.
- Python tests، frontend build/lint و آزمون end-to-end پذیرش موفق باشند.

## Boundaries

- Non-goal: افزودن KPI جدید یا تصمیم‌گیری دربارهٔ فرمول KPIهای باز.
- Non-goal: تغییر معنای `IssuedQty` یا انتساب حدسی داده.
- Non-goal: انتشار عمومی، دسترسی شبکه‌ای یا احراز هویت.
- Touch point: `src/analysis.py`, `src/api.py`, `src/server.py` — منطق دامنه و adapterها؛ owner: این epic.
- Touch point: `web/src/` — جریان UI و نمودارهای Matplotlib؛ owner: این epic.

## References

- parent — `_bmad-output/initiative-stabilize-and-accept/initiative-stabilize-and-accept.md`, Capabilities and Invariants
- requirements — `docs/REQUIREMENTS.md`, FR-05, FR-07, FR-08, FR-14 and verification criteria
- architecture — `docs/ARCHITECTURE.md`, API and Web UI
- run instructions — `README.md`, Web UI/API and MCP execution
- project — `docs/PROJECT.md`, scope and open issues

## Notes

- Decision: 2026-12-15 — پذیرش شامل fixture ثابت و smoke test مجزا روی snapshot واقعی است.
- Decision: 2026-12-15 — Matplotlib برای همهٔ نمودارهای Web UI، از جمله روند MTTR، الزامی است.
- Decision: 2026-12-15 — MCP در stdio و HTTP محلی آزموده می‌شود.
- Decision: 2026-12-15 — Storyها به ترتیب S1 سپس S2/S3 اجرا می‌شوند؛ S2 و S3 هر دو به پذیرش مسیرهای پایه در S1 وابسته‌اند.
