from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from secrets import token_hex
from threading import Lock
import json
import re


class Warehouse:
    def __init__(self):
        self.items = {}
        self.log = []
        self.sessions = set()
        self.lock = Lock()
        for sku, name, a, b in [
            ("BX-01", "Коробка S", 32, 12),
            ("BX-02", "Коробка M", 18, 8),
            ("TP-04", "Лента упаковочная", 9, 0),
            ("LB-10", "Этикетки 58 × 40", 46, 22),
        ]:
            self.items[sku] = {"name": name, "A": a, "B": b}

    def handle(self, route, data, token):
        if route == "/login":
            if data != {"user": "demo", "password": "demo"}:
                return 401, {"error": "Проверьте логин и пароль"}
            key = token_hex(24)
            self.sessions.add(key)
            return 200, {"token": key}
        if token not in self.sessions:
            return 401, {"error": "Войдите в систему"}
        if route == "/logout":
            self.sessions.remove(token)
            return 200, {}
        if route == "/stock":
            return 200, {"items": self.items, "log": self.log[-10:][::-1]}
        sku = data.get("sku")
        if not isinstance(sku, str) or not re.fullmatch("[A-Z0-9-]{2,16}", sku):
            return 400, {"error": "Проверьте артикул"}
        if route in ("/create", "/rename"):
            name = data.get("name")
            if not isinstance(name, str) or not 1 <= len(name.strip()) <= 60:
                return 400, {"error": "Проверьте название"}
            if route == "/create":
                if sku in self.items:
                    return 409, {"error": "Артикул уже существует"}
                self.items[sku] = {"A": 0, "B": 0}
            elif sku not in self.items:
                return 404, {"error": "Товар не найден"}
            self.items[sku]["name"] = name.strip()
        elif route in ("/receive", "/ship", "/move", "/count"):
            if sku not in self.items:
                return 404, {"error": "Товар не найден"}
            item = self.items[sku]
            q, src, dst = map(data.get, ("qty", "bin", "to"))
            if type(q) is not int or not (0 if route == "/count" else 1) <= q <= 999999:
                return 400, {"error": "Проверьте количество"}
            if src not in ("A", "B") or (route == "/move" and (src == dst or dst not in ("A", "B"))):
                return 400, {"error": "Проверьте ячейки"}
            if route in ("/move", "/ship") and item[src] < q:
                return 409, {"error": "Недостаточно товара в ячейке"}
            if route == "/count":
                item[src] = q
            else:
                item[src] += q if route == "/receive" else -q
                if route == "/move":
                    item[dst] += q
        else:
            return 404, {"error": "Нет операции"}
        self.log.append({**data, "op": route})
        return 200, self.items[sku]


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/":
            return self.send_error(404)
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(Path(__file__).with_name("index.html").read_bytes())

    def do_POST(self):
        try:
            n = int(self.headers.get("Content-Length", 0))
            if not 0 < n <= 8192:
                raise ValueError
            data = json.loads(self.rfile.read(n))
            if not isinstance(data, dict):
                raise ValueError
        except ValueError:
            status, body = 400, b'{"error":"Invalid JSON"}'
        else:
            db = self.server.db
            with db.lock:
                status, result = db.handle(self.path, data, self.headers.get("X-Session"))
                body = json.dumps(result).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body)


def make_server(port=0):
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.db = Warehouse()
    return server


if __name__ == "__main__":
    with make_server(8765) as server:
        print("Binflow  http://127.0.0.1:8765   demo / demo")
        server.serve_forever()
