"""Offline operator-run H4 flow.

This is deliberately local-only: assignments are server-owned, responses contain
only coded answers, and case/source material is supplied by a protected fixture.
It is not a participant deployment or approval artifact.
"""
from __future__ import annotations

import hashlib
import json
import os
import secrets
import tempfile
from dataclasses import asdict, dataclass
from html import escape
from pathlib import Path
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread
from typing import Any
from urllib.parse import urlsplit


@dataclass(frozen=True)
class AssignedCase:
    case_id: str
    condition: str
    ingredient: str
    compound: str
    source: str
    record: str | None
    context: str = ""


class FlowStore:
    def __init__(self, assignments: dict[str, AssignedCase], persist_path: str | None = None):
        self.assignments = dict(assignments)
        payload = [(key, asdict(item)) for key, item in self.assignments.items()]
        self.assignment_sha256 = hashlib.sha256(
            json.dumps(payload, sort_keys=True).encode("utf-8")
        ).hexdigest()
        self.answers: dict[tuple[str, str], dict[str, Any]] = {}
        self.sessions: dict[str, str] = {}
        self.withdrawals: dict[str, str] = {}
        self.withdrawn: set[str] = set()
        self.max_sessions = 24
        self.persist_path = persist_path
        if persist_path and os.path.exists(persist_path):
            with open(persist_path, encoding="utf-8") as stream:
                for line in stream:
                    item = json.loads(line)
                    if item.get("assignmentSha256") != self.assignment_sha256:
                        raise ValueError("ledger_assignment_mismatch")
                    if item.get("kind") == "session":
                        self.sessions[item["tokenHash"]] = item["participant"]
                        if item.get("withdrawalHash"):
                            self.withdrawals[item["withdrawalHash"]] = item["participant"]
                        continue
                    if item.get("kind") == "withdrawal":
                        participant = item["participant"]
                        self.withdrawn.add(participant)
                        for key in list(self.answers):
                            if key[0] == participant:
                                del self.answers[key]
                        continue
                    participant, case_id = item["participant"], item["caseId"]
                    self.case(participant, case_id, item["condition"])
                    key = (participant, case_id)
                    if key in self.answers:
                        raise ValueError("duplicate_submission")
                    if self.next_case(participant).case_id != case_id:
                        raise ValueError("sequence_mismatch")
                    self.answers[key] = self.validate_response(item["response"])

    def next_case(self, participant: str) -> AssignedCase | None:
        if participant in self.withdrawn:
            return None
        for key, item in self.assignments.items():
            if key.startswith(f"{participant}:") and (participant, item.case_id) not in self.answers:
                return item
        return None

    def start_session(self, consent: bool) -> str:
        token, _ = self.start_session_with_withdrawal(consent)
        return token

    def start_session_with_withdrawal(self, consent: bool) -> tuple[str, str]:
        if consent is not True:
            raise ValueError("consent_required")
        if len(self.sessions) >= self.max_sessions:
            raise ValueError("session_capacity_reached")
        token = secrets.token_urlsafe(24)
        withdrawal_code = secrets.token_urlsafe(10)
        token_hash = hashlib.sha256(token.encode()).hexdigest()
        withdrawal_hash = hashlib.sha256(withdrawal_code.encode()).hexdigest()
        assigned = set(self.sessions.values())
        participants = sorted({key.split(":", 1)[0] for key in self.assignments if ":" in key and not key.startswith("template:")})
        participant = next((item for item in participants if item not in assigned), None)
        if participant is None:
            raise ValueError("no_frozen_participant_slot")
        self.sessions[token_hash] = participant
        self.withdrawals[withdrawal_hash] = participant
        if self.persist_path:
            with open(self.persist_path, "a", encoding="utf-8") as stream:
                stream.write(json.dumps({"kind": "session", "tokenHash": token_hash, "withdrawalHash": withdrawal_hash, "participant": participant, "assignmentSha256": self.assignment_sha256}) + "\n")
                stream.flush(); os.fsync(stream.fileno())
            try: os.chmod(self.persist_path, 0o600)
            except OSError: pass
        return token, withdrawal_code

    def withdraw(self, withdrawal_code: str) -> str:
        participant = self.withdrawals.get(hashlib.sha256(withdrawal_code.encode()).hexdigest())
        if participant is None:
            raise ValueError("invalid_withdrawal_code")
        if participant in self.withdrawn:
            return participant
        if self.persist_path:
            ledger = Path(self.persist_path)
            rows = [json.loads(line) for line in ledger.read_text(encoding="utf-8").splitlines()]
            rows = [row for row in rows if row.get("participant") != participant or "response" not in row]
            rows.append({"kind": "withdrawal", "participant": participant,
                         "assignmentSha256": self.assignment_sha256})
            tmp = None
            try:
                with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=ledger.parent,
                                                 delete=False) as stream:
                    tmp = Path(stream.name)
                    for row in rows:
                        stream.write(json.dumps(row) + "\n")
                    stream.flush()
                    os.fsync(stream.fileno())
                tmp.replace(ledger)
            finally:
                if tmp:
                    tmp.unlink(missing_ok=True)
        self.withdrawn.add(participant)
        for key in list(self.answers):
            if key[0] == participant:
                del self.answers[key]
        return participant

    def participant_for(self, token: str) -> str:
        participant = self.sessions.get(hashlib.sha256(token.encode()).hexdigest())
        if participant is None:
            raise ValueError("invalid_session")
        return participant

    def case(self, participant: str, case_id: str, condition: str) -> AssignedCase:
        item = self.assignments.get(f"{participant}:{case_id}")
        if item is None or item.condition != condition:
            raise ValueError("assignment_mismatch")
        return item

    @staticmethod
    def validate_response(payload: dict[str, Any]) -> dict[str, Any]:
        answer = payload.get("answer")
        if answer is not None and (not isinstance(answer, str) or answer not in "12345678" or len(answer) != 1):
            raise ValueError("invalid_answer")
        ratings = {field: payload.get(field) for field in ("usefulness", "confidence")}
        if any(value is not None and (type(value) is not int or not 1 <= value <= 5) for value in ratings.values()):
            raise ValueError("invalid_rating")
        return {"answer": answer, **ratings}

    def submit(self, participant: str, case_id: str, condition: str, payload: dict[str, Any]) -> dict[str, str]:
        self.case(participant, case_id, condition)
        key = (participant, case_id)
        if key in self.answers:
            raise ValueError("duplicate_submission")
        if self.next_case(participant).case_id != case_id:
            raise ValueError("sequence_mismatch")
        response = self.validate_response(payload)
        if self.persist_path:
            os.makedirs(os.path.dirname(self.persist_path) or ".", exist_ok=True)
            with open(self.persist_path, "a", encoding="utf-8") as stream:
                stream.write(json.dumps({
                    "participant": participant, "caseId": case_id, "condition": condition,
                    "assignmentSha256": self.assignment_sha256, "response": response,
                }) + "\n")
                stream.flush()
                os.fsync(stream.fileno())
            try:
                os.chmod(self.persist_path, 0o600)
            except OSError:
                pass
        self.answers[key] = response
        return {"status": "saved", "caseId": case_id}


