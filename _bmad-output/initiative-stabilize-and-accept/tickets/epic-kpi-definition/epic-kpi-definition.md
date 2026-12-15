---
type: epic
title: "تعریف KPIها و آمادگی دادهٔ تاریخچه"
parent: "initiative-stabilize-and-accept"
covers: ["CAP-4"]
okrs: []
invariants: ["INV-2"]
sources: ["docs/REQUIREMENTS.md", "docs/PROJECT.md", "docs/DECISIONS.md", "tasks/TASKS.md"]
companions: []
after: ["epic-data-contracts"]
refined: false
risk: high
---

# تعریف KPIها و آمادگی دادهٔ تاریخچه

## Description

KPIهای بعدی فقط وقتی وارد پیاده‌سازی می‌شوند که مالک کسب‌وکار فرمول و منبع داده را تأیید کرده باشد و پوشش داده برای سنجش روشن باشد.

## Outcome

تیم بتواند KPI بعدی را بر اساس قرارداد مصوب و دادهٔ قابل‌اتکا انتخاب کند، یا شکاف‌های لازم را به‌صورت مالک‌دار پیگیری کند.

## OKRs

| ID | Measure | Baseline | Passable | Good | Excellent | How Measured | Owning Stories |
| --- | --- | --- | --- | --- | --- | --- | --- |

## Invariants

- **INV-2 — بدون فرمول حدسی:** IF KPI فاقد تعریف یا منبع مصوب باشد, THEN سامانه shall آن را به‌عنوان شاخص معتبر محاسبه یا نمایش ندهد.

## Done when

- KPIهای موردتقاضا دارای فرمول و منبع تأییدشده یا وضعیت خارج از scope باشند.
- پوشش زمانی و شکاف‌های منبع تاریخچه مستند و قابل‌بازتولید باشند.
- یک KPI بعدی با معیار پذیرش و محدودهٔ مصرف مصوب انتخاب شود؛ هیچ پیاده‌سازی حدسی وارد محصول نشود.

## Boundaries

- Non-goal: پیاده‌سازی KPI فاقد تأیید یا دادهٔ کافی.
- Non-goal: تعریف هدف/آستانهٔ عملکرد بدون مالک کسب‌وکار.
- Touch point: `data/` — فایل‌های مرجع/تاریخچه؛ owner: مالک داده/کسب‌وکار.
- Touch point: `docs/REQUIREMENTS.md`, `docs/DECISIONS.md` — قرارداد و منبع KPI؛ owner: این epic.
- Touch point: `src/analysis.py`, `src/api.py`, `web/src/` — فقط پس از پذیرش قرارداد؛ owner: ticket پیاده‌سازی بعدی.

## References

- parent — `_bmad-output/initiative-stabilize-and-accept/initiative-stabilize-and-accept.md`, CAP-4 and INV-2
- requirements — `docs/REQUIREMENTS.md`, KPI open items and FR-02
- project — `docs/PROJECT.md`, open KPI/formula assumptions
- decisions — `docs/DECISIONS.md`, approved analysis definitions
- tasks — `tasks/TASKS.md`, T-003

## Notes

- Open question: مالک کسب‌وکار برای فهرست KPIهای هدف و مالک داده برای منبع تاریخچه باید معرفی شوند.
