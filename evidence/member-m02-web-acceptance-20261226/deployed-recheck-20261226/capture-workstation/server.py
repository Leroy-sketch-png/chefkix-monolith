"""Loopback-only M-02 original-camera intake and independent review workstation."""
import argparse
import base64
import csv
import hashlib
import json
import secrets
import sys
import threading
import uuid
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "protocol"))
import m02_fresh_cohort as cohort

MAX_IMAGE = 20 * 1024 * 1024
MAX_JSON = 64 * 1024
FIELDS = [
    "image_id", "local_file_token", "sha256", "capture_datetime_iso8601_with_offset",
    "capture_source_type", "source_use_status", "source_use_basis_ref", "capture_origin",
    "capture_group_id", "representative_selected", "near_duplicate_review_status",
    "form_scope", "oos_target_description", "oos_target_verified",
    "labeler_blind_to_predictions", "adjudication_status", "label_freeze_utc",
    *[cohort.truth_column(c) for c in cohort.CLASSES],
    "parent_image_id", "labeler_token", "reviewer_token",
]


def utc_now():
    return datetime.now(timezone.utc)


def token_text(value, name, limit=160):
    if not isinstance(value, str) or not value.strip() or len(value.strip()) > limit:
        raise ValueError("Invalid " + name)
    if any(ord(c) < 32 for c in value) or value.strip()[0] in "=+-@":
        raise ValueError("Invalid " + name)
    return value.strip()


def valid_id(value):
    try:
        return str(uuid.UUID(value)) == value
    except (ValueError, TypeError, AttributeError):
        return False


def checked_labels(data):
    labels = data.get("labels")
    if not isinstance(labels, dict) or set(labels) != set(cohort.CLASSES):
        raise ValueError("All 30 class labels are required")
    if any(v not in ("present", "absent", "unknown") for v in labels.values()):
        raise ValueError("Invalid class label")
    scope = data.get("form_scope")
    if scope not in ("supported_raw", "mixed", "oos_only", "unknown"):
        raise ValueError("Invalid form scope")
    description = data.get("oos_target_description", "")
    if (not isinstance(description, str) or len(description) > 300
            or any(ord(c) < 32 for c in description)
            or (description.strip() and description.strip()[0] in "=+-@")):
        raise ValueError("Invalid OOS description")
    if scope in ("supported_raw", "mixed") and "present" not in labels.values():
        raise ValueError("Supported scope needs a visible present label")
    if scope in ("mixed", "oos_only") and (
            data.get("oos_target_verified") is not True or not description.strip()):
        raise ValueError("OOS target needs an explicit review and description")
    if scope == "oos_only" and any(v != "absent" for v in labels.values()):
        raise ValueError("OOS-only requires all 30 verified absences")
    return {"labels": labels, "form_scope": scope,
            "oos_target_description": description.strip(),
            "oos_target_verified": data.get("oos_target_verified") is True}


