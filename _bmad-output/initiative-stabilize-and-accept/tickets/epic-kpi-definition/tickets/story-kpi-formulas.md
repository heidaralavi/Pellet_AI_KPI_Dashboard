---
tracker_id: ""
id: 1
type: story
title: "گردآوری تعریف رسمی KPIهای درخواستی"
parent: "epic-kpi-definition"
covers: []
okrs: []
invariants: ["INV-2"]
context: ["docs/REQUIREMENTS.md", "docs/PROJECT.md", "docs/DECISIONS.md", "tasks/TASKS.md"]
after: []
refined: false
hitl: true
risk: high
---

# گردآوری تعریف رسمی KPIهای درخواستی

## Description

مالک کسب‌وکار برای KPIهای هدف، فرمول و معنای تجاری را تأیید می‌کند. قرارداد داده‌ای به‌اندازه‌ای دقیق می‌شود که محاسبه و پذیرش مستقل از حدس پیاده‌ساز باشد.

## Requirements

- **E04-REQ-01 — تعریف KPI:** WHEN KPI برای محصول درخواست می‌شود, THEN مالک کسب‌وکار shall فرمول و معنا را تأیید کند.
- **E04-REQ-02 — قرارداد محاسبه:** WHEN KPI تأیید می‌شود, THEN مشخصات shall فیلد منبع، دامنه زمانی، وضعیت‌های مشمول، واحد و رفتار دادهٔ ناقص را ثبت کند.
- **E04-REQ-03 — مورد آزمون:** WHEN قرارداد KPI آماده است, THEN مشخصات shall مثال ورودی و خروجی مورد انتظار را ارائه کند.
- **E04-REQ-04 — نبود تأیید:** IF فرمول یا منبع تأیید نشده باشد, THEN backlog shall پیاده‌سازی آن KPI را متوقف نگه دارد.

## Invariants & Boundaries

- Binding invariant: `INV-2` (بدون فرمول حدسی)
- Must not change: قرارداد MTTR پذیرفته‌شده در تصمیم‌های موجود.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E04-REQ-01 | فهرست KPIهای درخواستی | هر مورد دارای تأیید مالک یا خارج از scope | تأیید محصول ثبت‌شده |
| E04-REQ-02 | KPI تأییدشده | فرمول، ورودی، زمان، وضعیت، واحد و null ثبت باشند | checklist/spec review |
| E04-REQ-03 | قرارداد نهایی | مثال قابل محاسبه با خروجی مورد انتظار وجود داشته باشد | مثال مستقل یا spreadsheet مرجع |
| E04-REQ-04 | KPI فاقد منبع/فرمول | هیچ ticket پیاده‌سازی ready نشود | backlog review |

Verify: `docs/REQUIREMENTS.md` و `docs/DECISIONS.md` برای هر KPI هدف منبع، فرمول تأییدشده و مثال مورد انتظار داشته باشند.

## References

- parent — `_bmad-output/initiative-stabilize-and-accept/tickets/epic-kpi-definition/epic-kpi-definition.md`, Requirements
- requirements — `docs/REQUIREMENTS.md`, FR-02 and open KPI definitions
- project — `docs/PROJECT.md`, open assumptions
- decisions — `docs/DECISIONS.md`, current MTTR contract
