---
tracker_id: ""
id: 2
type: story
title: "ارزیابی منبع و پوشش تاریخچهٔ نت"
parent: "epic-kpi-definition"
covers: []
okrs: []
invariants: ["INV-2"]
context: ["docs/REQUIREMENTS.md", "docs/PROJECT.md", "docs/DECISIONS.md", "data/"]
after: [1]
refined: false
hitl: true
risk: high
---

# ارزیابی منبع و پوشش تاریخچهٔ نت

## Description

منبع‌های تاریخچهٔ نگهداری برای KPIهای تأییدشده شناسایی و از نظر زمان، کیفیت و کلیدهای لازم ارزیابی می‌شوند. شکاف داده به‌عنوان مانع قابل‌پیگیری باقی می‌ماند.

## Requirements

- **E04-REQ-01 — شناسایی منبع:** WHEN KPI به دادهٔ تاریخی نیاز دارد, THEN مالک داده shall فایل یا منبع و محل نگهداری آن را مشخص کند.
- **E04-REQ-02 — پوشش:** WHEN منبع در دسترس است, THEN ارزیابی shall بازهٔ زمانی، رکوردهای لازم و شکاف‌های مرتبط را ثبت کند.
- **E04-REQ-03 — تکرارپذیری:** WHEN ارزیابی بازاجرا می‌شود, THEN روش shall همان سنجه‌های پوشش را از دادهٔ موجود بازتولید کند.
- **E04-REQ-04 — منبع غایب:** IF منبع در دسترس نباشد, THEN backlog shall مانع، مالک و اقدام بعدی را ثبت کند.

## Invariants & Boundaries

- Binding invariant: `INV-2` (بدون فرمول یا دادهٔ حدسی)
- Must not change: فایل‌های دادهٔ منبع؛ تحلیل فقط خواندنی است.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E04-REQ-01 | درخواست منبع تاریخچه | path/source و مسئول دسترسی ثبت شود | data-owner confirmation |
| E04-REQ-02 | منبع موجود | بازه و پوشش/کمبود قابل‌تکرار گزارش شود | script/query result review |
| E04-REQ-03 | اجرای مجدد روش | همان آمار برای snapshot ثابت | repeat run/check |
| E04-REQ-04 | منبع تحویل نشده | مانع و اقدام مالک‌دار ثبت شود | backlog review |

Verify: منبع و سنجه‌های پوشش مستند و قابل‌تکرار باشند، یا نبود دسترسی به‌عنوان مانع مالک‌دار ثبت شده باشد.

## References

- parent — `_bmad-output/initiative-stabilize-and-accept/tickets/epic-kpi-definition/epic-kpi-definition.md`, Requirements
- requirements — `docs/REQUIREMENTS.md`, historical KPI open item
- project — `docs/PROJECT.md`, open assumptions
- input data — `data/`, current Excel snapshot