class Store:
    def __init__(self, root, runtime, excluded):
        self.root = Path(root).resolve()
        self.runtime = cohort.read_json(runtime)
        cohort.runtime_check(self.runtime)
        if self.runtime["fixture_only"]:
            raise ValueError("A fixture runtime cannot collect a real cohort")
        if cohort.digest(cohort.__file__) != self.runtime.get("scorer_sha256"):
            raise ValueError("Scorer does not match the pinned runtime")
        self.excluded = Path(excluded).resolve()
        self.lock = threading.RLock()
        for name in ("images", "candidates", "exports"):
            (self.root / name).mkdir(parents=True, exist_ok=True)

    def record_path(self, image_id):
        if not valid_id(image_id):
            raise ValueError("Invalid image ID")
        return self.root / "candidates" / (image_id + ".json")

    def read(self, image_id):
        return json.loads(self.record_path(image_id).read_text(encoding="utf-8"))

    def write(self, record, new=False):
        path = self.record_path(record["image_id"])
        if new:
            with path.open("x", encoding="utf-8") as stream:
                json.dump(record, stream, ensure_ascii=False, indent=2)
            return
        temporary = path.with_suffix("." + str(uuid.uuid4()) + ".tmp")
        with temporary.open("x", encoding="utf-8") as stream:
            json.dump(record, stream, ensure_ascii=False, indent=2)
        temporary.replace(path)

    def list(self):
        with self.lock:
            return [json.loads(p.read_text(encoding="utf-8"))
                    for p in sorted((self.root / "candidates").glob("*.json"))]

    def capture(self, raw, content_type, metadata):
        if not isinstance(metadata, dict) or metadata.get("permission_confirmed") is not True:
            raise ValueError("Source-use permission must be confirmed")
        if metadata.get("food_only_confirmed") is not True:
            raise ValueError("Confirm that the frame contains no private identifiers")
        method = metadata.get("capture_method")
        if method not in ("camera_photo", "full_camera_frame"):
            raise ValueError("Only direct camera captures are accepted")
        captured = cohort.instant(metadata.get("captured_at", ""))
        now = utc_now()
        if not cohort.instant(self.runtime["pinned_at_utc"]) <= captured <= now:
            raise ValueError("Capture must follow the runtime pin and precede receipt")
        if (now - captured).total_seconds() > 300:
            raise ValueError("Capture receipt is too old; take a new photo")
        if content_type == "image/png" and raw.startswith(b"\x89PNG\r\n\x1a\n"):
            extension = ".png"
        elif content_type == "image/jpeg" and raw.startswith(b"\xff\xd8\xff"):
            extension = ".jpg"
        else:
            raise ValueError("Only camera JPEG or PNG bytes are accepted")
        basis = token_text(metadata.get("source_use_basis_ref"), "permission reference")
        origin = token_text(metadata.get("capture_origin"), "capture origin")
        group = token_text(metadata.get("capture_group_id"), "capture group")
        image_id = str(uuid.uuid4())
        relative = "images/" + image_id + extension
        record = {
            "image_id": image_id, "local_file_token": relative,
            "sha256": hashlib.sha256(raw).hexdigest(),
            "capture_datetime_iso8601_with_offset": captured.isoformat(),
            "capture_source_type": "original_capture", "source_use_status": "permitted",
            "source_use_basis_ref": basis, "capture_origin": origin, "capture_group_id": group,
            "capture_method": method, "received_at_utc": now.isoformat(),
            "label": None, "reviews": [],
        }
        with self.lock:
            with (self.root / relative).open("xb") as stream:
                stream.write(raw)
            self.write(record, new=True)
        return record

    def label(self, image_id, data):
        with self.lock:
            record = self.read(image_id)
            if record["label"] is not None:
                raise ValueError("Initial labels are already sealed")
            if data.get("blind_to_predictions") is not True:
                raise ValueError("Blind labeling must be confirmed")
            labeler = token_text(data.get("labeler_token"), "labeler token", 80)
            record["label"] = {**checked_labels(data), "labeler_token": labeler,
                               "blind_to_predictions": True, "at_utc": utc_now().isoformat()}
            self.write(record)
            return record

    def review(self, image_id, data):
        with self.lock:
            record = self.read(image_id)
            if not record["label"]:
                raise ValueError("Seal initial labels first")
            reviewer = token_text(data.get("reviewer_token"), "reviewer token", 80)
            if reviewer == record["label"]["labeler_token"]:
                raise ValueError("Reviewer must differ from the labeler")
            if data.get("independent_review") is not True or data.get("duplicates_checked") is not True:
                raise ValueError("Independent and near-duplicate review must be confirmed")
            if type(data.get("selected")) is not bool:
                raise ValueError("Selection must be explicit")
            review = {**checked_labels(data), "reviewer_token": reviewer,
                      "independent_review": True, "duplicates_checked": True,
                      "selected": data["selected"], "at_utc": utc_now().isoformat()}
            record["reviews"].append(review)
            self.write(record)
            return record

    def export(self):
        with self.lock:
            rows = []
            for record in self.list():
                if not record["label"] or not record["reviews"] or not record["reviews"][-1]["selected"]:
                    continue
                review = record["reviews"][-1]
                row = {k: record[k] for k in ("image_id", "local_file_token", "sha256",
                       "capture_datetime_iso8601_with_offset", "capture_source_type",
                       "source_use_status", "source_use_basis_ref", "capture_origin", "capture_group_id")}
                row.update(representative_selected="yes", near_duplicate_review_status="reviewed",
                           form_scope=review["form_scope"],
                           oos_target_description=review["oos_target_description"],
                           oos_target_verified="yes" if review["oos_target_verified"] else "no",
                           labeler_blind_to_predictions="yes", adjudication_status="independently_reviewed",
                           label_freeze_utc=review["at_utc"], parent_image_id="",
                           labeler_token=record["label"]["labeler_token"],
                           reviewer_token=review["reviewer_token"])
                row.update({cohort.truth_column(c): review["labels"][c] for c in cohort.CLASSES})
                rows.append(row)
            if not rows:
                raise ValueError("No independently reviewed selected images")
            name = "intake-" + utc_now().strftime("%Y%m%dT%H%M%SZ") + "-" + str(uuid.uuid4()) + ".csv"
            final = self.root / "exports" / name
            temporary = final.with_suffix(".tmp")
            try:
                with temporary.open("x", encoding="utf-8", newline="") as stream:
                    writer = csv.DictWriter(stream, fieldnames=FIELDS)
                    writer.writeheader()
                    writer.writerows(rows)
                _, counts = cohort.intake(temporary, self.root, self.excluded, self.runtime["pinned_at_utc"])
                temporary.replace(final)
            finally:
                if temporary.exists():
                    temporary.unlink()
            return {"file": str(final), "counts": counts}


