"""Exercise persistence, validation, HTTP routes, and atomic checkout."""
import concurrent.futures
import json
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from app import Shop, handler_for


class ShopTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / 'shop.db'
        self.shop = Shop(self.path)

    def tearDown(self):
        self.temp.cleanup()

    def order(self, quantity=2, **extra):
        return self.shop.mutate('/api/orders',dict(items=[{'flower_id':1,'quantity':quantity}],**extra))

    def test_discount_and_persistence(self):
        order = self.order(customer_id=2)
        self.assertEqual(order['total'],47600)
        state = Shop(self.path).state()
        self.assertEqual(next(f['stock'] for f in state['flowers'] if f['id']==1),22)
        self.assertEqual(state['orders'][0]['items'][0]['quantity'],2)
        self.assertEqual(len(state['customers']),3)

    def test_failed_checkout_is_atomic(self):
        before = self.shop.state()
        with self.assertRaises(ValueError):
            self.shop.mutate('/api/orders',{'items':[{'flower_id':1,'quantity':2},{'flower_id':2,'quantity':999}]})
        self.assertEqual(self.shop.state(),before)

    def test_duplicate_items_cannot_oversell(self):
        with self.assertRaises(ValueError):
            self.shop.mutate('/api/orders',{'items':[{'flower_id':1,'quantity':20},{'flower_id':1,'quantity':20}]})
        self.assertEqual(self.shop.state()['orders'],[])

    def test_concurrent_checkout(self):
        def checkout(_):
            try:
                self.order(20)
                return True
            except ValueError:
                return False
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sum(pool.map(checkout,range(2))),1)

    def test_invalid_inputs(self):
        for value in (0,-1,1.5,True,'x'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.order(value)
        for price in ('NaN','Infinity','bad',0,-1):
            with self.subTest(price=price), self.assertRaises(ValueError):
                self.shop.mutate('/api/flowers',dict(name='Rose',category='Roses',stock=1,price=price))
        with self.assertRaises(ValueError):
            self.order(customer_id=999)

    def test_inventory_customer_and_historical_prices(self):
        self.order()
        self.shop.mutate('/api/flowers',dict(id=1,name='New name',category='Roses',stock=5,price='12.34'))
        self.shop.mutate('/api/customers',dict(name='Robin',tier='Platinum'))
        state=self.shop.state()
        self.assertEqual(state['orders'][0]['items'][0]['unit_price'],34000)
        self.assertEqual(state['customers'][0]['name'],'Robin')
        self.assertEqual(next(f['price'] for f in state['flowers'] if f['id']==1),1234)

    def test_http(self):
        server=ThreadingHTTPServer(('127.0.0.1',0),handler_for(self.shop))
        thread=threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        base='http://127.0.0.1:'+str(server.server_port)
        try:
            for path in ('/','/app.js','/style.css','/api/state'):
                with urlopen(base+path) as response:
                    self.assertEqual(response.status,200)
                    self.assertIn("frame-ancestors 'none'",response.headers['Content-Security-Policy'])
            for path in ('/app.py','/../app.py','/data/shop.sqlite3'):
                with self.assertRaises(HTTPError) as caught:
                    urlopen(base+path)
                self.assertEqual(caught.exception.code,404)
            data=json.dumps({'items':[{'flower_id':1,'quantity':1}]}).encode()
            with urlopen(Request(base+'/api/orders',data=data,headers={'Content-Type':'application/json'})) as response:
                self.assertEqual(json.load(response)['total'],34000)
            with self.assertRaises(HTTPError) as caught:
                urlopen(Request(base+'/api/orders',data=data,headers={'Content-Type':'application/json','Origin':'https://example.com'}))
            self.assertEqual(caught.exception.code,403)
        finally:
            server.shutdown()
            server.server_close()
            thread.join()


if __name__ == '__main__':
    unittest.main()
