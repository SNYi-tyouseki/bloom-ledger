# Validation record

Tested locally on September 18, 2026 with Python 3.9.6 on macOS and the Codex in-app browser.

## Automated results

Command: `python3 -m unittest discover -s tests -v`

Result: **7 tests passed**.

- Membership discount calculation and persisted records after reopening the database.
- Full rollback when a multi-item order exceeds stock.
- Aggregation of duplicate item IDs before stock validation.
- Two simultaneous checkouts cannot both purchase the same scarce stock.
- Rejection of invalid quantities, non-finite prices, and unknown customers.
- Inventory and customer updates preserve historical order prices.
- Static assets and JSON API respond successfully; private file paths return 404; foreign-origin mutations return 403.

## Browser results

Verified through actual UI interactions using a separate temporary database:

| Workflow | Observed result |
| --- | --- |
| Open dashboard and inventory | Data rendered successfully |
| Add Test Peony at CNY 25.50 with 12 units | New inventory row and success message |
| Edit Test Peony stock to 15 | Updated stock shown |
| Add Taylor Quinn as a Member | Customer card shows 10% discount |
| Add two Champagne Reverie arrangements | Subtotal CNY 680 |
| Select Jamie Taylor / Gold | Savings CNY 204; total CNY 476 |
| Complete sale | Order #1 appears with two arrangements and total CNY 476 |
| Inspect inventory after sale | Champagne Reverie stock decreased from 24 to 22 |
| Review dashboard | Revenue CNY 476 and one completed order |

The committed screenshot shows this tested demo state. A fresh clone starts with the original seed and no orders. Test databases and personal source data are not committed. Responsive CSS is included; a separate mobile-device browser test has not been performed.
