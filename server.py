#!/usr/bin/env python3
import sqlite3
import json
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import os

DB_PATH = 'pottery_market.db'
VALID_CATEGORIES = ['茶壶', '花器', '餐具', '装饰', '其他']

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS markets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            date TEXT NOT NULL,
            location TEXT NOT NULL,
            total_booths INTEGER NOT NULL CHECK(total_booths > 0)
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS vendors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT NOT NULL,
            category TEXT NOT NULL CHECK(category IN ('茶壶', '花器', '餐具', '装饰', '其他'))
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS booth_allocations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            market_id INTEGER NOT NULL,
            booth_number INTEGER NOT NULL CHECK(booth_number >= 1),
            vendor_id INTEGER NOT NULL,
            UNIQUE(market_id, booth_number),
            FOREIGN KEY (market_id) REFERENCES markets(id),
            FOREIGN KEY (vendor_id) REFERENCES vendors(id)
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            market_id INTEGER NOT NULL,
            vendor_id INTEGER NOT NULL,
            amount INTEGER NOT NULL CHECK(amount >= 0),
            sale_date TEXT NOT NULL,
            FOREIGN KEY (market_id) REFERENCES markets(id),
            FOREIGN KEY (vendor_id) REFERENCES vendors(id)
        )
    ''')
    
    cursor.execute("PRAGMA table_info(booth_allocations)")
    columns = {row[1]: row[2] for row in cursor.fetchall()}
    if columns.get('booth_number') == 'TEXT':
        cursor.execute('''CREATE TABLE booth_allocations_new (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            market_id INTEGER NOT NULL,
            booth_number INTEGER NOT NULL CHECK(booth_number >= 1),
            vendor_id INTEGER NOT NULL,
            UNIQUE(market_id, booth_number),
            FOREIGN KEY (market_id) REFERENCES markets(id),
            FOREIGN KEY (vendor_id) REFERENCES vendors(id)
        )''')
        cursor.execute('''INSERT INTO booth_allocations_new (id, market_id, booth_number, vendor_id)
            SELECT id, market_id, CAST(booth_number AS INTEGER), vendor_id FROM booth_allocations''')
        cursor.execute('DROP TABLE booth_allocations')
        cursor.execute('ALTER TABLE booth_allocations_new RENAME TO booth_allocations')
    
    conn.commit()
    conn.close()

class MarketHandler(BaseHTTPRequestHandler):
    def send_json_response(self, data, status=200):
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, DELETE, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False).encode('utf-8'))

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, DELETE, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        
        if path == '/' or path == '':
            self.serve_static_file('index.html', 'text/html')
        elif path.endswith('.html'):
            self.serve_static_file(path.lstrip('/'), 'text/html')
        elif path.endswith('.css'):
            self.serve_static_file(path.lstrip('/'), 'text/css')
        elif path.endswith('.js'):
            self.serve_static_file(path.lstrip('/'), 'application/javascript')
        elif path == '/api/markets':
            self.get_markets()
        elif path == '/api/vendors':
            self.get_vendors()
        elif path == '/api/allocations':
            self.get_allocations()
        elif path == '/api/sales':
            self.get_sales()
        elif path.startswith('/api/market/') and path.endswith('/details'):
            market_id = int(path.split('/')[3])
            self.get_market_details(market_id)
        else:
            self.send_response(404)
            self.end_headers()

    def serve_static_file(self, filename, content_type):
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                content = f.read()
            self.send_response(200)
            self.send_header('Content-Type', content_type)
            self.end_headers()
            self.wfile.write(content.encode('utf-8'))
        except FileNotFoundError:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path
        
        content_length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_length).decode('utf-8')
        data = json.loads(body) if body else {}
        
        if path == '/api/markets':
            self.create_market(data)
        elif path == '/api/vendors':
            self.create_vendor(data)
        elif path == '/api/allocations':
            self.create_allocation(data)
        elif path == '/api/sales':
            self.create_sale(data)
        else:
            self.send_response(404)
            self.end_headers()

    def do_DELETE(self):
        parsed = urlparse(self.path)
        path = parsed.path
        
        if path.startswith('/api/markets/'):
            market_id = int(path.split('/')[-1])
            self.delete_market(market_id)
        elif path.startswith('/api/vendors/'):
            vendor_id = int(path.split('/')[-1])
            self.delete_vendor(vendor_id)
        elif path.startswith('/api/allocations/'):
            allocation_id = int(path.split('/')[-1])
            self.delete_allocation(allocation_id)
        else:
            self.send_response(404)
            self.end_headers()

    def get_markets(self):
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM markets ORDER BY date DESC')
        markets = [dict(row) for row in cursor.fetchall()]
        conn.close()
        self.send_json_response(markets)

    def create_market(self, data):
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute(
            'INSERT INTO markets (name, date, location, total_booths) VALUES (?, ?, ?, ?)',
            (data['name'], data['date'], data['location'], data['total_booths'])
        )
        conn.commit()
        conn.close()
        self.send_json_response({'success': True})

    def delete_market(self, market_id):
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute('DELETE FROM sales WHERE market_id = ?', (market_id,))
        cursor.execute('DELETE FROM booth_allocations WHERE market_id = ?', (market_id,))
        cursor.execute('DELETE FROM markets WHERE id = ?', (market_id,))
        conn.commit()
        conn.close()
        self.send_json_response({'success': True})

    def get_vendors(self):
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM vendors ORDER BY name')
        vendors = [dict(row) for row in cursor.fetchall()]
        conn.close()
        self.send_json_response(vendors)

    def create_vendor(self, data):
        if data.get('category') not in VALID_CATEGORIES:
            self.send_json_response({'success': False, 'error': f'品类无效，只能是：{"/".join(VALID_CATEGORIES)}'}, 400)
            return
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute(
            'INSERT INTO vendors (name, phone, category) VALUES (?, ?, ?)',
            (data['name'], data['phone'], data['category'])
        )
        conn.commit()
        conn.close()
        self.send_json_response({'success': True})

    def delete_vendor(self, vendor_id):
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute('DELETE FROM sales WHERE vendor_id = ?', (vendor_id,))
        cursor.execute('DELETE FROM booth_allocations WHERE vendor_id = ?', (vendor_id,))
        cursor.execute('DELETE FROM vendors WHERE id = ?', (vendor_id,))
        conn.commit()
        conn.close()
        self.send_json_response({'success': True})

    def get_allocations(self):
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute('''
            SELECT ba.*, m.name as market_name, v.name as vendor_name
            FROM booth_allocations ba
            JOIN markets m ON ba.market_id = m.id
            JOIN vendors v ON ba.vendor_id = v.id
            ORDER BY m.date DESC, ba.booth_number
        ''')
        allocations = [dict(row) for row in cursor.fetchall()]
        conn.close()
        self.send_json_response(allocations)

    def create_allocation(self, data):
        market_id = data['market_id']
        booth_number = data['booth_number']
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute('SELECT total_booths FROM markets WHERE id = ?', (market_id,))
        row = cursor.fetchone()
        if not row:
            conn.close()
            self.send_json_response({'success': False, 'error': '集市不存在'}, 400)
            return
        total_booths = row[0]
        if not isinstance(booth_number, int) or booth_number < 1 or booth_number > total_booths:
            conn.close()
            self.send_json_response({'success': False, 'error': f'摊位号必须在1到{total_booths}之间'}, 400)
            return
        try:
            cursor.execute(
                'INSERT INTO booth_allocations (market_id, booth_number, vendor_id) VALUES (?, ?, ?)',
                (market_id, booth_number, data['vendor_id'])
            )
            conn.commit()
            self.send_json_response({'success': True})
        except sqlite3.IntegrityError:
            self.send_json_response({'success': False, 'error': '该摊位已被分配'}, 400)
        finally:
            conn.close()

    def delete_allocation(self, allocation_id):
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute('DELETE FROM booth_allocations WHERE id = ?', (allocation_id,))
        conn.commit()
        conn.close()
        self.send_json_response({'success': True})

    def get_sales(self):
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute('''
            SELECT s.*, m.name as market_name, v.name as vendor_name
            FROM sales s
            JOIN markets m ON s.market_id = m.id
            JOIN vendors v ON s.vendor_id = v.id
            ORDER BY s.sale_date DESC, s.id DESC
        ''')
        sales = [dict(row) for row in cursor.fetchall()]
        conn.close()
        self.send_json_response(sales)

    def create_sale(self, data):
        if not isinstance(data.get('amount'), int) or data['amount'] < 0:
            self.send_json_response({'success': False, 'error': '销售额必须为非负整数'}, 400)
            return
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute(
            'INSERT INTO sales (market_id, vendor_id, amount, sale_date) VALUES (?, ?, ?, ?)',
            (data['market_id'], data['vendor_id'], data['amount'], data['sale_date'])
        )
        conn.commit()
        conn.close()
        self.send_json_response({'success': True})

    def get_market_details(self, market_id):
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM markets WHERE id = ?', (market_id,))
        market = dict(cursor.fetchone())
        
        cursor.execute('''
            SELECT DISTINCT v.*, ba.booth_number
            FROM booth_allocations ba
            JOIN vendors v ON ba.vendor_id = v.id
            WHERE ba.market_id = ?
            ORDER BY ba.booth_number
        ''', (market_id,))
        vendors = [dict(row) for row in cursor.fetchall()]
        
        vendor_ids = [v['id'] for v in vendors]
        if vendor_ids:
            placeholders = ','.join('?' * len(vendor_ids))
            cursor.execute(f'''
                SELECT vendor_id, SUM(amount) as total_sales
                FROM sales
                WHERE market_id = ? AND vendor_id IN ({placeholders})
                GROUP BY vendor_id
            ''', [market_id] + vendor_ids)
            sales_map = {row['vendor_id']: row['total_sales'] for row in cursor.fetchall()}
        else:
            sales_map = {}
        
        for v in vendors:
            v['total_sales'] = sales_map.get(v['id'], 0)
        
        total_sales = sum(v['total_sales'] for v in vendors)
        
        conn.close()
        self.send_json_response({
            'market': market,
            'vendors': vendors,
            'total_sales': total_sales
        })

    def log_message(self, format, *args):
        pass

if __name__ == '__main__':
    init_db()
    server = HTTPServer(('localhost', 8400), MarketHandler)
    print('Server running at http://localhost:8400')
    server.serve_forever()
