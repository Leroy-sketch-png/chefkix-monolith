"""Issue one offline H4 page and validate its returned coded responses."""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

from .operator_flow import CASE_CARD_SCRIPT, FlowStore, browser_page

SCHEMA = "chefkix-h4-offline-v2"


def participant_cases(store: FlowStore, participant: str):
    cases = [case for key, case in store.assignments.items()
             if key == f"{participant}:{case.case_id}"]
    if len(cases) != 12:
        raise ValueError("unknown_participant_assignment")
    return cases


def standalone_page(store: FlowStore, participant: str) -> str:
    cases = participant_cases(store, participant)
    session = {
        "schema": SCHEMA,
        "participant": participant,
        "assignmentSha256": store.assignment_sha256,
        "cases": [
            {"caseId": case.case_id, "ingredient": case.ingredient, "compound": case.compound,
             "context": case.context, "source": case.source,
             "record": case.record if case.condition == "displayed" else None}
            for case in cases
        ],
    }
    # Escaping '<' keeps imported source text inside the script data literal.
    data = json.dumps(session, ensure_ascii=True).replace("<", "\\u003c")
    page = browser_page().partition("<script>")[0].replace(
        "<section id='consent'><p>Đây là bản chạy cục bộ phục vụ kiểm tra kỹ thuật. Không nhập tên hoặc thông tin cá nhân.</p><label><input id='agree' type='checkbox'> Tôi đồng ý tiếp tục bản chạy thử cục bộ.</label><br><button id='start'>Bắt đầu</button></section>",
        "",
    ).replace(
        "<title>", '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; script-src \'unsafe-inline\'"><title>',
        1,
    ).replace(
        "</main>", '<button id="download" type="button" hidden>Tải tệp câu trả lời</button></main>', 1
    )
    return page + "<script>const session=" + data + ";" + CASE_CARD_SCRIPT + r"""
const answers=[];
const form=document.querySelector('#f'), card=document.querySelector('#case');
const download=document.querySelector('#download'), status=document.querySelector('#status');
document.querySelector('#opening-instructions').hidden=false;
let stopped=false;
function render(){
  const item=session.cases[answers.length];
  form.reset();
  form.hidden=stopped||!item;
  if(stopped||!item){
    card.textContent=stopped?'Đã dừng.':'Đã hết tình huống.';
    download.hidden=answers.length===0;
    if(answers.length)status.textContent='Tải tệp câu trả lời và gửi lại theo hướng dẫn đã nhận.';
    return;
  }
  drawCase(card,item);
  status.textContent=`${answers.length+1}/${session.cases.length}`;
}
form.onsubmit=event=>{
  event.preventDefault();
  const item=session.cases[answers.length];
  if(stopped||!item)return;
  const fields=new FormData(form);
  const rating=key=>fields.get(key)?Number(fields.get(key)):null;
  answers.push({caseId:item.caseId,answer:fields.get('answer')||null,usefulness:rating('usefulness'),confidence:rating('confidence'),comment:fields.get('comment')||null});
  render();
};
document.querySelector('#stop').onclick=()=>{stopped=true;render();};
download.onclick=()=>{
  const {schema,participant,assignmentSha256}=session;
  const url=URL.createObjectURL(new Blob([JSON.stringify({schema,participant,assignmentSha256,answers})],{type:'application/json'}));
  const a=document.createElement('a');a.href=url;a.download=`H4-${participant}-answers.json`;a.click();
  setTimeout(()=>URL.revokeObjectURL(url),1000);
};
render();
</script></html>"""


def import_return(store: FlowStore, returned: Path, ledger: Path) -> int:
    with returned.open("rb") as stream:
        raw = stream.read(65537)
    if len(raw) > 65536:
        raise ValueError("return_too_large")
    packet = json.loads(raw)
    if not isinstance(packet, dict) or set(packet) != {"schema", "participant", "assignmentSha256", "answers"}:
        raise ValueError("invalid_return")
    if packet["schema"] != SCHEMA or packet["assignmentSha256"] != store.assignment_sha256:
        raise ValueError("return_assignment_mismatch")
    participant = packet["participant"]
    if not isinstance(participant, str):
        raise ValueError("invalid_participant")
    cases = participant_cases(store, participant)
    answers = packet["answers"]
    if not isinstance(answers, list) or not 1 <= len(answers) <= len(cases):
        raise ValueError("invalid_return_length")
    rows = []
    for item, answer in zip(cases, answers):
        if (not isinstance(answer, dict) or set(answer) != {"caseId", "answer", "usefulness", "confidence", "comment"}
                or answer["caseId"] != item.case_id):
            raise ValueError("return_sequence_mismatch")
        response = store.validate_response(answer)
        if (participant, item.case_id) in store.answers:
            raise ValueError("duplicate_submission")
        rows.append(json.dumps({
            "participant": participant, "caseId": item.case_id, "condition": item.condition,
            "assignmentSha256": store.assignment_sha256, "response": response,
        }))
    existing = ledger.read_bytes() if ledger.exists() else b""
    with tempfile.NamedTemporaryFile(dir=ledger.parent, delete=False) as stream:
        path = Path(stream.name)
        try:
            stream.write(existing + ("\n".join(rows) + "\n").encode("utf-8"))
            stream.flush()
            os.fsync(stream.fileno())
        except BaseException:
            stream.close()
            path.unlink()
            raise
    try:
        FlowStore(store.assignments, str(path))
        path.replace(ledger)
    finally:
        path.unlink(missing_ok=True)
    return len(rows)
