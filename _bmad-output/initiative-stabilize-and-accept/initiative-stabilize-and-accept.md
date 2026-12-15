---
type: initiative
title: "تثبیت و پذیرش نسخه فعلی PelletPulse"
parent: ""
covers: []
okrs: []
sources:
  - docs/REQUIREMENTS.md
  - tasks/TASKS.md
  - docs/ARCHITECTURE.md
  - docs/PROJECT.md
  - docs/DECISIONS.md
companions: []
after: []
risk: high
---

# تثبیت و پذیرش نسخه فعلی PelletPulse

## Description

این initiative نسخه فعلی داشبورد PelletPulse را از نظر مسیرهای اصلی کاربر، تولید نمودار، API/MCP، تاب‌آوری ورودی و قراردادهای داده به‌صورت قابل‌تکرار اعتبارسنجی می‌کند. مبنا نیازمندی‌ها، معماری و وضعیت کار ثبت‌شده در منابع پروژه است؛ KPIهای جدید یا تغییر داده‌های مرجع بدون تصمیم صریح خارج از محدوده‌اند.

## Outcome

کاربران بتوانند قابلیت‌های موجود را با اجرای مستندشده به‌طور قابل‌اعتماد به‌کار گیرند و خروجی‌ها، از جمله نمودارهای تولیدشده با Matplotlib در Web UI، با قراردادهای مصوب داده منطبق باشند.

## OKRs

| ID | Measure | Baseline | Passable | Good | Excellent | How Measured | Owning Children |
| --- | --- | --- | --- | --- | --- | --- | --- |

## Capabilities

| ID | Capability / Workstream | Owning Children | OKRs Moved |
| --- | --- | --- | --- |
| CAP-1 | مسیرهای اصلی Web UI، API و MCP در اجرای یکپارچه اثبات شوند؛ نمودارهای Web UI با Matplotlib تولید و نمایش داده شوند. | epic-integrate-and-accept | |
| CAP-2 | شکست ورودی‌های Excel و رفرنس‌های ناسازگار به شکل کنترل‌شده و قابل‌آزمون مدیریت شوند. | epic-input-resilience | |
| CAP-3 | ابهام‌های قرارداد مواد و مکان‌ها با تصمیم مستند یا پیگیری مالک داده تعیین تکلیف شوند. | epic-data-contracts | |
| CAP-4 | تعریف‌های رسمی KPI و پوشش دادهٔ تاریخچه برای تصمیم‌گیری درباره توسعه بعدی روشن شوند. | epic-kpi-definition | |

## Invariants

- **INV-1 — معنای تحویل:** سرویس shall مقدار تحویل را از `IssuedQty` گزارش کند و آن را مصرف یا نصب واقعی ننامد.
- **INV-2 — بدون حدس داده:** IF مرجع یا نگاشت داده نامعتبر یا مبهم باشد, THEN سرویس shall انتساب حدسی انجام ندهد و وضعیت را آشکار کند.
- **INV-3 — نمودار مصوب:** Web UI shall نمودارهای دامنه این initiative را از خروجی تولیدشده با Matplotlib نمایش دهد.
- **INV-4 — فقط‌خواندنی:** API و MCP shall فایل‌های منبع Excel را تغییر ندهند.

## Done when

- جریان‌های نمای کلی و مصارف از اجرای مستندشده تا مشاهده نتیجه در مرورگر با داده واقعی یا fixture معتبر آزموده و نتیجه ثبت شده باشد.
- نمودارهای موردنیاز Web UI با Matplotlib تولید و در مرورگر نمایش داده شوند؛ خطای تولید/داده خالی نیز قابل‌فهم باشد.
- مسیرهای MCP اعلام‌شده smoke-test شده و فقط‌خواندنی بودن آن‌ها تأیید شده باشد.
- ورودی‌های گمشده، خراب یا دارای ساختار ناسازگار در مسیرهای هدف با رفتار مستند و آزمون تکرارپذیر پوشش داده شوند.
- ابهام‌های داده و KPI یا با مرجع معتبر حل شده باشند یا به‌عنوان خارج از محدوده/مانع با مالک و گام بعدی ثبت شوند.

## Boundaries

- Non-goal: تعریف یا پیاده‌سازی KPI جدید بدون فرمول و داده مورد تأیید مالک کسب‌وکار.
- Non-goal: اصلاح خودکار یا انتساب حدسی رکوردهای فایل‌های Excel.
- Non-goal: احراز هویت، دسترسی شبکه‌ای یا انتشار عمومی سرویس محلی.
- Touch point: `src/analysis.py`, `src/api.py`, `src/server.py`, `src/data_config.py` — سرویس دامنه و adapterها؛ owner: epic-integrate-and-accept / epic-input-resilience.
- Touch point: `web/src/` — UI و نمایش نمودارها؛ owner: epic-integrate-and-accept.
- Touch point: `docs/DECISIONS.md`, `docs/REQUIREMENTS.md` — ثبت قراردادهای حل‌شده؛ owner: epic-data-contracts / epic-kpi-definition.

## References

- requirements — `docs/REQUIREMENTS.md`, FR-01 تا FR-19 و معیارهای پذیرش/موارد باز
- task state — `tasks/TASKS.md`, وضعیت T-003 تا T-007
- architecture — `docs/ARCHITECTURE.md`, نمای کلی، API و موارد باز
- project — `docs/PROJECT.md`, وضعیت خروجی و فرض‌ها
- decisions — `docs/DECISIONS.md`, D-016 تا D-026

## Notes

- Decision: 2026-12-15 — معیار پذیرش fixture ثابت و تکرارپذیر به‌علاوهٔ smoke test مجزا با snapshot واقعی است.
- Decision: 2026-12-15 — Matplotlib برای همهٔ نمودارهای Web UI از جمله روند MTTR الزامی است.
- Decision: 2026-12-15 — پذیرش MCP هر دو transport مستندشدهٔ stdio و HTTP محلی را می‌آزماید.
- Open question: سیاست نهایی حواله‌های بدون WorkOrderID یا قلم برنامه متناظر نیازمند تأیید مالک داده است.