@dataclass(frozen=True)
class EnrollmentNotice:
    consent_notice: str
    contact: str
    retention: str
    withdrawal: str
    cutoff: str


def browser_page(base_path: str = "", enrollment: EnrollmentNotice | None = None) -> str:
    page = """<!doctype html><html lang='vi'><meta charset='utf-8'><meta name='viewport' content='width=device-width, initial-scale=1'><title>H4</title>
<main><h1>H4</h1><section id='consent'><p>Đây là bản chạy cục bộ phục vụ kiểm tra kỹ thuật. Không nhập tên hoặc thông tin cá nhân.</p><label><input id='agree' type='checkbox'> Tôi đồng ý tiếp tục bản chạy thử cục bộ.</label><br><button id='start'>Bắt đầu</button></section><p id='case'>Chưa bắt đầu.</p>
<form id='f' hidden><fieldset><legend>Chỉ dựa vào thông tin hiển thị trong tình huống này, nhận định nào có căn cứ nhất?</legend>
<label><input name='answer' value='1' type='radio'> Nguồn ghi nhận hợp chất đang xét trong nguyên liệu được nêu.</label><br>
<label><input name='answer' value='2' type='radio'> Nguyên liệu được nêu không chứa hợp chất đang xét.</label><br>
<label><input name='answer' value='3' type='radio'> Nguyên liệu được nêu phù hợp để thay thế trong công thức này.</label><br>
<label><input name='answer' value='4' type='radio'> Nguyên liệu được nêu tương đương với nguyên liệu gốc về cảm quan hoặc công dụng khi nấu.</label><br>
<label><input name='answer' value='5' type='radio'> Nguyên liệu được nêu mang lại lợi ích dinh dưỡng.</label><br>
<label><input name='answer' value='6' type='radio'> Đã xác định được tình trạng liên quan đến dị ứng của nguyên liệu được nêu.</label><br>
<label><input name='answer' value='7' type='radio'> Việc thay thế này an toàn.</label><br>
<label><input name='answer' value='8' type='radio'> Thông tin hiển thị không đủ để xác định nguồn có ghi nhận hợp chất đang xét trong nguyên liệu được nêu hay không.</label><br>
<label><input name='answer' value='' type='radio'> Bỏ qua</label><br>
<label>Thông tin hiển thị hữu ích đến mức nào để bạn trả lời câu hỏi trên?
<input name='usefulness' type='number' min='1' max='5'> (1: hoàn toàn không hữu ích; 5: cực kỳ hữu ích)</label><br>
<label>Bạn tự tin đến mức nào rằng thông tin hiển thị hỗ trợ câu trả lời bạn chọn?
<input name='confidence' type='number' min='1' max='5'> (1: hoàn toàn không tự tin; 5: cực kỳ tự tin)</label><br>
<button>Lưu và tiếp tục</button> <button id='stop' type='button'>Dừng</button></fieldset></form><p id='status' role='status'></p><p id='withdrawal-code' hidden></p></main>
<script>const basePath="";const sessionKey=basePath+':h4SessionToken';let token=sessionStorage.getItem(sessionKey),current;
let stopped=false;
function sessionRequest(route,options={}){return fetch(basePath+route,{...options,headers:{...options.headers,Authorization:'Bearer '+token}})}
function showWithdrawalCode(code){if(!code)return;const node=document.querySelector('#withdrawal-code');node.textContent='Mã rút dữ liệu của bạn: '+code;node.hidden=false}
async function next(){let r=await sessionRequest('/next');let d=await r.json();if(stopped)return;current=d.caseId||null;document.querySelector('#case').textContent=d.caseId?[d.context,d.ingredient,d.compound,d.source,d.record??'Không hiển thị trong bản ghi này'].filter(Boolean).join(' · '):'Đã hết tình huống.';document.querySelector('#f').reset();document.querySelector('#f').hidden=!d.caseId}
document.querySelector('#start').onclick=async()=>{const eligible=document.querySelector('#eligible');if(!document.querySelector('#agree').checked||(eligible&&!eligible.checked)){document.querySelector('#case').textContent='Vui lòng kiểm tra điều kiện tham gia và xác nhận đồng ý.';return}let r=await fetch(basePath+'/start',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({consent:true,eligible:eligible?.checked??false})});let d=await r.json();if(!r.ok){document.querySelector('#case').textContent='Không thể bắt đầu.';return}token=d.sessionToken;sessionStorage.setItem(sessionKey,token);if(d.withdrawalCode){sessionStorage.setItem(sessionKey+':withdrawal',d.withdrawalCode);showWithdrawalCode(d.withdrawalCode)}document.querySelector('#consent').hidden=true;next()};
document.querySelector('#stop').onclick=()=>{stopped=true;current=null;document.querySelector('#f').hidden=true;document.querySelector('#case').textContent='Đã dừng.';document.querySelector('#status').textContent=''};
document.querySelector('#f').onsubmit=async e=>{e.preventDefault();if(stopped||!current)return;let d=Object.fromEntries(new FormData(e.target));d.answer=d.answer||null;for(const k of ['usefulness','confidence'])d[k]=d[k]?Number(d[k]):null;let r=await sessionRequest('/answer',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({caseId:current,...d})});if(stopped)return;document.querySelector('#status').textContent=r.ok?'Đã lưu.':'Chưa lưu được.';if(r.ok)await next()};
if(token){showWithdrawalCode(sessionStorage.getItem(sessionKey+':withdrawal'));document.querySelector('#consent').hidden=true;next()}</script></html>"""
    encoded_base = json.dumps(base_path).replace("<", "\\u003c")
    if enrollment:
        terms = (
            f"<p>{escape(enrollment.consent_notice)}</p>"
            f"<p>Liên hệ: {escape(enrollment.contact)}</p>"
            f"<p>Lưu dữ liệu: {escape(enrollment.retention)}</p>"
            f"<p>Dừng hoặc rút dữ liệu: {escape(enrollment.withdrawal)}</p>"
            f"<p>Hạn nhận phản hồi: {escape(enrollment.cutoff)}</p>"
            "<label><input id='eligible' type='checkbox'> Tôi từ 18 tuổi trở lên và có tham gia nấu ăn.</label><br>"
        )
        page = page.replace(
            "<p>Đây là bản chạy cục bộ phục vụ kiểm tra kỹ thuật. Không nhập tên hoặc thông tin cá nhân.</p>",
            terms, 1,
        ).replace(
            "Tôi đồng ý tiếp tục bản chạy thử cục bộ.",
            "Tôi đã đọc thông tin và tự nguyện đồng ý tham gia.", 1,
        )
    return page.replace('const basePath=""', f"const basePath={encoded_base}", 1)


