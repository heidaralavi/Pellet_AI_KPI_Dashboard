---
type: epic
title: "تعیین تکلیف قراردادهای دادهٔ مواد و مکان"
parent: "initiative-stabilize-and-accept"
covers: ["CAP-3"]
okrs: []
invariants: ["INV-1", "INV-2"]
sources: ["docs/REQUIREMENTS.md", "docs/ARCHITECTURE.md", "docs/DECISIONS.md", "docs/PROJECT.md"]
companions: []
after: ["epic-integrate-and-accept"]
refined: false
risk: high
---

# تعیین تکلیف قراردادهای دادهٔ مواد و مکان

## Description

ابهام‌های باقی‌ماندهٔ رفرنس مواد و مکان با تأیید منبع‌دار یا تصمیم صریح خارج از scope حل می‌شوند و هیچ اتصال مبهمی به‌صورت حدسی نمایش داده نمی‌شود.

## Outcome

گزارش‌های مواد و ناحیه از قراردادهای مصوب و شناسه‌های قابل‌اعتماد استفاده کنند و محدودیت‌های unresolved برای کاربر قابل‌ردیابی باشد.

## OKRs

| ID | Measure | Baseline | Passable | Good | Excellent | How Measured | Owning Stories |
| --- | --- | --- | --- | --- | --- | --- | --- |

## Invariants

- **INV-1 — معنای تحویل:** سرویس shall `IssuedQty` را مقدار حواله‌شده بداند، نه مصرف/نصب واقعی.
- **INV-2 — عدم حدس اتصال:** IF کلید رابطه ناموجود یا مبهم باشد, THEN سرویس shall رکورد را به موجودیت دلخواه منتسب نکند.

## Done when

- سیاست حواله‌های بدون WorkOrderID یا بدون قلم برنامهٔ متناظر با fixture و تصمیم مصوب آزموده شود.
- واحدها و شناسه‌های بازمانده منبع‌دار تأیید یا صریحاً از scope کنار گذاشته شوند.
- سیاست شناسهٔ پایدار ناحیه و مسیر رفع رفرنس Induration دارای مالک و اقدام ثبت‌شده باشند.
- API/UI و مستندات قرارداد با هر تصمیم اجرایی هم‌راستا شوند.

## Boundaries

- Non-goal: اصلاح فایل‌های مرجع کارخانه توسط کد پروژه یا انتساب حدسی ناحیه/قلم.
- Non-goal: تغییر مقادیر حواله یا تفسیر تحویل به‌عنوان مصرف واقعی.
- Touch point: `src/analysis.py`, `src/api.py`, `src/server.py` — رفتار اتصال و گزارش؛ owner: این epic.
- Touch point: `web/src/` — انتخاب/نمایش مکان؛ owner: این epic.
- Touch point: `docs/DECISIONS.md`, `docs/MCP.md`, `docs/REQUIREMENTS.md` — قرارداد داده؛ owner: این epic.

## References

- parent — `_bmad-output/initiative-stabilize-and-accept/initiative-stabilize-and-accept.md`, CAP-3 and invariants
- requirements — `docs/REQUIREMENTS.md`, data open items
- decisions — `docs/DECISIONS.md`, D-020–D-026
- architecture — `docs/ARCHITECTURE.md`, duplicated location names and Induration

## Notes

- Open question: مالک داده و منبع معتبر برای هر شناسه/سیاست باید هنگام اجرای Storyها مشخص شود.
- Open question: تا زمان تصمیم دربارهٔ شناسهٔ ناحیه، آیا درخواست‌های چند مکان هم‌نام باید رد شوند یا رفتار فعلی حفظ شود؟
