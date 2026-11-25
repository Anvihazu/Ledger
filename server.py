import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any

import storage


class Account_handler(BaseHTTPRequestHandler):
    def send_json(self, status_code: int, payload: dict[str, Any]) -> None:
        body = (json.dumps(payload) + "\n").encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        try:
            if self.path.startswith("/balance/"):
                owner = self.path.removeprefix("/balance/")
                accounts = storage.load_accounts("accounts.json")
                balance = next(
                    (acc.balance for acc in accounts if acc.owner == owner), None
                )
                if balance is None:
                    self.send_json(404, {"error": "Owner not found!"})
                else:
                    self.send_json(200, {"balance": balance})
            elif self.path == "/":
                self.send_json(
                    200,
                    {
                        "status": "ok",
                        "service": "Balance API",
                        "endpoints": ["GET /balance/<owner>"],
                    },
                )
            else:
                self.send_json(
                    404,
                    {
                        "error": "Not Found",
                        "detail": f"Path '{self.path}' does not exist",
                    },
                )
        except storage.CorruptedStorage:
            self.send_json(
                500,
                {"error": "Internal Server Error", "detail": "Corrupted storage file"},
            )


if __name__ == "__main__":
    try:
        server = HTTPServer(("", 8000), Account_handler)
        server.serve_forever()
    except KeyboardInterrupt:
        print("Work done!")
