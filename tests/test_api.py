import json
import threading
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from src.api import make_server


def test_api_responses_and_errors(tmp_path):
    (tmp_path / "revenue_by_category.csv").write_text(
        "category,revenue\ncasa,12.5\n", encoding="utf-8"
    )
    (tmp_path / "dashboard_dataset.csv").write_text(
        "category,revenue,rank,pct_share\ncasa,12.50,1,100.00\n", encoding="utf-8"
    )
    (tmp_path / "pipeline_summary.json").write_text('{"top_category":"casa"}', encoding="utf-8")
    server = make_server(tmp_path, 0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_port}"
    try:
        with urlopen(base + "/health") as response:
            assert json.load(response) == {"status": "ok"}
        with urlopen(base + "/receita-por-categoria/casa") as response:
            assert json.load(response) == {"category": "casa", "revenue": "12.50"}
        try:
            urlopen(base + "/nao-existe")
            assert False, "esperava 404"
        except HTTPError as error:
            assert error.code == 404
            assert json.load(error) == {"erro": "Caminho não encontrado"}
        try:
            urlopen(Request(base + "/health", method="POST"))
            assert False, "esperava 405"
        except HTTPError as error:
            assert error.code == 405
            assert json.load(error) == {"erro": "Método não permitido"}
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)
