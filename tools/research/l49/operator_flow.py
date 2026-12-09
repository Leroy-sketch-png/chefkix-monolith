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

MAX_COMMENT_CHARS = 2000
OPENING_INSTRUCTIONS = (
    "Bạn sẽ xem lần lượt các tình huống ngắn. Mỗi tình huống có nguyên liệu, bối cảnh công thức, "
    "một hợp chất được ánh xạ đang được xem xét và thông tin từ một bản ghi nguồn được nêu tên. "
    "Chỉ dùng thông tin trong tình huống đó để trả lời. Chọn một câu được thông tin hỗ trợ tốt nhất. "
    "Bạn có thể bỏ qua câu hỏi hoặc dừng theo thông tin nghiên cứu và quy trình đồng ý tham gia đã cung cấp."
)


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
                    next_case = self.next_case(participant)
                    if next_case is None or next_case.case_id != case_id:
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
        comment = payload.get("comment")
        if comment is not None and (
            not isinstance(comment, str) or len(comment) > MAX_COMMENT_CHARS
        ):
            raise ValueError("invalid_comment")
        normalized_comment = comment.strip() if comment else None
        return {"answer": answer, **ratings, "comment": normalized_comment}

    def submit(self, participant: str, case_id: str, condition: str, payload: dict[str, Any]) -> dict[str, str]:
        self.case(participant, case_id, condition)
        key = (participant, case_id)
        if key in self.answers:
            raise ValueError("duplicate_submission")
        next_case = self.next_case(participant)
        if next_case is None or next_case.case_id != case_id:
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
    compensation: str


CASE_CARD_SCRIPT = """
function drawCase(card,d){
  if(!d.caseId){card.textContent='Đã hết tình huống.';return}
  const facts=document.createElement('dl');facts.className='case-facts';
  for(const [label,value] of [['Nguyên liệu',d.ingredient],['Hợp chất được ánh xạ',d.compound],
    ['Bối cảnh công thức',d.context],['Nguồn',d.source],
    ['Bản ghi giới hạn',d.record??'Không hiển thị trong bản ghi này.']]){
    const key=document.createElement('dt'),detail=document.createElement('dd');
    key.textContent=label;detail.textContent=value;facts.append(key,detail);
  }
  card.replaceChildren(facts);
}
"""


