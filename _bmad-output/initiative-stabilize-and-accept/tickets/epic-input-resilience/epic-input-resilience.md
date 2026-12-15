---
type: epic
title: "تاب‌آوری ورودی‌های داده"
parent: "initiative-stabilize-and-accept"
covers: ["CAP-2"]
okrs: []
invariants: ["INV-2", "INV-4"]
sources: ["docs/REQUIREMENTS.md", "docs/ARCHITECTURE.md", "docs/DECISIONS.md"]
companions: []
after: ["epic-integrate-and-accept"]
refined: false
risk: high
---

# تاب‌آوری ورودی‌های داده

## Description

ورودی‌های Excel ناموجود، خراب یا ناسازگار در مسیرهای مصرف اصلی به‌صورت کنترل‌شده مدیریت می‌شوند، بدون دادهٔ ناقص یا تغییر منبع.

## Outcome

کاربران خطاهای داده را تشخیص دهند و سرویس‌ها در برابر ورودی نامعتبر رفتار مستند و آزموده‌شده داشته باشند.

## OKRs

| ID | Measure | Baseline | Passable | Good | Excellent | How Measured | Owning Stories |
| --- | --- | --- | --- | --- | --- | --- | --- |

## Invariants

- **INV-2 — عدم حدس مرجع:** IF دادهٔ مرجع نامعتبر یا مبهم باشد, THEN سرویس shall انتساب حدسی انجام ندهد.
- **INV-4 — منبع فقط‌خواندنی:** سرویس shall فایل‌های Excel ورودی را تغییر ندهد.

## Done when

- سناریوهای فایل گمشده، workbook خراب و ساختار ناسازگار در مسیرهای اصلی API/MCP رفتار قابل‌فهم داشته باشند.
- ورودی‌های منبع در آزمون‌ها دست‌نخورده باقی بمانند و آزمون‌های منفی تکرارپذیر باشند.

## Boundaries

- Non-goal: اصلاح یا نرمال‌سازی خودکار فایل‌های منبع.
- Non-goal: افزودن قواعد کسب‌وکار برای ابهام‌های حل‌نشدهٔ داده.

## References

- parent — `_bmad-output/initiative-stabilize-and-accept/initiative-stabilize-and-accept.md`, CAP-2
- requirements — `docs/REQUIREMENTS.md`, FR-11 and verification criteria
- architecture — `docs/ARCHITECTURE.md`, workbook loading and open items
- decisions — `docs/DECISIONS.md`, data contracts
