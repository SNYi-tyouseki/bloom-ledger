# Bloom Ledger

A thoughtfully designed flower-shop management app with a real SQLite backend, interactive inventory, membership discounts, and atomic sales checkout. Built as an English-language modernization of a Java/MySQL flower-shop coursework project.

![Bloom Ledger dashboard](docs/dashboard.png)

## Quick start

Requires **Python 3.9 or newer** and a modern browser. No third-party packages, database server, API keys, or build step are needed.

```bash
git clone https://github.com/SNYi-tyouseki/bloom-ledger.git
cd bloom-ledger
python3 app.py
```

Open **http://127.0.0.1:8000**. On Windows, use `py app.py` if `python3` is unavailable. Stop the server with `Ctrl+C`.

On first launch, the application creates `data/shop.sqlite3` with six flower varieties and three fictional customers. Changes survive server restarts. Currency is CNY; timestamps are UTC.

To choose a different port or a separate demo database:

```bash
python3 app.py --port 8765 --db data/demo.sqlite3
```

## Features

- **Overview:** revenue, completed orders, available stock, customer count, and low-stock reminders.
- **Inventory:** add and edit flowers, adjust prices and stock, and search names or categories.
- **Sales:** add multiple flowers, adjust quantities, remove items, select a customer, and preview discounts.
- **Membership:** register customers with Standard, Member, Platinum, or Gold tiers.
- **Order history:** inspect customer, membership, purchased items, total, and timestamp.
- **Persistent data:** SQLite transactions protect checkout from partial updates and concurrent overselling.
- **English UI and documentation:** responsive layouts, labeled form fields, keyboard-accessible dialogs, and readable error messages.

| Membership | Discount |
| --- | ---: |
| Standard / walk-in | 0% |
| Member | 10% |
| Platinum | 20% |
| Gold | 30% |

## Try the workflow

1. Open **Flower inventory** and add a flower or edit its available stock.
2. Open **Customers** and create a customer with a membership tier.
3. Open **New sale**, add arrangements, and choose a customer.
4. Review the discount and select **Complete sale**.
5. Check **Order history** and return to inventory to see the stock change.

Example: two Champagne Reverie arrangements at CNY 340 each cost CNY 476 for a Gold customer. The sale reduces stock by two and creates one order with an immutable price snapshot.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

Seven automated tests cover membership pricing, persistence, atomic rollback, duplicate-item validation, concurrent checkout, invalid input, historical price snapshots, HTTP routes, and cross-origin rejection. GitHub Actions runs the suite on Python 3.9, 3.12, and 3.13.

The interactive UI was also exercised in a real browser: flower creation, stock editing, customer registration, quantity changes, Gold checkout, order-history display, and stock reduction. See [validation notes](docs/VALIDATION.md).

## Project structure

```text
app.py                      HTTP API, validation, transactions, and database setup
static/index.html           Accessible application shell and inventory dialog
static/style.css            Responsive botanical visual design
static/app.js               Navigation, forms, cart, and API integration
tests/test_app.py           Automated integration and business-rule tests
docs/ARCHITECTURE.md         Data model, API, and modernization decisions
docs/VALIDATION.md           Test evidence and manual smoke-test steps
.github/workflows/tests.yml Cross-version continuous integration
```

## Scope

This is a local, single-shop portfolio application. The server binds to `127.0.0.1`; it has no login, user roles, payment integration, refunds, taxes, or public hosting configuration. **Complete sale records a sale; it does not charge a payment method.** Do not expose the development server directly to the Internet. Production deployment requires authentication, authorization, a production server, HTTPS, backups, and operational monitoring.

Inventory editing sets an absolute stock count. Simultaneous manual inventory edits use last-write-wins behavior; checkout itself is transactionally serialized. The cart is temporary and resets on page reload. Start with a new `--db` path for a fresh demo; back up an existing database before replacing it.

## Project origin

The original coursework used Java, JDBC, MySQL, and a console interface. This edition reimplements its core flower, customer, membership, and transaction concepts using Python, SQLite, and browser-native HTML/CSS/JavaScript. It is a modernization, not a Java runtime wrapper or an automatic database migration. The original multi-store, account-balance, and resale workflows are outside this edition's scope.

The original sources remain untouched in the local parent directory. Legacy database credentials, personal records, compiled binaries, and the coursework report are intentionally excluded from this repository. Demo customer identities are fictional. No third-party runtime libraries, fonts, or image services are required.