class Handler(BaseHTTPRequestHandler):
    server_version = "M02Workstation/1"

    def log_message(self, *_):
        pass

    def send_bytes(self, status, content, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self'; style-src 'self'; "
                         "img-src 'self' blob:; media-src 'self' blob:; connect-src 'self'; frame-ancestors 'none'")
        self.send_header("Permissions-Policy", "camera=(self), microphone=()")
        self.end_headers()
        self.wfile.write(content)

    def send_json(self, status, data):
        self.send_bytes(status, json.dumps(data, ensure_ascii=False).encode("utf-8"),
                        "application/json; charset=utf-8")

    def allowed_host(self):
        return self.headers.get("Host") == "127.0.0.1:" + str(self.server.server_port)

    def do_GET(self):
        if not self.allowed_host():
            return self.send_json(403, {"error": "Invalid host"})
        path = urlsplit(self.path).path
        if path == "/":
            page = (HERE / "index.html").read_text(encoding="utf-8")
            page = page.replace("__M02_TOKEN__", self.server.token)
            return self.send_bytes(200, page.encode("utf-8"), "text/html; charset=utf-8")
        if path in ("/app.js", "/style.css"):
            kind = "text/javascript" if path.endswith(".js") else "text/css"
            return self.send_bytes(200, (HERE / path[1:]).read_bytes(), kind + "; charset=utf-8")
        if path == "/api/list":
            return self.send_json(200, {"classes": list(cohort.CLASSES), "records": self.server.store.list()})
        if path.startswith("/api/image/"):
            try:
                record = self.server.store.read(path.removeprefix("/api/image/"))
                file = (self.server.store.root / record["local_file_token"]).resolve()
                if not file.is_relative_to((self.server.store.root / "images").resolve()):
                    raise ValueError("Invalid image path")
                kind = "image/png" if file.suffix == ".png" else "image/jpeg"
                return self.send_bytes(200, file.read_bytes(), kind)
            except (ValueError, FileNotFoundError):
                return self.send_json(404, {"error": "Image not found"})
        self.send_json(404, {"error": "Not found"})

    def do_POST(self):
        origin = "http://127.0.0.1:" + str(self.server.server_port)
        if (not self.allowed_host() or self.headers.get("Origin") != origin
                or not secrets.compare_digest(self.headers.get("X-M02-Token", ""), self.server.token)):
            return self.send_json(403, {"error": "Invalid origin or token"})
        path = urlsplit(self.path).path
        try:
            length = int(self.headers.get("Content-Length", "0"))
            limit = MAX_IMAGE if path == "/api/capture" else MAX_JSON
            if not 0 < length <= limit:
                raise ValueError("Invalid request size")
            body = self.rfile.read(length)
            if len(body) != length:
                raise ValueError("Incomplete request")
            if path == "/api/capture":
                metadata = json.loads(base64.urlsafe_b64decode(self.headers.get("X-M02-Metadata", "")))
                result = self.server.store.capture(body, self.headers.get_content_type(), metadata)
            else:
                data = json.loads(body)
                if not isinstance(data, dict):
                    raise ValueError("Expected a JSON object")
                if path.startswith("/api/label/"):
                    result = self.server.store.label(path.removeprefix("/api/label/"), data)
                elif path.startswith("/api/review/"):
                    result = self.server.store.review(path.removeprefix("/api/review/"), data)
                elif path == "/api/export":
                    result = self.server.store.export()
                else:
                    return self.send_json(404, {"error": "Not found"})
            self.send_json(200, result)
        except (ValueError, KeyError, TypeError, FileNotFoundError, json.JSONDecodeError) as error:
            self.send_json(400, {"error": str(error)})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8731)
    parser.add_argument("--data-dir", type=Path, default=HERE / "private-data")
    parser.add_argument("--runtime", type=Path, default=HERE / "protocol/local-cpu-runtime-pinned.json")
    parser.add_argument("--excluded", type=Path, default=HERE / "protocol/excluded-historical-sha256.txt")
    args = parser.parse_args()
    store = Store(args.data_dir, args.runtime, args.excluded)
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    server.daemon_threads = True
    server.store, server.token = store, secrets.token_urlsafe(32)
    print("M-02 workstation http://127.0.0.1:" + str(server.server_port), flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
