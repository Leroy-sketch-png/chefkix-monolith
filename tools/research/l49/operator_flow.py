"""Offline operator-run H4 flow.

This is deliberately local-only: assignments are server-owned, responses contain
only coded answers, and case/source material is supplied by a protected fixture.
It is not a participant deployment or approval artifact.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread
from typing import Any


@dataclass(frozen=True)
class AssignedCase:
    case_id: str
    condition: str
    ingredient: str
    compound: str
    source: str
    record: str | None


class FlowStore:
    def __init__(self, assignments: dict[str, AssignedCase]):
        self.assignments = assignments
        self.answers: dict[tuple[str, str], dict[str, Any]] = {}

    def case(self, participant: str, case_id: str, condition: str) -> AssignedCase:
        item = self.assignments.get(f"{participant}:{case_id}")
        if item is None or item.condition != condition:
            raise ValueError("assignment_mismatch")
        return item

    def submit(self, participant: str, case_id: str, condition: str, payload: dict[str, Any]) -> dict[str, str]:
        self.case(participant, case_id, condition)
        key = (participant, case_id)
        if key in self.answers:
            raise ValueError("duplicate_submission")
        answer = payload.get("answer")
        if answer is not None and answer not in {str(i) for i in range(1, 9)}:
            raise ValueError("invalid_answer")
        self.answers[key] = {"answer": answer, "usefulness": payload.get("usefulness"), "confidence": payload.get("confidence")}
        return {"status": "saved", "caseId": case_id}


def make_handler(store: FlowStore):
    class Handler(BaseHTTPRequestHandler):
        def _json(self, status: int, body: dict[str, Any]) -> None:
            raw = json.dumps(body, separators=(",", ":")).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self) -> None:  # noqa: N802
            parts = self.path.strip("/").split("/")
            if len(parts) != 5 or parts[:3] != ["case", parts[1], "assigned"]:
                self._json(404, {"error": "not_found"}); return
            participant, _, case_id, condition = parts[1], parts[2], parts[3], parts[4]
            try:
                item = store.case(participant, case_id, condition)
            except ValueError as exc:
                self._json(403, {"error": str(exc)}); return
            self._json(200, {"caseId": item.case_id, "condition": item.condition, "ingredient": item.ingredient,
                             "compound": item.compound, "source": item.source,
                             "record": item.record if item.condition == "displayed" else None})

        def do_POST(self) -> None:  # noqa: N802
            parts = self.path.strip("/").split("/")
            if len(parts) != 5 or parts[0] != "case" or parts[2] != "answer":
                self._json(404, {"error": "not_found"}); return
            participant, case_id, condition = parts[1], parts[3], parts[4]
            try:
                size = int(self.headers.get("Content-Length", "0"))
                payload = json.loads(self.rfile.read(size) or b"{}")
                result = store.submit(participant, case_id, condition, payload)
            except (ValueError, json.JSONDecodeError) as exc:
                self._json(403, {"error": str(exc)}); return
            self._json(200, result)

        def log_message(self, *_args: Any) -> None:
            return

    return Handler


def serve(store: FlowStore) -> HTTPServer:
    server = HTTPServer(("127.0.0.1", 0), make_handler(store))
    Thread(target=server.serve_forever, daemon=True).start()
    return server