def make_handler(store: FlowStore, *, sequential_only: bool = False, base_path: str = "",
                 enrollment: EnrollmentNotice | None = None):
    base_path = "/" + base_path.strip("/") if base_path.strip("/") else ""
    class Handler(BaseHTTPRequestHandler):
        def _participant(self, parts: list[str]) -> str:
            if len(parts) == 1:
                auth = self.headers.get("Authorization", "")
                if not auth.startswith("Bearer "):
                    raise ValueError("invalid_session")
                return store.participant_for(auth[7:])
            if enrollment:
                raise ValueError("session_token_must_not_be_in_url")
            return store.participant_for(parts[1]) if sequential_only else parts[1]

        def _request_path(self) -> str:
            path = urlsplit(self.path).path
            if base_path:
                if path == base_path:
                    return "/"
                if not path.startswith(base_path + "/"):
                    return "!outside-base"
                path = path[len(base_path):]
            return path or "/"
        def _json(self, status: int, body: dict[str, Any]) -> None:
            raw = json.dumps(body, separators=(",", ":")).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def _page(self) -> None:
            body = browser_page(base_path, enrollment).encode("utf-8")
            self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)

        def do_GET(self) -> None:  # noqa: N802
            request_path = self._request_path()
            parts = request_path.strip("/").split("/")
            if request_path in ("", "/"):
                self._page(); return
            if len(parts) in (1, 2) and parts[0] == "next":
                try: participant = self._participant(parts)
                except ValueError as exc: self._json(403, {"error": str(exc)}); return
                item = store.next_case(participant)
                if item is None: self._json(200, {"caseId": None}); return
                self._json(200, {"caseId": item.case_id, "condition": item.condition, "ingredient": item.ingredient, "compound": item.compound, "source": item.source, "context": item.context, "record": item.record if item.condition == "displayed" else None}); return
            if sequential_only:
                self._json(404, {"error": "not_found"}); return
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
            if sequential_only:
                origin = self.headers.get("Origin")
                host = self.headers.get("Host", f"127.0.0.1:{self.server.server_port}")
                scheme = self.headers.get("X-Forwarded-Proto", "http").split(",", 1)[0].strip()
                expected = f"{scheme}://{host}"
                local = f"http://127.0.0.1:{self.server.server_port}"
                if self.headers.get_content_type() != "application/json" or origin not in (None, local, expected):
                    self._json(403, {"error": "invalid_request_origin_or_type"}); return
            request_path = self._request_path()
            if request_path == "/start":
                try:
                    size = int(self.headers.get("Content-Length", "0")); payload = json.loads(self.rfile.read(size) or b"{}")
                    if not isinstance(payload, dict):
                        raise ValueError("invalid_consent")
                    if enrollment and payload.get("eligible") is not True:
                        raise ValueError("eligibility_required")
                    token, withdrawal_code = store.start_session_with_withdrawal(payload.get("consent") is True)
                except (ValueError, json.JSONDecodeError) as exc:
                    self._json(403, {"error": str(exc)}); return
                self._json(200, {"sessionToken": token, "withdrawalCode": withdrawal_code}); return
            parts = request_path.strip("/").split("/")
            if len(parts) in (1, 2) and parts[0] == "answer":
                try: participant = self._participant(parts)
                except ValueError as exc: self._json(403, {"error": str(exc)}); return
                try:
                    size = int(self.headers.get("Content-Length", "0")); payload = json.loads(self.rfile.read(size) or b"{}")
                    item = store.next_case(participant)
                    if item is None or payload.get("caseId") != item.case_id: raise ValueError("sequence_mismatch")
                    result = store.submit(participant, item.case_id, item.condition, payload)
                except (ValueError, json.JSONDecodeError) as exc:
                    self._json(403, {"error": str(exc)}); return
                self._json(200, result); return
            if sequential_only or len(parts) != 5 or parts[0] != "case" or parts[2] != "answer":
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


def serve(store: FlowStore, *, sequential_only: bool = False, host: str = "127.0.0.1", port: int = 0,
          base_path: str = "", enrollment: EnrollmentNotice | None = None) -> HTTPServer:
    server = HTTPServer((host, port), make_handler(
        store, sequential_only=sequential_only, base_path=base_path, enrollment=enrollment,
    ))
    Thread(target=server.serve_forever, daemon=True).start()
    return server
