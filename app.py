"""Bloom Ledger: a local flower-shop management application."""
import argparse
import json
import sqlite3
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
TIERS = {'Standard': 100, 'Member': 90, 'Platinum': 80, 'Gold': 70}


def integer(value, label, minimum=0, maximum=1000000):
    if isinstance(value, bool) or not str(value).isascii() or not str(value).isdigit():
        raise ValueError(label + ' must be a whole number.')
    result = int(value)
    if not minimum <= result <= maximum:
        raise ValueError(label + ' is outside the allowed range.')
    return result


def name(value, label):
    if not isinstance(value, str) or not 1 <= len(value.strip()) <= 80:
        raise ValueError(label + ' must contain 1 to 80 characters.')
    return value.strip()


def cents(value):
    try:
        amount = Decimal(str(value))
        if not amount.is_finite() or not 0 < amount <= 100000:
            raise ValueError('Price must be between 0.01 and 100,000.')
        result = int((amount * 100).quantize(Decimal('1'), rounding=ROUND_HALF_UP))
        if result < 1:
            raise ValueError('Price must be at least 0.01.')
        return result
    except InvalidOperation:
        raise ValueError('Enter a valid price.')


class Shop:
    def __init__(self, path):
        self.path = str(path)
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.executescript('''
                CREATE TABLE IF NOT EXISTS flowers (
                    id INTEGER PRIMARY KEY, name TEXT NOT NULL, category TEXT NOT NULL,
                    price INTEGER NOT NULL CHECK(price > 0), stock INTEGER NOT NULL CHECK(stock >= 0));
                CREATE TABLE IF NOT EXISTS customers (
                    id INTEGER PRIMARY KEY, name TEXT NOT NULL, tier TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS orders (
                    id INTEGER PRIMARY KEY, customer TEXT NOT NULL, tier TEXT NOT NULL,
                    total INTEGER NOT NULL, created TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')));
                CREATE TABLE IF NOT EXISTS order_items (
                    id INTEGER PRIMARY KEY, order_id INTEGER NOT NULL REFERENCES orders(id),
                    flower_id INTEGER NOT NULL REFERENCES flowers(id), name TEXT NOT NULL,
                    quantity INTEGER NOT NULL, unit_price INTEGER NOT NULL);
                CREATE TABLE IF NOT EXISTS metadata (key TEXT PRIMARY KEY);
            ''')
            if not db.execute("SELECT 1 FROM metadata WHERE key='seeded'").fetchone():
                db.executemany('INSERT INTO flowers(name,category,price,stock) VALUES(?,?,?,?)', [
                    ('Champagne Reverie', 'Roses', 34000, 24), ('Tulip Morning', 'Tulips', 48900, 18),
                    ('White Reverie', 'Roses', 20000, 32), ('Golden Hour', 'Sunflowers', 10000, 8),
                    ('Blush Hydrangea', 'Hydrangeas', 12300, 15), ('Lily Poetry', 'Lilies', 34500, 6)])
                db.executemany('INSERT INTO customers(name,tier) VALUES(?,?)', [('Alex Morgan','Member'), ('Jamie Taylor','Gold'), ('Sam Parker','Platinum')])
                db.execute("INSERT INTO metadata VALUES('seeded')")

    def connect(self):
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        db.execute('PRAGMA foreign_keys=ON')
        return db

    def state(self):
        with self.connect() as db:
            result = {table: [dict(row) for row in db.execute('SELECT * FROM ' + table + ' ORDER BY id DESC')] for table in ('flowers','customers','orders')}
            for order in result['orders']:
                order['items'] = [dict(row) for row in db.execute('SELECT * FROM order_items WHERE order_id=?', (order['id'],))]
            return result

    def mutate(self, route, data):
        with self.connect() as db:
            if route == '/api/flowers':
                values = (name(data.get('name'), 'Flower name'), name(data.get('category'), 'Category'), cents(data.get('price')), integer(data.get('stock'), 'Stock'))
                if data.get('id') is not None:
                    cursor = db.execute('UPDATE flowers SET name=?,category=?,price=?,stock=? WHERE id=?', values + (integer(data['id'],'Flower ID',1),))
                    if not cursor.rowcount:
                        raise ValueError('Flower not found.')
                else:
                    db.execute('INSERT INTO flowers(name,category,price,stock) VALUES(?,?,?,?)', values)
            elif route == '/api/customers':
                tier = data.get('tier')
                if tier not in TIERS:
                    raise ValueError('Choose a valid membership tier.')
                db.execute('INSERT INTO customers(name,tier) VALUES(?,?)', (name(data.get('name'),'Customer name'),tier))
            elif route == '/api/orders':
                db.execute('BEGIN IMMEDIATE')
                customer, tier = 'Walk-in customer', 'Standard'
                if data.get('customer_id') is not None:
                    row = db.execute('SELECT * FROM customers WHERE id=?', (integer(data['customer_id'],'Customer ID',1),)).fetchone()
                    if row is None:
                        raise ValueError('Customer not found.')
                    customer, tier = row['name'], row['tier']
                items = data.get('items')
                if not isinstance(items,list) or not 1 <= len(items) <= 100:
                    raise ValueError('An order needs 1 to 100 items.')
                quantities = {}
                for item in items:
                    if not isinstance(item,dict):
                        raise ValueError('Invalid order item.')
                    fid = integer(item.get('flower_id'),'Flower ID',1)
                    quantities[fid] = quantities.get(fid,0) + integer(item.get('quantity'),'Quantity',1,10000)
                selected, subtotal = [], 0
                for fid, quantity in quantities.items():
                    flower = db.execute('SELECT * FROM flowers WHERE id=?',(fid,)).fetchone()
                    if flower is None or flower['stock'] < quantity:
                        raise ValueError('Insufficient stock or flower no longer available.')
                    selected.append((flower,quantity))
                    subtotal += flower['price'] * quantity
                total = (subtotal * TIERS[tier] + 50) // 100
                oid = db.execute('INSERT INTO orders(customer,tier,total) VALUES(?,?,?)',(customer,tier,total)).lastrowid
                for flower, quantity in selected:
                    db.execute('UPDATE flowers SET stock=stock-? WHERE id=?',(quantity,flower['id']))
                    db.execute('INSERT INTO order_items(order_id,flower_id,name,quantity,unit_price) VALUES(?,?,?,?,?)',(oid,flower['id'],flower['name'],quantity,flower['price']))
                return {'id': oid, 'total': total}
            else:
                raise ValueError('Unknown operation.')
        return {'ok': True}


