import csv
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit


def load_data(directory):
    root = Path(directory)
    with open(root / "revenue_by_category.csv", encoding="utf-8", newline="") as stream:
        revenue = [
            {"category": row["category"], "revenue": f"{float(row['revenue']):.2f}"}
            for row in csv.DictReader(stream)
        ]
    revenue.sort(key=lambda row: row["category"])
    with open(root / "dashboard_dataset.csv", encoding="utf-8", newline="") as stream:
        dashboard = [
            {
                "category": row["category"],
                "revenue": f"{float(row['revenue']):.2f}",
                "rank": int(row["rank"]),
                "pct_share": f'{float(row["pct_share"]):.2f}',
            }
            for row in csv.DictReader(stream)
        ]
    dashboard.sort(key=lambda row: row["rank"])
    summary = json.loads((root / "pipeline_summary.json").read_text(encoding="utf-8"))
    return revenue, dashboard, summary


def make_server(directory, port):
    revenue, dashboard, summary = load_data(directory)
    revenue_by_name = {row["category"]: row for row in revenue}

    class Handler(BaseHTTPRequestHandler):
        def _json(self, status, value):
            payload = json.dumps(value, ensure_ascii=False, sort_keys=True).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def do_GET(self):
            path = unquote(urlsplit(self.path).path)
            if path == "/health":
                self._json(200, {"status": "ok"})
            elif path == "/receita-por-categoria":
                self._json(200, revenue)
            elif path.startswith("/receita-por-categoria/"):
                category = path.removeprefix("/receita-por-categoria/")
                if category in revenue_by_name:
                    self._json(200, revenue_by_name[category])
                else:
                    self._json(404, {"erro": "Categoria não encontrada"})
            elif path == "/top-categorias":
                self._json(200, dashboard)
            elif path == "/resumo":
                self._json(200, summary)
            else:
                self._json(404, {"erro": "Caminho não encontrado"})

        def _method_not_allowed(self):
            self._json(405, {"erro": "Método não permitido"})

        do_POST = _method_not_allowed
        do_PUT = _method_not_allowed
        do_PATCH = _method_not_allowed
        do_DELETE = _method_not_allowed
        do_OPTIONS = _method_not_allowed
        do_HEAD = _method_not_allowed

        def log_message(self, _format, *_args):
            return

    return ThreadingHTTPServer(("0.0.0.0", port), Handler)


def serve(directory, port):
    server = make_server(directory, port)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
