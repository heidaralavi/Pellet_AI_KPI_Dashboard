---
tracker_id: ""
id: 2
type: story
title: "تأیید واحدها و شناسه‌های مرجع مواد"
parent: "epic-data-contracts"
covers: []
okrs: []
invariants: ["INV-2"]
context: ["docs/REQUIREMENTS.md", "docs/DECISIONS.md", "docs/PROJECT.md", "src/analysis.py"]
after: []
refined: false
hitl: true
risk: medium
---

# تأیید واحدها و شناسه‌های مرجع مواد

## Description

مالک داده معنای واحدها و شناسه‌های مرجع بازمانده را با منبع معتبر مشخص می‌کند یا آن‌ها را از محدودهٔ گزارش‌های فعلی خارج می‌کند. سیستم معنای تأییدنشده را حدس نمی‌زند.

## Requirements

- **E03-REQ-01 — نگاشت واحد:** WHEN `StoreUOMID` با `UnitID` مقایسه می‌شود, THEN مالک داده shall هم‌ارزی یا تفاوت معنایی آن‌ها را با مرجع معتبر تعیین کند.
- **E03-REQ-02 — شناسه‌های بازمانده:** WHEN `SupplyTypeID`, `RequirementStatusID`, `ActivityID` یا `MaterialAssetID` برای گزارش لازم می‌شود, THEN مالک داده shall منبع و معنای آن را تأیید کند.
- **E03-REQ-03 — عدم‌استفادهٔ حدسی:** IF شناسه یا رابطه تأیید نشده باشد, THEN سامانه shall آن را در محاسبه/نمایش به‌عنوان معنای قطعی به‌کار نبرد.

## Invariants & Boundaries

- Binding invariants: `INV-2`
- Must not change: مقادیر گزارش فعلی که از قراردادهای مصوب D-020 تا D-023 می‌آیند.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E03-REQ-01 | تعریف رسمی کاتالوگ/انبار | تصمیم مستند دربارهٔ معنای هر فیلد | تأیید مالک داده |
| E03-REQ-02 | مرجع schema یا mapping | منبع و معنای شناسه‌های مشمول ثبت شود، یا out-of-scope شود | review نیازمندی/تصمیم |
| E03-REQ-03 | منبع تأییدنشده | هیچ KPI یا join جدید بر آن تکیه نکند | code/document review |

Verify: فیلدهای باز هرکدام وضعیت «تأیید منبع‌دار» یا «خارج از scope» داشته و تصمیم در `docs/DECISIONS.md` پیوند شده باشد.

## References

- parent — `_bmad-output/initiative-stabilize-and-accept/tickets/epic-data-contracts/epic-data-contracts.md`, Requirements
- source — `docs/REQUIREMENTS.md`, open material references
- decisions — `docs/DECISIONS.md`, D-020–D-023
- project — `docs/PROJECT.md`, open assumptions
