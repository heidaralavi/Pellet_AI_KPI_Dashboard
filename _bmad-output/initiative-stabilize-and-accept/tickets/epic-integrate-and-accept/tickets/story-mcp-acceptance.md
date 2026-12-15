---
tracker_id: ""
id: 3
type: story
title: "اعتبارسنجی اجرای MCP و transportهای مستندشده"
parent: "epic-integrate-and-accept"
covers: ["E01-REQ-05"]
okrs: []
invariants: ["INV-1", "INV-2", "INV-4"]
context: ["README.md", "docs/MCP.md", "docs/ARCHITECTURE.md", "src/server.py", "src/data_config.py"]
after: [1]
refined: false
hitl: false
risk: medium
---

# اعتبارسنجی اجرای MCP و transportهای مستندشده

## Description

ابزارهای MCP مستندشده از طریق transportهای ادعاشده قابل اجرا و فراخوانی‌اند. درخواست‌های معتبر خروجی قراردادشده دارند و ورودی نامعتبر به خطای قابل‌فهم می‌انجامد.

## Requirements

- **E01-REQ-01 — اجرای انتقال:** WHEN سرور با transport پشتیبانی‌شده پیکربندی می‌شود, THEN MCP server shall به همان انتقال اعلام‌شده متصل شود.
- **E01-REQ-02 — ابزار معتبر:** WHEN کلاینت ابزار منتخب را با پارامتر معتبر فراخوانی می‌کند, THEN ابزار shall نتیجه‌ای مطابق قرارداد `docs/MCP.md` برگرداند.
- **E01-REQ-03 — ورودی نامعتبر:** IF ورودی ابزار نامعتبر یا خارج از محدوده باشد, THEN MCP server shall خطای کنترل‌شده و قابل‌فهم برگرداند.
- **E01-REQ-04 — فقط‌خواندنی:** WHEN ابزار MCP اجرا می‌شود, THEN هیچ فایل Excel منبع shall تغییر نکند.

## Invariants & Boundaries

- Binding invariants: `INV-1` (معنای تحویل), `INV-2` (عدم حدس مرجع), `INV-4` (منبع فقط‌خواندنی)
- Must not change: API وب را از طریق import یا اجرای سرور MCP پیاده‌سازی نکنیم؛ هر دو adapter از منطق دامنه مشترک استفاده کنند.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E01-REQ-01 | `stdio` و هر transport دیگری که README ادعا می‌کند | handshake موفق کلاینت MCP | smoke test واقعی با کلاینت MCP |
| E01-REQ-02 | یک ابزار منتخب با fixture معتبر | خروجی مطابق schema و مستندات | test harness/کلاینت MCP |
| E01-REQ-03 | تاریخ نامعتبر یا شناسهٔ ناشناخته | خطای کنترل‌شده بدون traceback خام | negative smoke test |
| E01-REQ-04 | اجرای درخواست موفق و ناموفق | hash فایل‌های ورودی تغییر نمی‌کند | hash پیش/پس از اجرا |

Verify: یک کلاینت MCP بتواند transportهای مستندشده را handshake کند، یک ابزار را فراخوانی کند و hash منابع ورودی ثابت بماند.

## References

- parent — `_bmad-output/initiative-stabilize-and-accept/tickets/epic-integrate-and-accept/epic-integrate-and-accept.md`, Requirements and INV-4
- run instructions — `README.md`, MCP server
- contract — `docs/MCP.md`, execution and tool contracts
- architecture — `docs/ARCHITECTURE.md`, adapter boundaries
- implementation — `src/server.py`, `src/data_config.py`
