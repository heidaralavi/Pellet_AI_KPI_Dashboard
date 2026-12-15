---
tracker_id: ""
id: 1
type: story
title: "پذیرش جریان نمای کلی و مصارف در مرورگر"
parent: "epic-integrate-and-accept"
covers: ["E01-REQ-01", "E01-REQ-02", "E01-REQ-03", "E01-REQ-06"]
okrs: []
invariants: ["INV-1", "INV-2", "INV-4"]
context: ["README.md", "docs/REQUIREMENTS.md", "docs/ARCHITECTURE.md", "web/src/App.tsx", "src/api.py", "src/analysis.py"]
after: []
refined: true
hitl: false
risk: high
---

# پذیرش جریان نمای کلی و مصارف در مرورگر

## Description

جریان نمای کلی و چهار سطح مصارف از رابط کاربری تا دادهٔ دامنه پذیرفته می‌شود و نتایج fixture تکرارپذیر و snapshot واقعی از هم تفکیک‌پذیر هستند.

## Requirements

- **E01-REQ-01 — نمای کلی:** WHEN کاربر بازهٔ شمسی و فیلترهای معتبر را اعمال می‌کند, THEN Web UI shall خلاصهٔ نمای کلی همان بازه را نمایش دهد.
- **E01-REQ-01 — چهار سطح مصارف:** WHEN کاربر هر یک از چهار سطح مصارف را انتخاب می‌کند, THEN Web UI shall نتیجهٔ متناظر با همان سطح و فیلتر را نمایش دهد.
- **E01-REQ-02 — حالت خالی:** IF درخواست معتبر داده‌ای برنمی‌گرداند, THEN Web UI shall وضعیت خالی را بدون نمایش نتیجهٔ قبلی اعلام کند.
- **E01-REQ-02 — خطای درخواست:** IF API درخواست را رد می‌کند یا شکست می‌خورد, THEN Web UI shall پیام خطا بدهد و دادهٔ قبلی را نتیجهٔ جدید جا نزند.
- **E01-REQ-03 — fixture:** WHEN آزمون پذیرش اجرا می‌شود, THEN آزمون shall نتیجهٔ ثابت و تکرارپذیر fixture را بررسی کند.
- **E01-REQ-03 — snapshot واقعی:** WHEN smoke test واقعی اجرا می‌شود, THEN آزمون shall snapshot را جدا از fixture بخواند و نتیجه را گزارش کند.
- **E01-REQ-06 — ورودی فقط‌خواندنی:** WHEN API و MCP آزموده می‌شوند, THEN آزمون shall hash فایل‌های Excel پیش و پس از اجرا را یکسان بیابد.

## Invariants & Boundaries

- Binding invariants: `INV-1` معنای تحویل حواله‌ای، `INV-2` عدم انتساب حدسی، `INV-4` ورودی فقط‌خواندنی.
- Must not change: قرارداد تاریخ شمسی، معنای `IssuedQty`، فرمول‌های موجود و فایل‌های ورودی.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E01-REQ-01 | fixture با بازهٔ معتبر | نمای کلی و هر چهار سطح نتیجهٔ منطبق با فیلتر را نشان می‌دهند | آزمون end-to-end مرورگر |
| E01-REQ-02 | پاسخ API خالی یا خطای کنترل‌شده | وضعیت خالی/خطا آشکار است و نتیجهٔ قبلی باقی نمی‌ماند | آزمون مسیرهای منفی مرورگر |
| E01-REQ-03 | fixture ثابت و snapshot واقعی در اجرای مستقل | هر دو مسیر نتیجهٔ قابل‌ردیابی می‌دهند | اجرای suite و smoke test مجزا |
| E01-REQ-06 | اجرای آزمون روی فایل‌های Excel | hash منابع تغییر نمی‌کند | محاسبهٔ hash قبل/بعد |
| INV-1, INV-2 | دادهٔ دارای مورد نامنطبق/مبهم | نام‌گذاری و انتساب دامنه‌ای مطابق قرارداد است | آزمون قرارداد با fixture |

Verify: از checkout پروژه فرمان‌های README اجرا شوند؛ آزمون مرورگر fixture و smoke test snapshot واقعی جداگانه نتیجهٔ نمای کلی و چهار سطح مصارف را بررسی کنند.

## References

- parent — `_bmad-output/initiative-stabilize-and-accept/tickets/epic-integrate-and-accept/epic-integrate-and-accept.md`, Requirements and Invariants
- requirements — `docs/REQUIREMENTS.md`, FR-05, FR-07, FR-14
- architecture — `docs/ARCHITECTURE.md`, API and Web UI
- run instructions — `README.md`, Web UI/API

## Notes

- Decision: 2026-12-15 — fixture تکرارپذیر و smoke test snapshot واقعی دو مسیر مجزا هستند.
