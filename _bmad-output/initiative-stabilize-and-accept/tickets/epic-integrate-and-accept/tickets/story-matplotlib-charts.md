---
tracker_id: ""
id: 2
type: story
title: "تولید و نمایش نمودارهای مصارف با Matplotlib"
parent: "epic-integrate-and-accept"
covers: ["E01-REQ-04"]
okrs: []
invariants: ["INV-1", "INV-2", "INV-3", "INV-4"]
context: ["docs/REQUIREMENTS.md", "docs/ARCHITECTURE.md", "docs/MCP.md", "src/api.py", "src/analysis.py", "web/src/App.tsx"]
after: [1]
refined: false
hitl: false
risk: high
---

# تولید و نمایش نمودارهای مصارف با Matplotlib

## Description

کاربر گزارش‌های نموداری مصارف را در Web UI می‌بیند و تولید نمودار با Matplotlib بخشی از مسیر واقعی داده است. این story الزام FR-07 را که هنوز در پیاده‌سازی گزارش شده غایب است محقق می‌کند.

## Requirements

- **E01-REQ-01 — تولید نمودار:** WHEN درخواست نمودار معتبر برای دامنهٔ پشتیبانی‌شده دریافت می‌شود, THEN سرویس shall نمودار را با Matplotlib از دادهٔ دامنه تولید کند.
- **E01-REQ-02 — ارائه برای وب:** WHEN نمودار با موفقیت تولید می‌شود, THEN API shall خروجی نمودار را با قرارداد قابل‌مصرف وب و نوع محتوای صحیح برگرداند.
- **E01-REQ-03 — نمایش وب:** WHEN UI پاسخ نمودار معتبر دریافت می‌کند, THEN رابط shall نمودار را با عنوان، برچسب‌ها و واحدهای معنادار نمایش دهد.
- **E01-REQ-04 — خطا/بدون داده:** IF ورودی نامعتبر یا نتیجهٔ بدون داده باشد, THEN API shall پاسخ کنترل‌شده بدهد و UI shall پیام قابل‌فهم نمایش دهد.
- **E01-REQ-05 — محدودیت‌ها:** IF درخواست یا دادهٔ نمودار خارج از قرارداد باشد, THEN سرویس shall از اجرای کد، مسیر فایل یا محتوای HTML نامطمئن جلوگیری کند.

## Invariants & Boundaries

- Binding invariants: `INV-1` (معنای تحویل), `INV-2` (عدم حدس مرجع), `INV-3` (Matplotlib), `INV-4` (منبع فقط‌خواندنی)
- Must not change: داده/فرمول اصلی، معنای `IssuedQty` یا اولویت‌بندی مواد به تفکیک واحد.
- Non-goal: نمودارهای KPI فاقد تعریف مصوب.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E01-REQ-01 | دادهٔ معتبر برای نمودار کارخانه/ناحیهٔ موردنیاز | تصویر/خروجی نمودار تولیدشده با Matplotlib غیرخالی باشد | تست سرویس و assertion خروجی تصویری |
| E01-REQ-02 | درخواست نمودار معتبر از API | پاسخ موفق، content-type و payload مطابق قرارداد باشد | تست API قراردادی |
| E01-REQ-03 | پاسخ موفق نمودار به UI | نمودار دیده شود و عنوان/محورها/واحدها قابل مشاهده باشند | تست مرورگری با assertion دسترس‌پذیر |
| E01-REQ-04 | بازه بدون نتیجه و ورودی نامعتبر | status/body کنترل‌شده؛ UI پیام خالی/خطا دارد و crash نمی‌کند | unit/API/UI negative tests |
| E01-REQ-05 | ورودی شامل مسیر یا markup نامطمئن | فقط پارامترهای مجاز پذیرفته شوند؛ منبع دست‌نخورده بماند | تست اعتبارسنجی و مقایسهٔ hash داده |

Verify: در مرورگر، نمودار مصارف کارخانه و ناحیه در بازهٔ معتبر دیده شود و مدرک فنی نشان دهد خروجی همان درخواست با Matplotlib تولید شده است.

## References

- parent — `_bmad-output/initiative-stabilize-and-accept/tickets/epic-integrate-and-accept/epic-integrate-and-accept.md`, Requirements and INV-3
- requirements — `docs/REQUIREMENTS.md`, FR-05, FR-07, FR-14
- architecture — `docs/ARCHITECTURE.md`, API and Web UI
- API contract — `docs/MCP.md`, consumption reports and read-only constraints
- UI — `web/src/App.tsx`

## Notes

- Open question: قالب خروجی وب (برای نمونه PNG با پاسخ مستقیم، یا قالب مناسب دیگر) و نیاز به دانلود/تعامل با نمودار باید با قیود کاربر/محیط نهایی شود.
- Open question: آیا دامنهٔ الزام Matplotlib فقط نمودارهای گزارش مصارف کارخانه/ناحیه است یا نمودار روند MTTR موجود را نیز شامل می‌شود؟ FR-07 دامنه را کلی نوشته است؛ تایید محصول لازم است.
