---
tracker_id: ""
id: 3
type: story
title: "تصمیم شناسه پایدار و پیگیری اتصال ناحیه‌ها"
parent: "epic-data-contracts"
covers: []
okrs: []
invariants: ["INV-2"]
context: ["docs/REQUIREMENTS.md", "docs/ARCHITECTURE.md", "docs/DECISIONS.md", "src/analysis.py", "src/api.py", "web/src/App.tsx"]
after: [1]
refined: false
hitl: true
risk: high
---

# تصمیم شناسه پایدار و پیگیری اتصال ناحیه‌ها

## Description

مالک محصول/داده قرارداد انتخاب ناحیه‌های هم‌نام و پیگیری رفرنس Induration را تعیین می‌کند. مصرف‌کننده تا آن زمان به نام مبهم یا نگاشت حدسی تکیه نمی‌کند.

## Requirements

- **E03-REQ-01 — مکان‌های هم‌نام:** WHEN نام یک ناحیه به چند شناسهٔ مکان اشاره می‌کند, THEN محصول shall قرارداد انتخاب را با شناسهٔ یکتا یا رفتار جمع/رد صریح تعریف کند.
- **E03-REQ-02 — رفرنس Induration:** WHEN مرجع مکان دارایی متصل ندارد, THEN مالک داده shall منبع اصلاح یا وضعیت unresolved را با مسئول و اقدام ثبت کند.
- **E03-REQ-03 — رفتار مصرف:** WHEN شناسهٔ پایدار یا نگاشت موردنیاز نیست/موجود نیست, THEN UI/API shall رفتار مصوب و غیرگمراه‌کننده اجرا کند.

## Invariants & Boundaries

- Binding invariants: `INV-2`
- Must not change: عدم انتساب حدسی دارایی به ناحیه و قرارداد حفظ تکرار نام منبع در MCP مگر تصمیم جدید تصویب شود.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E03-REQ-01 | نام با چند location ID | تصمیم محصول دربارهٔ فیلتر پایدار/تجمیعی ثبت شود | user/product decision |
| E03-REQ-02 | Induration با صفر دارایی متصل | مالک، منبع، اقدام و وضعیت ثبت شوند | data owner confirmation |
| E03-REQ-03 | fixture دو location هم‌نام و یک orphan | UI/API رفتار بدون اختلاط یا انتساب ساختگی نشان دهند | tests مطابق تصمیم |

Verify: یک تصمیم تاریخ‌دار دربارهٔ هم‌نام‌ها و یک اقدام مالک‌دار دربارهٔ Induration ثبت شده باشد؛ رفتار اجراشده مطابق تصمیم تست شده باشد.

## References

- parent — `_bmad-output/initiative-stabilize-and-accept/tickets/epic-data-contracts/epic-data-contracts.md`, Requirements
- requirement — `docs/REQUIREMENTS.md`, FR-10 and open data items
- architecture — `docs/ARCHITECTURE.md`, location open items
- decisions — `docs/DECISIONS.md`, D-017 and location/data contracts
