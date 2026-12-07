"""Консольный запуск и HTTP-сервис СППР «ConfigAdvisor».

python3 -m config_advisor.cli --input data/sample_case.json
python3 -m config_advisor.cli --serve --port 8080
"""
from __future__ import annotations

import argparse
import json
import os
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, HTTPServer

from .catalog import load_case, parse_case
from .engine import commissioning_checklist, recommend

INSTANCE_ID = os.environ.get("INSTANCE_ID", "advisor-local")


def build_report(req, catalog) -> dict:
    recs, rejected = recommend(req, catalog)
    best = recs[0] if recs else None
    checklist = []
    if best:
        cfg = next(c for c in catalog if c.code == best.config_code)
        checklist = commissioning_checklist(req, cfg, best.power)
    return {"instance": INSTANCE_ID, "project": req.project_code,
            "recommendations": [asdict(r) for r in recs],
            "rejected": rejected, "checklist": checklist}


def print_report(report: dict) -> None:
    print(f"Проект {report['project']} | узел {report['instance']}")
    print(f"{'Ранг':<5}{'Конфигурация':<14}{'Балл':>7}{'P пол, Вт':>11}"
          f"{'P сети, Вт':>12}{'КПД':>8}{'Цена, тыс. руб':>16}")
    for r in report["recommendations"]:
        p = r["power"]
        print(f"{r['rank']:<5}{r['config_code']:<14}{r['score']:>7.2f}"
              f"{p['useful_w']:>11.1f}{p['grid_w']:>12.1f}"
              f"{p['total_eff']:>8.1%}{r['total_price_rub'] / 1000:>16,.0f}")
    for code, reasons in report["rejected"].items():
        print(f"Отклонено {code}: {'; '.join(reasons)}")
    if report["recommendations"]:
        print("Рекомендация:", report["recommendations"][0]["text"])
        print("Чек-лист подготовки к эксплуатации:")
        for i, item in enumerate(report["checklist"], 1):
            print(f"  {i}. {item}")


class Handler(BaseHTTPRequestHandler):
    sample_path = "data/sample_case.json"

    def _send(self, code: int, body: dict) -> None:
        raw = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):  # noqa: N802
        if self.path == "/health":
            self._send(200, {"status": "ok", "instance": INSTANCE_ID})
        elif self.path == "/api/recommendations":
            self._send(200, build_report(*load_case(self.sample_path)))
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self):  # noqa: N802
        if self.path != "/api/recommendations":
            self._send(404, {"error": "not found"})
            return
        try:
            length = int(self.headers.get("Content-Length", 0))
            data = json.loads(self.rfile.read(length))
            self._send(200, build_report(*parse_case(data)))
        except (ValueError, KeyError, TypeError) as exc:
            self._send(400, {"error": str(exc)})

    def log_message(self, fmt, *args):
        print(f"[{INSTANCE_ID}] {self.address_string()} {fmt % args}")


def main() -> None:
    parser = argparse.ArgumentParser(description="СППР выбора конфигурации")
    parser.add_argument("--input", default="data/sample_case.json")
    parser.add_argument("--serve", action="store_true")
    parser.add_argument("--port", type=int, default=int(os.environ.get("API_PORT", 8080)))
    args = parser.parse_args()
    if args.serve:
        Handler.sample_path = args.input
        print(f"[{INSTANCE_ID}] HTTP-сервис запущен на порту {args.port}")
        HTTPServer(("0.0.0.0", args.port), Handler).serve_forever()
    else:
        print_report(build_report(*load_case(args.input)))


if __name__ == "__main__":
    main()