def browser_page(base_path: str = "", enrollment: EnrollmentNotice | None = None) -> str:
    page = """<!doctype html><html lang='vi'><meta charset='utf-8'><meta name='viewport' content='width=device-width, initial-scale=1'><title>Nghiên cứu khóa luận ChefKix</title>
<style>
:root{color-scheme:light;--ink:#18251f;--muted:#4d6156;--line:#d7e2da;--paper:#fff;--canvas:#f5f8f5;--green:#176343;--deep:#104b33;--accent:#d25231;font-family:system-ui,-apple-system,"Segoe UI",sans-serif;font-size:16px}
*{box-sizing:border-box}body{margin:0;background:var(--canvas);color:var(--ink);line-height:1.55}[hidden]{display:none!important}
.top{background:var(--paper);border-bottom:1px solid var(--line)}.top-inner{width:min(100% - 32px,720px);margin:auto;min-height:62px;display:flex;align-items:center;gap:10px}.brand{font-size:19px;font-weight:750}.top-label{margin-left:auto;font-size:13px;color:var(--muted);text-align:right}
main{width:min(100% - 32px,720px);margin:32px auto 56px}.intro{padding:0 0 22px;border-bottom:1px solid var(--line)}.eyebrow{margin:0 0 6px;color:var(--green);font-size:13px;font-weight:750}.intro h1{margin:0;font-size:32px;line-height:1.2;font-weight:750}
#consent{padding:20px 0 0}#consent>p{margin:0 0 16px}.terms{margin:0 0 18px;border-top:1px solid var(--line);border-bottom:1px solid var(--line);padding:12px 0;font-size:14px;color:var(--muted);overflow-wrap:anywhere}.terms p{margin:0 0 7px}.terms p:last-child{margin:0}.terms strong{color:var(--ink);font-weight:650}
label{min-width:0}.check,.choice{display:flex;align-items:flex-start;gap:10px;min-height:44px;padding:10px 12px;border:1px solid var(--line);border-radius:8px;background:var(--paper);margin:0 0 8px;cursor:pointer}.check:hover,.choice:hover{border-color:var(--green)}.check:has(input:checked),.choice:has(input:checked){background:#e9f5ee;border-color:var(--green)}
input[type=checkbox],input[type=radio]{accent-color:var(--green);width:18px;height:18px;flex:0 0 18px;margin:3px 0 0}button,input{font:inherit}button{border:1px solid var(--green);background:var(--green);color:white;border-radius:7px;font-weight:680;min-height:44px;padding:8px 16px;cursor:pointer}button:hover{background:var(--deep)}button:disabled{background:#e8eeea;border-color:var(--line);color:#4d6156;cursor:not-allowed}button:focus-visible,input:focus-visible{outline:3px solid var(--accent);outline-offset:3px}#start{margin-top:5px}#stop{background:var(--paper);color:var(--deep);border-color:var(--line)}#stop:hover{border-color:var(--green)}
#case{margin:18px 0 10px;overflow-wrap:anywhere}#case:empty,#status:empty{display:none}main:has(#consent[hidden]) #case{background:#e9f5ee;border-left:3px solid var(--green);padding:11px 13px;font-weight:620}
.case-facts{display:grid;grid-template-columns:max-content minmax(0,1fr);gap:5px 12px;margin:0}.case-facts dt{font-weight:700}.case-facts dd{margin:0;font-weight:500}.case-facts small{font-size:14px;color:var(--muted)}
form fieldset{margin:0;padding:0;border:0;min-inline-size:0}legend{margin:4px 0 10px;padding:0;font-size:17px;font-weight:700}.rating{display:grid;grid-template-columns:minmax(0,1fr) auto;align-items:center;gap:4px 12px;padding:10px 0;border-bottom:1px solid var(--line)}.rating input{grid-column:2;grid-row:1 / span 2;width:65px;min-height:44px;padding:6px;border:1px solid var(--line);border-radius:6px;color:var(--ink);background:var(--paper)}.rating small{color:var(--muted);font-size:13px}.comment{display:grid;gap:7px;padding:12px 0}.comment textarea{width:100%;min-height:88px;padding:9px;border:1px solid var(--line);border-radius:6px;color:var(--ink);background:var(--paper);font:inherit;resize:vertical}.comment textarea:focus-visible{outline:3px solid var(--accent);outline-offset:3px}.actions{display:flex;flex-wrap:wrap;gap:8px;margin:16px 0 0}
#status{margin:12px 0;color:var(--muted)}#withdrawal-code{font-size:14px;overflow-wrap:anywhere;color:var(--deep)}
@media(max-width:480px){.top-inner,main{width:calc(100% - 28px)}main{margin-top:22px}.intro h1{font-size:26px}.intro{padding-bottom:16px}#start{width:100%}.top-label{font-size:12px}}
</style>
<header class='top'><div class='top-inner'><svg aria-hidden='true' width='30' height='30' viewBox='0 0 48 48' fill='none'><rect width='48' height='48' rx='8' fill='#d25231'/><path d='M30 33a1 1 0 0 0 1-1v-5.35c0-.457.316-.844.727-1.041a4 4 0 0 0-2.134-7.589 5 5 0 0 0-9.186 0 4 4 0 0 0-2.134 7.589c.411.198.727.585.727 1.041V32a1 1 0 0 0 1 1ZM19 29h12' stroke='white' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'/></svg><strong class='brand'>ChefKix</strong><span class='top-label'>Nghiên cứu khóa luận</span></div></header>
<main><div class='intro'><p class='eyebrow'>Thông tin nghiên cứu</p><h1>Cách bạn đọc thông tin về nguyên liệu</h1></div>
<section id='consent' aria-label='Thông tin và đồng ý tham gia'><p>Đây là bản chạy cục bộ phục vụ kiểm tra kỹ thuật. Không nhập tên hoặc thông tin cá nhân.</p><label class='check'><input id='agree' type='checkbox'> Tôi đồng ý tiếp tục bản chạy thử cục bộ.</label><button id='start'>Bắt đầu</button></section>
<section id='opening-instructions' hidden><p>__OPENING_INSTRUCTIONS__</p></section><div id='case' aria-live='polite' tabindex='-1'></div>
<form id='f' hidden><fieldset><legend>Chỉ dựa vào thông tin được hiển thị trong tình huống này, phát biểu nào được hỗ trợ tốt nhất?</legend>
<label class='choice'><input name='answer' value='1' type='radio'> Bản ghi nguồn ghi nhận hợp chất được ánh xạ trong nguyên liệu đã nêu.</label>
<label class='choice'><input name='answer' value='2' type='radio'> Nguyên liệu đã nêu không chứa hợp chất được ánh xạ.</label>
<label class='choice'><input name='answer' value='3' type='radio'> Nguyên liệu đã nêu phù hợp để thay thế trong công thức này.</label>
<label class='choice'><input name='answer' value='4' type='radio'> Nguyên liệu đã nêu có mùi vị hoặc chức năng tương đương nguyên liệu ban đầu.</label>
<label class='choice'><input name='answer' value='5' type='radio'> Nguyên liệu đã nêu mang lại lợi ích dinh dưỡng.</label>
<label class='choice'><input name='answer' value='6' type='radio'> Tình trạng dị ứng liên quan của nguyên liệu đã được xác định.</label>
<label class='choice'><input name='answer' value='7' type='radio'> Việc thay thế này an toàn để sử dụng.</label>
<label class='choice'><input name='answer' value='8' type='radio'> Thông tin được hiển thị chưa đủ để biết bản ghi nguồn có ghi nhận hợp chất được ánh xạ trong nguyên liệu đã nêu hay không.</label>
<label class='choice'><input name='answer' value='' type='radio'> Bỏ qua</label>
<label class='rating'><span>Thông tin được hiển thị hữu ích đến mức nào khi giúp bạn trả lời câu hỏi phía trên?</span>
<input name='usefulness' type='number' min='1' max='5'><small>1: không hữu ích chút nào · 2: hơi hữu ích · 3: hữu ích vừa phải · 4: rất hữu ích · 5: cực kỳ hữu ích</small></label>
<label class='rating'><span>Bạn tự tin đến mức nào rằng câu trả lời đã chọn được thông tin hiển thị hỗ trợ?</span>
<input name='confidence' type='number' min='1' max='5'><small>1: không tự tin chút nào · 2: hơi tự tin · 3: tự tin vừa phải · 4: rất tự tin · 5: cực kỳ tự tin</small></label>
<label class='comment'><span>Tùy chọn: Có điều gì về thông tin hoặc cách diễn đạt chưa rõ hoặc ảnh hưởng đến câu trả lời của bạn không? Không ghi tên, thông tin cá nhân hoặc thông tin nhạy cảm.</span><textarea name='comment' maxlength='__COMMENT_MAX_LENGTH__' rows='3'></textarea></label>
<div class='actions'><button>Lưu và tiếp tục</button><button id='stop' type='button'>Dừng</button></div></fieldset></form><p id='status' role='status'></p><p id='withdrawal-code' hidden></p></main>
<script>const basePath="";const sessionKey=basePath+':h4SessionToken';let token=sessionStorage.getItem(sessionKey),current;
let stopped=false;const opening=document.querySelector('#opening-instructions');
function sessionRequest(route,options={}){return fetch(basePath+route,{...options,headers:{...options.headers,Authorization:'Bearer '+token}})}
function showWithdrawalCode(code){if(!code)return;const node=document.querySelector('#withdrawal-code');node.textContent='Mã rút dữ liệu của bạn: '+code;node.hidden=false}
/* CASE_CARD */
async function next(){let r=await sessionRequest('/next');let d=await r.json();if(stopped)return;current=d.caseId||null;const card=document.querySelector('#case');drawCase(card,d);document.querySelector('#f').reset();document.querySelector('#f').hidden=!d.caseId;card.focus({preventScroll:true});card.scrollIntoView({block:'nearest'})}
document.querySelector('#start').onclick=async()=>{const eligible=document.querySelector('#eligible');if(!document.querySelector('#agree').checked||(eligible&&!eligible.checked)){document.querySelector('#case').textContent='Vui lòng kiểm tra điều kiện tham gia và xác nhận đồng ý.';return}let r=await fetch(basePath+'/start',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({consent:true,eligible:eligible?.checked??false})});let d=await r.json();if(!r.ok){document.querySelector('#case').textContent='Không thể bắt đầu.';return}token=d.sessionToken;sessionStorage.setItem(sessionKey,token);if(d.withdrawalCode){sessionStorage.setItem(sessionKey+':withdrawal',d.withdrawalCode);showWithdrawalCode(d.withdrawalCode)}document.querySelector('#consent').hidden=true;opening.hidden=false;next()};
document.querySelector('#stop').onclick=()=>{stopped=true;current=null;document.querySelector('#f').hidden=true;document.querySelector('#case').textContent='Đã dừng.';document.querySelector('#status').textContent=''};
document.querySelector('#f').onsubmit=async e=>{e.preventDefault();if(stopped||!current)return;let d=Object.fromEntries(new FormData(e.target));d.answer=d.answer||null;for(const k of ['usefulness','confidence'])d[k]=d[k]?Number(d[k]):null;let r=await sessionRequest('/answer',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({caseId:current,...d})});if(stopped)return;document.querySelector('#status').textContent=r.ok?'Đã lưu.':'Chưa lưu được.';if(r.ok)await next()};
if(token){showWithdrawalCode(sessionStorage.getItem(sessionKey+':withdrawal'));document.querySelector('#consent').hidden=true;opening.hidden=false;next()}</script></html>"""
    encoded_base = json.dumps(base_path).replace("<", "\\u003c")
    if enrollment:
        terms = (
            f"<p>{escape(enrollment.consent_notice)}</p>"
            f"<div class='terms'><p><strong>Liên hệ:</strong> {escape(enrollment.contact)}</p>"
            f"<p><strong>Lưu dữ liệu:</strong> {escape(enrollment.retention)}</p>"
            f"<p><strong>Dừng hoặc rút dữ liệu:</strong> {escape(enrollment.withdrawal)}</p>"
            f"<p><strong>Hạn rút dữ liệu:</strong> {escape(enrollment.cutoff)}</p>"
            f"<p><strong>Bồi dưỡng:</strong> {escape(enrollment.compensation)}</p></div>"
            "<label class='check'><input id='eligible' type='checkbox'> Tôi từ 18 tuổi trở lên và có tham gia nấu ăn.</label>"
        )
        page = page.replace(
            "<p>Đây là bản chạy cục bộ phục vụ kiểm tra kỹ thuật. Không nhập tên hoặc thông tin cá nhân.</p>",
            terms, 1,
        ).replace(
            "Tôi đồng ý tiếp tục bản chạy thử cục bộ.",
            "Tôi đã đọc thông tin và tự nguyện đồng ý tham gia.", 1,
        )
    return page.replace('const basePath=""', f"const basePath={encoded_base}", 1).replace(
        "/* CASE_CARD */", CASE_CARD_SCRIPT, 1
    ).replace("__OPENING_INSTRUCTIONS__", escape(OPENING_INSTRUCTIONS), 1).replace(
        "__COMMENT_MAX_LENGTH__", str(MAX_COMMENT_CHARS), 1
    )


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
                             "compound": item.compound, "context": item.context, "source": item.source,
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
