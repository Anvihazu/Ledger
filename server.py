import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any
from urllib.parse import (
    unquote,
    urlparse,
)

import storage
from account import (
    BoolAmount,
    FloatAmount,
    InsufficientFunds,
    InvalidReceiver,
    NoneAmount,
    SelfTransfer,
)
from cli import ERROR_MESSAGES

FILE_PATH = "accounts.json"

ERROR_STATUSES = {
    InsufficientFunds: 400,
    SelfTransfer: 400,
    InvalidReceiver: 404,
    FloatAmount: 400,
    BoolAmount: 400,
    NoneAmount: 400,
    TypeError: 400,
    ValueError: 400,
    storage.CorruptedStorage: 500,
}

STATUS_TITLES = {
    400: "Bad Request",
    404: "Not Found",
    500: "Internal Server Error",
}


class Account_handler(BaseHTTPRequestHandler):
    def send_json(self, status_code: int, payload: dict[str, Any]) -> None:
        body = (json.dumps(payload) + "\n").encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _get_clean_path(self) -> str:
        path = unquote(urlparse(self.path).path)
        return path if path == "/" else path.rstrip("/")

    def do_GET(self) -> None:
        try:
            clean_path = self._get_clean_path()
            if clean_path.startswith("/balance/"):
                owner = clean_path.removeprefix("/balance/")
                if not owner.strip():
                    self.send_json(
                        400,
                        {
                            "error": "Bad Request",
                            "detail": "Owner name cannot be empty",
                        },
                    )
                    return
                accounts = storage.load_accounts(FILE_PATH)
                balance = next(
                    (acc.balance for acc in accounts if acc.owner == owner), None
                )
                if balance is None:
                    self.send_json(
                        404, {"error": "Not Found", "detail": "Owner not found!"}
                    )
                else:
                    self.send_json(200, {"balance": balance})
            elif clean_path == "/":
                self.send_json(
                    200,
                    {
                        "status": "ok",
                        "service": "Balance API",
                        "endpoints": [
                            "GET /balance/<owner>",
                            "POST /deposit",
                        ],
                    },
                )
            else:
                self.send_json(
                    404,
                    {
                        "error": "Not Found",
                        "detail": f"Path '{clean_path}' does not exist",
                    },
                )
        except storage.CorruptedStorage:
            self.send_json(
                500,
                {"error": "Internal Server Error", "detail": "Corrupted storage file"},
            )

    def do_POST(self) -> None:
        try:
            clean_path = self._get_clean_path()
            if clean_path == "/deposit":
                accounts = storage.load_accounts(FILE_PATH)
                content_length = int(self.headers.get("Content-Length", 0))
                raw_body = self.rfile.read(content_length)
                data = json.loads(raw_body.decode("utf-8"))
                if not isinstance(data, dict):
                    self.send_json(
                        400, {"error": "Bad Request", "detail": "Expected JSON object"}
                    )
                    return
                owner = data["owner"]
                amount = data["amount"]
                account = next((acc for acc in accounts if acc.owner == owner), None)
                if account is None:
                    self.send_json(
                        404, {"error": "Not Found", "detail": "Owner not found!"}
                    )
                else:
                    account.deposit(amount)
                    storage.save_accounts(accounts, FILE_PATH)
                    self.send_json(
                        200,
                        {
                            "owner": account.owner,
                            "balance": account.balance,
                        },
                    )
            else:
                self.send_json(
                    404,
                    {
                        "error": "Not Found",
                        "detail": f"Path '{clean_path}' does not exist",
                    },
                )
        except tuple(ERROR_STATUSES.keys()) as err:
            status = ERROR_STATUSES.get(type(err), 400)
            title = STATUS_TITLES.get(status, "Error")
            detail = ERROR_MESSAGES.get(type(err), str(err))
            self.send_json(status, {"error": title, "detail": detail})
        except KeyError as err:
            self.send_json(
                400,
                {
                    "error": "Bad Request",
                    "detail": f"Missing required field: {err.args[0]}",
                },
            )
        except json.JSONDecodeError:
            self.send_json(
                400, {"error": "Bad Request", "detail": "Invalid JSON format"}
            )


if __name__ == "__main__":
    try:
        server = HTTPServer(("", 8000), Account_handler)
        server.serve_forever()
    except KeyboardInterrupt:
        print("Work done!")
