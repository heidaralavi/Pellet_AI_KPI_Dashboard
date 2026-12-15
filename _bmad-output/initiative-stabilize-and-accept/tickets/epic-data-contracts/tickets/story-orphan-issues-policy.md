---
tracker_id: ""
id: 1
type: story
title: "تعیین سیاست حواله‌های بدون تطبیق"
parent: "epic-data-contracts"
covers: []
okrs: []
invariants: ["INV-1", "INV-2"]
context: ["docs/REQUIREMENTS.md", "docs/DECISIONS.md", "docs/MCP.md", "src/analysis.py"]
after: []
refined: false
hitl: true
risk: high
---

# تعیین سیاست حواله‌های بدون تطبیق

## Description

مالک داده سیاست ردیف‌های حوالهٔ بدون WorkOrderID یا قلم برنامهٔ متناظر را تأیید می‌کند. گزارش‌ها و مستندات این سیاست را بدون پنهان‌کردن مقادیر حواله‌ای اعمال می‌کنند.

## Requirements

- **E03-REQ-01 — تصمیم منبع‌دار:** WHEN حوالهٔ بدون کلید دستورکار یا برنامه بررسی می‌شود, THEN مالک داده shall سیاست حفظ، جداگزارش یا استثنا را مستند کند.
- **E03-REQ-02 — گزارش مطابق تصمیم:** WHEN ردیف بدون تطبیق در بازه وجود دارد, THEN گزارش shall آن را طبق تصمیم مصوب نمایش دهد یا شمارش کند.
- **E03-REQ-03 — عدم انتساب:** IF کلید اتصال موجود نیست, THEN سرویس shall حواله را به دستورکار یا قلم حدسی منتسب نکند.

## Invariants & Boundaries

- Binding invariants: `INV-1`, `INV-2`
- Must not change: `IssuedQty` به معنی حواله/تحویل است و برگشتی از آن کسر نمی‌شود.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E03-REQ-01 | موارد orphan از fixture/منبع | تصمیم و منبع تأیید در D-023+ ثبت شود | review سند با مالک داده |
| E03-REQ-02 | fixture دارای تطبیق و orphan | خروجی بر اساس تصمیم، مقدار orphan قابل‌ردیابی | domain/API test |
| E03-REQ-03 | WorkOrderID یا کلید برنامه تهی/ناشناخته | هیچ انتساب ساختگی رخ ندهد | test و بررسی linkage |

Verify: مالک داده تصمیم را تأیید کند؛ fixture شامل ردیف متناظر و orphan نتایج قابل‌ردیابی و آزموده‌شده بدهد.

## References

- parent — `_bmad-output/initiative-stabilize-and-accept/tickets/epic-data-contracts/epic-data-contracts.md`, Requirements
- source — `docs/REQUIREMENTS.md`, material open items
- decisions — `docs/DECISIONS.md`, D-020–D-023
- contract — `docs/MCP.md`, material reporting