def handler_for(shop):
    class Handler(BaseHTTPRequestHandler):
        def respond(self, status, body, content_type='application/json'):
            if content_type == 'application/json':
                body = json.dumps(body).encode()
            self.send_response(status)
            self.send_header('Content-Type', content_type)
            self.send_header('Content-Length', str(len(body)))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('Content-Security-Policy', "default-src 'self'; style-src 'self'; img-src 'self' data:; frame-ancestors 'none'")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            path = urlsplit(self.path).path
            if path == '/api/state':
                return self.respond(200, shop.state())
            files = {'/': ('index.html','text/html; charset=utf-8'), '/app.js': ('app.js','text/javascript; charset=utf-8'), '/style.css': ('style.css','text/css; charset=utf-8')}
            if path not in files:
                return self.respond(404, {'error':'Not found.'})
            filename, kind = files[path]
            self.respond(200,(ROOT / 'static' / filename).read_bytes(),kind)

        def do_POST(self):
            if self.headers.get('Origin') and self.headers['Origin'] != 'http://' + self.headers.get('Host',''):
                return self.respond(403, {'error':'Cross-origin requests are not allowed.'})
            if self.headers.get('Content-Type','').split(';')[0] != 'application/json':
                return self.respond(415, {'error':'Use application/json.'})
            try:
                size = integer(self.headers.get('Content-Length'), 'Request size',1,65536)
                data = json.loads(self.rfile.read(size))
                if not isinstance(data, dict):
                    raise ValueError('Expected a JSON object.')
                self.respond(200, shop.mutate(urlsplit(self.path).path,data))
            except (ValueError, TypeError) as exc:
                self.respond(400, {'error':str(exc)})
            except sqlite3.Error:
                self.respond(500, {'error':'Database operation failed. Please try again.'})
    return Handler


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=8000)
    parser.add_argument('--db', type=Path, default=ROOT / 'data' / 'shop.sqlite3')
    args = parser.parse_args()
    server = ThreadingHTTPServer(('127.0.0.1', args.port), handler_for(Shop(args.db)))
    print('Bloom Ledger is running at http://127.0.0.1:' + str(server.server_port), flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()
