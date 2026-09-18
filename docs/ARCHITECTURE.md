# Architecture

## Request flow

The browser loads three static assets from the Python HTTP server. JavaScript requests the current state and sends JSON mutations. The server validates every mutation and uses parameterized SQL. SQLite stores the persistent state; client-provided prices and discounts are never trusted at checkout.

```mermaid
flowchart LR
    UI[HTML / CSS / JavaScript] --> API[Python HTTP API]
    API --> Rules[Validation and pricing]
    Rules --> DB[(SQLite)]
    DB --> API
    API --> UI
```

## Data model

- `flowers`: name, category, integer price in minor currency units, nonnegative stock.
- `customers`: display name and membership tier. No credentials or payment details.
- `orders`: customer-name and membership snapshots, discounted total, UTC timestamp.
- `order_items`: order reference, flower reference, name snapshot, quantity, and original unit price.
- `metadata`: initialization marker so demo data is seeded only once.

Order snapshots preserve receipts when inventory names or prices change. Foreign keys are enabled on each connection. Money uses integer cents. The discount applies once to the order subtotal and rounds half up to the nearest cent.

## Checkout consistency

1. Begin an immediate SQLite transaction to serialize writers.
2. Resolve the selected customer and membership on the server.
3. Merge repeated flower IDs and validate quantities and stock.
4. Calculate the total using database prices and membership percentages.
5. Insert the order and price snapshots, then decrement inventory.
6. Commit all changes together; any failure rolls the transaction back.

## API

All POST requests require `Content-Type: application/json` and a JSON object. Request bodies are limited to 65,536 bytes. Errors return an `error` string.

| Method | Route | Purpose |
| --- | --- | --- |
| GET | `/api/state` | List flowers, customers, and orders with line items |
| POST | `/api/flowers` | Create a flower or update it by `id` |
| POST | `/api/customers` | Register a name and membership `tier` |
| POST | `/api/orders` | Checkout `items` with optional `customer_id` |

Flower payload: `{"name":"Rose Bouquet","category":"Roses","price":"25.50","stock":12}`. Add `id` to update an existing flower.

Customer payload: `{"name":"Taylor Quinn","tier":"Member"}`.

Order payload: `{"customer_id":2,"items":[{"flower_id":1,"quantity":2}]}`. Omit `customer_id` or use `null` for a walk-in sale.

## Design and tradeoffs

The botanical palette combines deep green, warm paper, and muted blush. Native fonts and typographic flowers keep the interface completely offline-capable after the local server starts. Layouts stack on narrow screens; inventory tables scroll horizontally when needed.

A dependency-free implementation makes this coursework modernization easy to clone and demonstrate. The standard-library HTTP server is intended for local use. The API returns the full dataset without pagination, and manual stock edits have no optimistic-locking version. A larger deployment should add pagination, authentication, an inventory adjustment ledger, migrations, idempotent checkout keys, and production operations infrastructure.
